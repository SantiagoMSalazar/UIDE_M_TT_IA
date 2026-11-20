"""Pruebas de integración de la seguridad HTTP del ciclo de entregas, de su concurrencia sobre PostgreSQL, del script 101 que asigna
ciclos a las ejecuciones existentes y del refresco del estado de vías del ECU 911 una vez por ejecución."""
import hashlib
import threading
import time
from dataclasses import replace
from importlib import import_module

import httpx
import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.db import connection, connections
from rest_framework.test import APIClient

from cuentas.dominio.perfiles import Perfil
from cuentas.infraestructura.usuarios import crear_usuario
from pruebas.ruteo.prueba_ciclo import Entorno
from pruebas.ruteo.prueba_repositorio_ejecuciones import DOS, EJECUCION, UNO
from pruebas.ruteo.prueba_vias import A, RepositorioViasMemoria
from ruteo.aplicacion.puertos import Institucion
from ruteo.aplicacion.vias import ConsultarVias
from ruteo.dominio.ciclo import EntregaInvalida
from ruteo.infraestructura import fabrica
from ruteo.infraestructura.fuente_estado_vias_ecu911 import FuenteEstadoViasEcu911
from ruteo.infraestructura.repositorio_ciclos import RepositorioCiclosPostgres
from ruteo.infraestructura.repositorio_ejecuciones import RepositorioEjecucionesPostgres
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres

pytestmark = [pytest.mark.integracion]

CLAVE = "Ciclo-Ibarra-2026-x"
SIN_ACCESO = {"detalle": "Tu perfil no tiene acceso a esta sección."}
URL = "/api/ruteo/ejecuciones/{}/rutas/{}/paradas/{}/entrega/"
CONCURRENTE = pytest.mark.django_db(transaction=True, available_apps=list(settings.INSTALLED_APPS))


def estado() -> str:
    """Huella de las tablas entrega_parada y ciclo_entrega, para comprobar que una petición rechazada no las cambió."""
    with connection.cursor() as c:
        c.execute("SELECT coalesce(json_agg(t ORDER BY parada_id),'[]')::text FROM (SELECT parada_id,kits FROM entrega_parada) t")
        a = c.fetchone()[0]
        c.execute("SELECT coalesce(json_agg(t ORDER BY id),'[]')::text FROM (SELECT id,usuario_id,numero FROM ciclo_entrega) t")
        b = c.fetchone()[0]
    return hashlib.sha256((a + b).encode()).hexdigest()


def cliente(usuario: User | None = None) -> APIClient:
    """Cliente HTTP anónimo o con la sesión del usuario dado."""
    c = APIClient()
    if usuario is not None:
        c.force_login(usuario)
    return c


@pytest.fixture
def mundo() -> tuple:
    """Escuelas UNO (500) y DOS (130), dos proveedores y un especialista TI, una ejecución del ciclo vigente del primer
    proveedor y otra sin dueño; devuelve (p1, p2, ti, ejecución de p1, ejecución huérfana)."""
    esc = RepositorioEscuelasPostgres()
    esc.registrar(Institucion(UNO, "IBARRA", "SAGRARIO", "Fiscal", 500))
    esc.registrar(Institucion(DOS, "IBARRA", "SAGRARIO", "Fiscal", 130))
    crear_usuario("p1@correo.ec", "P1", Perfil.PROVEEDOR, CLAVE)
    crear_usuario("p2@correo.ec", "P2", Perfil.PROVEEDOR, CLAVE)
    crear_usuario("ti@correo.ec", "TI", Perfil.ESPECIALISTA_TI, CLAVE)
    p1, p2, ti = (User.objects.get(username=n) for n in ("p1@correo.ec", "p2@correo.ec", "ti@correo.ec"))
    ciclo1 = RepositorioCiclosPostgres().vigente(p1.id)
    e1 = RepositorioEjecucionesPostgres().guardar(replace(EJECUCION, usuario_id=p1.id, ciclo_id=ciclo1.id))
    huerfana = RepositorioEjecucionesPostgres().guardar(EJECUCION)
    return p1, p2, ti, e1, huerfana


