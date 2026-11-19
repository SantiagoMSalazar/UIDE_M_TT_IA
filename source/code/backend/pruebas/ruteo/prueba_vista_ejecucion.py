"""Pruebas de los endpoints POST /api/ruteo/ejecuciones/ y GET /api/ruteo/ejecuciones/<id>/."""
from dataclasses import replace

from django.urls import resolve
from rest_framework.test import APIRequestFactory

from cuentas.dominio.perfiles import Perfil
from pruebas.cuentas.apoyo import autenticar
from pruebas.ruteo.prueba_bodegas import OTAVALO, con_bodegas, gestor
from pruebas.ruteo.prueba_ejecutar_ruteo import (
    DEPOSITO, ESCUELAS, FuenteFija, RepositorioEjecucionesMemoria, RepositorioFijo, velocidades,
)
from pruebas.ruteo.prueba_vias import A, RepositorioViasMemoria
from ruteo.aplicacion.ejecutar_ruteo import EjecutarRuteo
from ruteo.aplicacion.puertos import ErrorFuenteMatriz
from ruteo.presentacion.vistas import VistaEjecucion, VistaEjecuciones


class FuenteCaida(FuenteFija):
    def obtener(self, puntos, version=""):
        """Simula que OSRM no responde."""
        raise ErrorFuenteMatriz("OSRM no responde")


BODEGA_IBARRA = {"id": 1, "nombre": "Bodega Ibarra", "latitud": DEPOSITO.latitud, "longitud": DEPOSITO.longitud, "hora_salida": "07:00"}


def ejecutar(
    cuerpo: dict, escuelas=ESCUELAS, fuente=None, ejecuciones=None, vias=None, bodegas=None, perfil=Perfil.PROVEEDOR,
    usuario_id: int = 1,
):
    """Invoca la vista con adaptadores falsos y, si no se dan bodegas, la Bodega Ibarra del usuario 1 a las 07:00."""
    caso = EjecutarRuteo(
        RepositorioFijo(escuelas), fuente or FuenteFija(), ejecuciones or RepositorioEjecucionesMemoria(), DEPOSITO,
        velocidades(vias),
    )
    repositorio = con_bodegas((1, "Bodega Ibarra", DEPOSITO, 7 * 3600)) if bodegas is None else bodegas
    vista = VistaEjecuciones.as_view(fabrica_caso_uso=lambda: caso, fabrica_bodegas=lambda: gestor(repositorio))
    peticion = APIRequestFactory().post("/api/ruteo/ejecuciones/", cuerpo, format="json")
    return vista(autenticar(peticion, perfil, usuario_id))


def consultar(identificador: int, ejecuciones, perfil=Perfil.PROVEEDOR, usuario_id: int = 1):
    """Invoca la vista de consulta con el repositorio y el usuario dados y devuelve la respuesta."""
    vista = VistaEjecucion.as_view(fabrica_repositorio=lambda: ejecuciones)
    peticion = autenticar(APIRequestFactory().get(f"/api/ruteo/ejecuciones/{identificador}/"), perfil, usuario_id)
    return vista(peticion, ejecucion_id=identificador)


def prueba_la_ruta_apunta_a_la_vista() -> None:
    """La URL pública resuelve a VistaEjecuciones."""
    assert resolve("/api/ruteo/ejecuciones/").func.view_class is VistaEjecuciones


def prueba_la_ruta_de_una_ejecucion_apunta_a_su_vista() -> None:
    """La URL con id resuelve a VistaEjecucion con el id entero."""
    coincidencia = resolve("/api/ruteo/ejecuciones/42/")

    assert coincidencia.func.view_class is VistaEjecucion
    assert coincidencia.kwargs == {"ejecucion_id": 42}