@pytest.mark.django_db
def prueba_el_ciclo_y_sus_entregas_solo_los_ve_y_cambia_su_proveedor_y_los_rechazos_no_tocan_las_tablas(mundo) -> None:
    """Anónimo 401, especialista TI 403, ejecución ajena 404 igual que una inexistente, paradas y kits inválidos sin filtrar
    nada ni cambiar las tablas, ciclos separados por proveedor y 409 al registrar en una ejecución de un ciclo anterior."""
    p1, p2, ti, e1, huerfana = mundo
    antes = estado()
    for m, u in (("put", URL.format(e1, 1, 1)), ("get", "/api/ruteo/ciclo/"), ("post", "/api/ruteo/ciclo/")):
        r = getattr(cliente(), m)(u, {"kits": 1}, format="json")
        assert r.status_code == 401, (m, u, r.status_code)
    for m, u in (("put", URL.format(e1, 1, 1)), ("get", "/api/ruteo/ciclo/"), ("post", "/api/ruteo/ciclo/")):
        r = getattr(cliente(ti), m)(u, {"kits": 1}, format="json")
        assert (r.status_code, r.json()) == (403, SIN_ACCESO), (m, u)
    c2 = cliente(p2)
    ajena = c2.put(URL.format(e1, 1, 1), {"kits": 1}, format="json")
    nadie = c2.put(URL.format(999999, 1, 1), {"kits": 1}, format="json")
    assert (ajena.status_code, ajena.json()) == (404, {"detalle": f"no existe la ejecución {e1}"})
    assert (nadie.status_code, nadie.json()) == (404, {"detalle": "no existe la ejecución 999999"})
    assert c2.put(URL.format(e1, 9, 9), {"kits": 1}, format="json").json() == {"detalle": f"no existe la ejecución {e1}"}
    assert c2.put(URL.format(e1, 1, 1), {"kits": -1}, format="json").json() == c2.put(URL.format(999999, 1, 1), {"kits": -1}, format="json").json()
    c1 = cliente(p1)
    r = c1.put(URL.format(huerfana, 1, 1), {"kits": 1}, format="json")
    assert (r.status_code, r.json()) == (404, {"detalle": f"no existe la ejecución {huerfana}"})
    for n, o in ((1, 0), (1, 3), (3, 1)):
        r = c1.put(URL.format(e1, n, o), {"kits": 1}, format="json")
        assert (r.status_code, r.json()) == (404, {"detalle": f"no existe la parada {o} de la ruta {n}"})
    for cuerpo in ({}, {"kits": None}, {"kits": "x"}, {"kits": -1}, {"kits": 1.5}, {"kits": True}):
        r = c1.put(URL.format(e1, 1, 1), cuerpo, format="json")
        assert (r.status_code, r.json()) == (400, {"kits": ["Los kits entregados deben ser un entero de 0 en adelante."]}), cuerpo
    r = c1.put(URL.format(e1, 1, 1), {"kits": 131}, format="json")
    assert (r.status_code, r.json()) == (400, {"kits": ["Los kits entregados no pueden superar los 130 que le faltan a la escuela en el ciclo."]})
    assert estado() == antes
    g2 = c2.get("/api/ruteo/ciclo/").json()
    assert g2["kits_entregados"] == 0 and g2["numero"] == 1
    r = c1.put(URL.format(e1, 1, 1), {"kits": 130}, format="json")
    assert r.status_code == 200 and r.json()["entregados"] == 130 and r.json()["ciclo"]["kits_entregados"] == 130
    assert c2.get("/api/ruteo/ciclo/").json()["kits_entregados"] == 0
    assert c2.post("/api/ruteo/ciclo/", {}, format="json").json()["numero"] == 2
    g1 = c1.get("/api/ruteo/ciclo/").json()
    assert (g1["numero"], g1["kits_entregados"]) == (1, 130)
    assert c2.get(f"/api/ruteo/ejecuciones/{e1}/").status_code == 404
    d = c1.get(f"/api/ruteo/ejecuciones/{e1}/").json()
    assert d["ciclo"] == g1["id"] and [p["entregados"] for r in d["rutas"] for p in r["paradas"]] == [130, None, None]
    c1.post("/api/ruteo/ciclo/", {}, format="json")
    antes = estado()
    r = c1.put(URL.format(e1, 1, 1), {"kits": 0}, format="json")
    assert (r.status_code, r.json()) == (409, {"detalle": "La ejecución es de un ciclo anterior; sus entregas ya no se pueden cambiar."})
    assert estado() == antes