def prueba_responde_201_con_id_rutas_cronograma_y_paradas() -> None:
    """Guarda la ejecución y devuelve su id, la distancia total, la factibilidad y cada ruta con su carga y sus paradas con kits."""
    ejecuciones = RepositorioEjecucionesMemoria()
    escuelas = tuple(replace(escuela, demanda=100 * i) for i, escuela in enumerate(ESCUELAS, 1))
    respuesta = ejecutar(
        {"capacidad_camion": 600, "hormigas": 2, "iteraciones": 3, "semilla": 7}, escuelas=escuelas, ejecuciones=ejecuciones
    )

    assert respuesta.status_code == 201
    assert respuesta["Location"] == "/api/ruteo/ejecuciones/1/"
    assert list(ejecuciones.ejecuciones) == [1]
    datos = respuesta.data
    assert datos["id"] == 1
    assert datos["factible"] is True
    assert datos["incumplimientos"] == []
    assert datos["distancia_total_km"] == 20.0
    assert datos["parametros"] == {
        "vehiculos": 3,
        "dias_habiles": 10,
        "capacidad_camion": 600,
        "hormigas": 2,
        "iteraciones": 3,
        "semilla": 7,
    }
    assert len(datos["rutas"]) == 1
    ruta = datos["rutas"][0]
    assert (ruta["numero"], ruta["dia"], ruta["vehiculo"], ruta["distancia_km"], ruta["carga"]) == (1, 1, 1, 20.0, 600)
    assert [parada["fin_servicio"] for parada in ruta["paradas"]] == ["07:30", "08:00", "08:30"]
    assert sorted((parada["amie"], parada["kits"]) for parada in ruta["paradas"]) == [
        ("10H00001", 100), ("10H00002", 200), ("10H00003", 300),
    ]
    assert set(ruta) == {"numero", "dia", "vehiculo", "distancia_km", "carga", "paradas"}
    assert set(ruta["paradas"][0]) == {"amie", "nombre", "latitud", "longitud", "fin_servicio", "kits"}
    assert datos["pendientes"] == []
    assert datos["duracion_s"] >= 0


def prueba_responde_400_por_campo_si_la_capacidad_es_menor_a_1_sin_ejecutar() -> None:
    """Una capacidad de 0 o negativa se rechaza en el campo capacidad_camion y no se guarda nada."""
    ejecuciones = RepositorioEjecucionesMemoria()

    for capacidad in (0, -5):
        respuesta = ejecutar({"capacidad_camion": capacidad}, ejecuciones=ejecuciones)
        assert respuesta.status_code == 400
        assert respuesta.data == {"capacidad_camion": ["Asegúrese de que este valor es mayor o igual a 1."]}
    assert ejecuciones.ejecuciones == {}


def prueba_la_capacidad_vale_15000_por_defecto_e_ignora_el_maximo_de_escuelas() -> None:
    """Sin capacidad usa 15000 kits; max_escuelas_por_ruta se ignora aunque sea inválido y no aparece en los parámetros."""
    ejecuciones = RepositorioEjecucionesMemoria()

    respuesta = ejecutar({"max_escuelas_por_ruta": 0, "hormigas": 2, "iteraciones": 2}, ejecuciones=ejecuciones)

    assert respuesta.status_code == 201
    assert set(respuesta.data["parametros"]) == {"vehiculos", "dias_habiles", "capacidad_camion", "hormigas", "iteraciones", "semilla"}
    assert respuesta.data["parametros"]["capacidad_camion"] == 15000
    assert ejecuciones.obtener(1).escenario.capacidad_camion == 15000


def prueba_la_escuela_dividida_sale_en_varias_rutas_y_lo_que_no_cabe_en_pendientes_por_amie() -> None:
    """Con un vehículo y un día la escuela de 900 kits va en partes de 400 y lo que no entra queda pendiente con nombre, ordenado por AMIE."""
    ejecuciones = RepositorioEjecucionesMemoria()
    escuelas = (replace(ESCUELAS[0], demanda=300), replace(ESCUELAS[1], demanda=900), replace(ESCUELAS[2], demanda=50))
    cuerpo = {"vehiculos": 1, "dias_habiles": 1, "capacidad_camion": 400, "hormigas": 2, "iteraciones": 3}

    datos = ejecutar(cuerpo, escuelas=escuelas, ejecuciones=ejecuciones).data

    assert len(datos["rutas"]) == 1
    ruta = datos["rutas"][0]
    assert ruta["carga"] == sum(parada["kits"] for parada in ruta["paradas"]) <= 400
    assert [p["amie"] for p in datos["pendientes"]] == sorted(p["amie"] for p in datos["pendientes"])
    assert all(set(p) == {"amie", "nombre", "kits_pendientes"} and p["kits_pendientes"] > 0 for p in datos["pendientes"])
    for escuela in escuelas:
        entregados = sum(p["kits"] for p in ruta["paradas"] if p["amie"] == escuela.amie)
        pendientes = [p for p in datos["pendientes"] if p["amie"] == escuela.amie]
        assert entregados + sum(p["kits_pendientes"] for p in pendientes) == escuela.demanda
        assert all(p["nombre"] == escuela.nombre for p in pendientes)
    assert consultar(datos["id"], ejecuciones).data == datos