def concurrentes(tareas: list, resultados: list) -> None:
    """Ejecuta cada tarea en su propio hilo, todas liberadas a la vez por una barrera, y espera a que terminen."""
    barrera = threading.Barrier(len(tareas))
    hilos = [threading.Thread(target=_hilo, args=(tarea, resultados, barrera)) for tarea in tareas]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()


def _hilo(fn, resultados: list, barrera: threading.Barrier) -> None:
    """Espera la barrera, ejecuta fn y guarda su resultado o la excepción; al final cierra las conexiones del hilo."""
    try:
        barrera.wait()
        resultados.append(fn())
    except Exception as error:
        resultados.append(error)
    finally:
        connections.close_all()


@CONCURRENTE
def prueba_dos_registros_simultaneos_de_la_misma_escuela_no_superan_su_demanda(mundo, monkeypatch) -> None:
    """UNO (500) aparece en la ruta 1 orden 2 y en la ruta 2 orden 1: dos registros de 500 a la vez, con la lectura de lo
    entregado demorada para forzar el cruce, dejan uno aceptado y otro rechazado, y el ciclo con 500 entregados."""
    p1, _, _, e1, _ = mundo
    original = RepositorioCiclosPostgres.entregadas

    def lenta(self, ciclo_id):
        """Lee lo entregado y demora antes de devolverlo."""
        r = original(self, ciclo_id)
        time.sleep(0.6)
        return r

    monkeypatch.setattr(RepositorioCiclosPostgres, "entregadas", lenta)
    resultados = []
    concurrentes([lambda n=n, o=o: fabrica.construir_gestionar_ciclo().registrar(p1.id, e1, n, o, 500) for n, o in ((1, 2), (2, 1))], resultados)
    assert sum(isinstance(r, EntregaInvalida) for r in resultados) == 1
    assert RepositorioCiclosPostgres().entregadas(RepositorioCiclosPostgres().vigente(p1.id).id)[UNO.amie] == 500


@CONCURRENTE
def prueba_ciclos_nuevos_simultaneos_del_mismo_proveedor_llevan_numeros_consecutivos(mundo) -> None:
    """Cuatro ciclos nuevos iniciados a la vez tras el ciclo 1 reciben los números 2 a 5, sin repetir ninguno."""
    p1, *_ = mundo
    resultados = []
    concurrentes([lambda: fabrica.construir_gestionar_ciclo().iniciar(p1.id).ciclo.numero for _ in range(4)], resultados)
    assert sorted(resultados) == [2, 3, 4, 5]