def prueba_una_ejecucion_anterior_a_la_capacidad_responde_capacidad_carga_y_kits_null() -> None:
    """Las ejecuciones guardadas antes de la capacidad del camión responden capacidad, carga y kits null y pendientes vacíos."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({"hormigas": 2, "iteraciones": 2}, ejecuciones=ejecuciones).data
    guardada = ejecuciones.obtener(1)
    rutas = tuple(
        replace(ruta, carga=None, paradas=tuple(replace(p, kits=None) for p in ruta.paradas)) for ruta in guardada.rutas
    )
    ejecuciones.ejecuciones[1] = replace(guardada, rutas=rutas, con_capacidad=False, pendientes=())

    datos = consultar(1, ejecuciones).data

    assert datos["parametros"] == {**creada["parametros"], "capacidad_camion": None}
    assert [ruta["carga"] for ruta in datos["rutas"]] == [None] * len(rutas)
    assert {p["kits"] for ruta in datos["rutas"] for p in ruta["paradas"]} == {None}
    assert datos["pendientes"] == []


def prueba_responde_400_con_parametros_invalidos() -> None:
    """Rechaza valores menores a 1 y presupuestos de iteraciones demasiado grandes."""
    respuesta = ejecutar({"vehiculos": 0, "iteraciones": 5000})

    assert respuesta.status_code == 400
    assert set(respuesta.data) == {"vehiculos", "iteraciones"}


def prueba_get_devuelve_el_mismo_json_que_el_post() -> None:
    """La consulta por id responde 200 con el mismo cuerpo que la creación."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({"capacidad_camion": 2, "hormigas": 2, "iteraciones": 3}, ejecuciones=ejecuciones)

    respuesta = consultar(creada.data["id"], ejecuciones)

    assert respuesta.status_code == 200
    assert respuesta.data == creada.data


def prueba_get_responde_404_si_la_ejecucion_no_existe() -> None:
    """Un id desconocido responde 404 con el detalle exacto."""
    respuesta = consultar(99, RepositorioEjecucionesMemoria())

    assert respuesta.status_code == 404
    assert respuesta.data == {"detalle": "no existe la ejecución 99"}


def prueba_responde_409_si_no_hay_escuelas() -> None:
    """Sin escuelas importadas indica cómo resolverlo."""
    respuesta = ejecutar({}, escuelas=())

    assert respuesta.status_code == 409
    assert respuesta.data == {
        "detalle": "no hay escuelas PAE registradas; impórtelas con manage.py importar_instituciones"
    }


def prueba_responde_503_si_la_matriz_no_esta_disponible() -> None:
    """Un fallo de OSRM se informa como servicio no disponible."""
    respuesta = ejecutar({}, fuente=FuenteCaida())

    assert respuesta.status_code == 503
    assert respuesta.data == {"detalle": "OSRM no responde"}


def prueba_responde_409_con_las_escuelas_sin_acceso_y_los_corredores_cerrados() -> None:
    """Un cierre que aísla escuelas no cae: lista las escuelas por AMIE y nombre y los corredores cerrados."""
    vias = RepositorioViasMemoria()
    vias.forzar(A, "CERRADA")

    respuesta = ejecutar({}, fuente=FuenteFija(inaccesibles=(2,)), vias=vias)

    assert respuesta.status_code == 409
    assert respuesta.data == {
        "detalle": "las vías cerradas dejan sin acceso por carretera a 1 escuela(s)",
        "escuelas_sin_acceso": [{"amie": "10H00002", "nombre": "Escuela 2"}],
        "corredores_cerrados": [{"id": "id-a", "descripcion": "corredor id-a"}],
    }


def prueba_get_incluye_la_version_de_velocidades_y_el_estado_de_cada_corredor() -> None:
    """La ejecución guardada informa con qué velocidades y estado efectivo de cada corredor se calculó."""
    vias, ejecuciones = RepositorioViasMemoria(), RepositorioEjecucionesMemoria()
    vias.forzar(A, "CERRADA")
    creada = ejecutar({"hormigas": 2, "iteraciones": 2}, ejecuciones=ejecuciones, vias=vias)

    datos = consultar(creada.data["id"], ejecuciones).data

    assert set(datos) == {
        "id", "factible", "incumplimientos", "distancia_total_km", "duracion_s", "parametros", "rutas",
        "version_velocidades", "vias", "bodega", "pendientes",
    }
    assert datos["version_velocidades"] == ejecuciones.obtener(1).version_velocidades != ""
    assert datos["vias"] == [
        {"id": "id-a", "descripcion": "corredor id-a", "estado": "CERRADA"},
        {"id": "id-b", "descripcion": "corredor id-b", "estado": None},
    ]


def prueba_post_del_especialista_ti_responde_403_sin_ejecutar() -> None:
    """Solo el proveedor ejecuta: otro perfil recibe 403 y no se guarda nada."""
    ejecuciones = RepositorioEjecucionesMemoria()

    respuesta = ejecutar({}, ejecuciones=ejecuciones, perfil=Perfil.ESPECIALISTA_TI)

    assert (respuesta.status_code, respuesta.data) == (403, {"detalle": "Tu perfil no tiene acceso a esta sección."})
    assert ejecuciones.ejecuciones == {}


def prueba_post_sin_bodegas_responde_409_sin_ejecutar() -> None:
    """Un proveedor sin bodegas recibe 409 con el detalle exacto, tenga o no bodegas otro proveedor."""
    ejecuciones = RepositorioEjecucionesMemoria()

    respuesta = ejecutar({}, ejecuciones=ejecuciones, bodegas=con_bodegas((2, "Ajena", DEPOSITO, 7 * 3600)))

    assert (respuesta.status_code, respuesta.data) == (409, {"detalle": "Registra tu bodega antes de ejecutar."})
    assert ejecuciones.ejecuciones == {}


def prueba_post_con_bodega_ajena_o_inexistente_responde_400_por_campo() -> None:
    """La bodega 1 es de otro proveedor y la 9 no existe: 400 en el campo bodega y no se guarda nada."""
    ejecuciones = RepositorioEjecucionesMemoria()
    bodegas = con_bodegas((2, "Ajena", DEPOSITO, 7 * 3600), (1, "Propia", DEPOSITO, 7 * 3600))

    for identificador in (1, 9):
        respuesta = ejecutar({"bodega": identificador}, ejecuciones=ejecuciones, bodegas=bodegas)
        assert (respuesta.status_code, respuesta.data) == (400, {"bodega": [f"No existe la bodega {identificador}."]})
    assert ejecuciones.ejecuciones == {}


def prueba_post_sale_de_la_principal_o_de_la_bodega_indicada_a_su_hora() -> None:
    """Sin bodega usa la principal; con bodega, esa: la matriz parte de ella, las paradas siguen su hora y la respuesta la informa."""
    fuente, ejecuciones = FuenteFija(), RepositorioEjecucionesMemoria()
    bodegas = con_bodegas((1, "Bodega Ibarra", DEPOSITO, 7 * 3600), (1, "Bodega Otavalo", OTAVALO, 6 * 3600))
    cuerpo = {"hormigas": 2, "iteraciones": 3, "semilla": 7}

    principal = ejecutar(cuerpo, ejecuciones=ejecuciones, bodegas=bodegas)
    indicada = ejecutar({**cuerpo, "bodega": 2}, fuente=fuente, ejecuciones=ejecuciones, bodegas=bodegas)

    assert (principal.status_code, principal.data["bodega"]) == (201, BODEGA_IBARRA)
    assert indicada.status_code == 201
    assert indicada.data["bodega"] == {
        "id": 2, "nombre": "Bodega Otavalo", "latitud": OTAVALO.latitud, "longitud": OTAVALO.longitud, "hora_salida": "06:00",
    }
    assert fuente.puntos[0] == OTAVALO
    assert [p["fin_servicio"] for p in indicada.data["rutas"][0]["paradas"]] == ["06:30", "07:00", "07:30"]
    assert ejecuciones.obtener(2).usuario_id == 1


def prueba_get_de_otro_proveedor_responde_404_y_el_especialista_ti_la_ve() -> None:
    """La ejecución es de su dueño: otro proveedor recibe 404 y el especialista TI la consulta."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({"hormigas": 2, "iteraciones": 2}, ejecuciones=ejecuciones)

    otro = consultar(1, ejecuciones, usuario_id=2)
    especialista = consultar(1, ejecuciones, Perfil.ESPECIALISTA_TI, usuario_id=3)

    assert (otro.status_code, otro.data) == (404, {"detalle": "no existe la ejecución 1"})
    assert (especialista.status_code, especialista.data) == (200, creada.data)


def prueba_una_ejecucion_anterior_sin_bodega_responde_bodega_null() -> None:
    """Las ejecuciones previas no tienen dueño ni bodega: el especialista TI las ve con bodega null y un proveedor recibe 404."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({"hormigas": 2, "iteraciones": 2}, ejecuciones=ejecuciones)
    ejecuciones.ejecuciones[1] = replace(ejecuciones.obtener(1), usuario_id=None, bodega=None)

    especialista = consultar(1, ejecuciones, Perfil.ESPECIALISTA_TI)

    assert (especialista.status_code, especialista.data) == (200, {**creada.data, "bodega": None})
    assert consultar(1, ejecuciones).status_code == 404