@pytest.mark.django_db
def prueba_el_script_101_asigna_a_cada_ejecucion_el_ciclo_1_de_su_proveedor_iniciado_en_su_primera_ejecucion() -> None:
    """Sin la columna ciclo_id ni ciclos, el script 101 crea un ciclo 1 por proveedor con fecha de su primera ejecución,
    se lo asigna a todas sus ejecuciones y deja sin ciclo las que no tienen dueño."""
    leer = import_module("ruteo.migrations.0001_esquema_inicial").leer_script
    a = User.objects.create_user("a@x.ec", password=CLAVE).id
    b = User.objects.create_user("b@x.ec", password=CLAVE).id
    esc = RepositorioEscuelasPostgres()
    esc.registrar(Institucion(UNO, "IBARRA", "SAGRARIO", "Fiscal", 500))
    esc.registrar(Institucion(DOS, "IBARRA", "SAGRARIO", "Fiscal", 130))
    rep = RepositorioEjecucionesPostgres()
    ids = [rep.guardar(replace(EJECUCION, usuario_id=u)) for u in (a, a, b, None)]
    with connection.cursor() as c:
        c.execute("UPDATE ejecucion_ruteo SET creada_en = now() - (id || ' days')::interval")
        c.execute("ALTER TABLE ejecucion_ruteo DROP COLUMN ciclo_id")
        c.execute("DELETE FROM ciclo_entrega")
        c.execute(leer("101_alterar_ejecucion_ruteo_ciclo.sql"))
        c.execute("SELECT e.id, e.usuario_id, c.usuario_id, c.numero FROM ejecucion_ruteo e LEFT JOIN ciclo_entrega c ON c.id = e.ciclo_id WHERE e.id = ANY(%s) ORDER BY e.id", [ids])
        filas = c.fetchall()
        c.execute("SELECT usuario_id, numero, iniciado_en = (SELECT min(creada_en) FROM ejecucion_ruteo e WHERE e.usuario_id = ciclo_entrega.usuario_id) FROM ciclo_entrega ORDER BY usuario_id")
        ciclos = c.fetchall()
    assert [(f[1], f[2], f[3]) for f in filas] == [(a, a, 1), (a, a, 1), (b, b, 1), (None, None, None)]
    assert ciclos == [(a, 1, True), (b, 1, True)]


def prueba_cada_ejecucion_consulta_el_ecu911_una_vez_y_si_falla_usa_el_ultimo_estado_guardado() -> None:
    """Con el ECU 911 caído la ejecución se guarda con el estado de vías ya conocido tras un solo intento; con el ECU 911
    disponible se consulta una sola vez y la ejecución usa el estado recién leído."""
    llamadas = []

    def caida(peticion):
        """Registra la consulta y simula que el ECU 911 no responde."""
        llamadas.append(peticion.url)
        raise httpx.ConnectTimeout("timeout", request=peticion)

    vias = RepositorioViasMemoria()
    vias.forzar(A, "PARCIALMENTE HABILITADA")
    entorno = Entorno(vias=vias)
    entorno.ruteo._consultar_vias = ConsultarVias(
        FuenteEstadoViasEcu911(httpx.Client(transport=httpx.MockTransport(caida), base_url="https://x")), vias
    )
    e = entorno.ejecutar()
    assert len(llamadas) == 1 and e.id == 1
    assert any(v.id_ecu911 == A and v.estado == "PARCIALMENTE HABILITADA" for v in e.vias)

    def responde(peticion):
        """Registra la consulta y responde con la vía A cerrada."""
        llamadas.append(peticion.url)
        datos = {"data": [{"id": A, "descripcion": "x", "EstadoActual": {"nombre": "CERRADA"}, "observaciones": None,
                           "Provincia": {"descripcion": "IMBABURA"}}]}
        return httpx.Response(200, json=datos)

    vias2 = RepositorioViasMemoria()
    entorno2 = Entorno(vias=vias2)
    entorno2.ruteo._consultar_vias = ConsultarVias(
        FuenteEstadoViasEcu911(httpx.Client(transport=httpx.MockTransport(responde), base_url="https://x")), vias2
    )
    llamadas.clear()
    e2 = entorno2.ejecutar()
    assert len(llamadas) == 1
    assert any(v.id_ecu911 == A and v.estado == "CERRADA" for v in e2.vias)
