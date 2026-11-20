"""Pruebas de integración del repositorio de ejecuciones sobre PostgreSQL."""
import json
from dataclasses import replace

import pytest
from django.contrib.auth.models import User
from django.db import IntegrityError, connection, transaction

from ruteo.aplicacion.ejecutar_ruteo import flota_disponible
from ruteo.aplicacion.puertos import (
    EstadoOficialVia, Ejecucion, Institucion, Parada, Pospuesta, RutaProgramada, VehiculoEjecucion, ViaEjecucion,
)
from ruteo.aplicacion.vehiculos import GestionarVehiculos
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.bodegas import Bodega
from ruteo.dominio.entregas import Pendiente
from ruteo.dominio.modelo import Escenario, Escuela, Punto
from ruteo.dominio.vehiculos import Vehiculo
from ruteo.infraestructura.repositorio_ejecuciones import RepositorioEjecucionesPostgres
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres
from ruteo.infraestructura.repositorio_vehiculos import RepositorioVehiculosPostgres
from ruteo.infraestructura.repositorio_vias import RepositorioViasPostgres

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]

UNO, DOS = Escuela("10H1", "Escuela Uno", Punto(0.351, -78.121)), Escuela("10H2", "Escuela Dos", Punto(0.3243, -78.2132))
EJECUCION = Ejecucion(
    Escenario(2, 5, 300),
    ParametrosAco(hormigas=4, iteraciones=6, semilla=9),
    False,
    12345.678,
    1.25,
    ("ruta 2: termina el servicio a las 16:10, después de las 16:00", "faltan escuelas"),
    (
        RutaProgramada(1, 1, 1, 8000.5, (Parada(DOS, 27000, 120), Parada(UNO, 28800, 0)), 120, 25200),
        RutaProgramada(2, 1, 2, 4345.178, (Parada(UNO, 58200, 300),), 300, 26400),
    ),
    pendientes=(Pendiente(UNO, 450), Pendiente(DOS, 7)),
)


def guardar_anterior(maximo: int = 4) -> int:
    """Guarda una ejecución como antes de la capacidad del camión, con fn_guardar_ejecucion_ruteo_bodega y su máximo de escuelas."""
    documento = {
        "vehiculos": 2, "dias_habiles": 5, "max_escuelas_por_ruta": maximo, "hormigas": 4, "iteraciones": 6,
        "semilla": 9, "distancia_total_m": 8000.5, "factible": True, "duracion_s": 1.0, "incumplimientos": [],
        "rutas": [{"numero": 1, "dia": 1, "vehiculo": 1, "distancia_m": 8000.5, "paradas": [
            {"amie": "10H2", "fin_servicio_s": 27000}, {"amie": "10H1", "fin_servicio_s": 28800},
        ]}],
        "version_velocidades": "", "vias": [], "usuario_id": None, "bodega": None,
    }
    with connection.cursor() as cursor:
        cursor.execute("SELECT fn_guardar_ejecucion_ruteo_bodega(%s::jsonb)", [json.dumps(documento)])
        return cursor.fetchone()[0]


def columna(identificador: int, nombre: str):
    """Lee una columna de ejecucion_ruteo de la ejecución dada."""
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT {nombre} FROM ejecucion_ruteo WHERE id = %s", [identificador])
        return cursor.fetchone()[0]


@pytest.fixture
def repositorio() -> RepositorioEjecucionesPostgres:
    """Registra las escuelas de las paradas y devuelve el repositorio de ejecuciones."""
    escuelas = RepositorioEscuelasPostgres()
    for escuela in (UNO, DOS):
        escuelas.registrar(Institucion(escuela, "IBARRA", "SAGRARIO", "Fiscal"))
    return RepositorioEjecucionesPostgres()


def prueba_guarda_y_lee_la_ejecucion_completa(repositorio: RepositorioEjecucionesPostgres) -> None:
    """Lo guardado se lee igual, con su id, rutas, paradas en orden e incumplimientos."""
    identificador = repositorio.guardar(EJECUCION)

    assert repositorio.obtener(identificador) == replace(EJECUCION, id=identificador)


def prueba_cada_guardado_tiene_su_id_y_uno_desconocido_devuelve_none(repositorio) -> None:
    """Dos guardados dan ids distintos; un id inexistente devuelve None."""
    primero = repositorio.guardar(replace(EJECUCION, factible=True, incumplimientos=()))
    segundo = repositorio.guardar(EJECUCION)

    assert primero != segundo
    assert repositorio.obtener(primero).incumplimientos == ()
    assert repositorio.obtener(segundo + 1000) is None


def prueba_guarda_y_lee_la_version_de_velocidades_y_el_estado_de_cada_corredor(repositorio) -> None:
    """Las funciones de vías de la ejecución guardan la versión y el estado por corredor, ignoran ids desconocidos y leen la base vacía."""
    vias = RepositorioViasPostgres()
    vias.registrar("id-b", "IBARRA - PIMAMPIRO", ((0.35, -78.12), (0.39, -77.94)), ((5, 6), (6, 5)))
    vias.registrar("id-a", "COTACACHI - APUELA", ((0.29, -78.26), (0.38, -78.48)), ((1, 2), (2, 1)))
    vias.guardar_consulta([EstadoOficialVia("id-a", "a", "HABILITADA", "")])
    vias.forzar("id-a", "CERRADA")
    con_vias = replace(
        EJECUCION, version_velocidades="a" * 64,
        vias=(ViaEjecucion("id-a", "COTACACHI - APUELA", "CERRADA"), ViaEjecucion("id-b", "IBARRA - PIMAMPIRO", None)),
    )

    identificador = repositorio.guardar(replace(con_vias, vias=(*con_vias.vias, ViaEjecucion("id-x", "x", "CERRADA"))))
    base = repositorio.guardar(EJECUCION)

    assert repositorio.obtener(identificador) == replace(con_vias, id=identificador)
    assert (repositorio.obtener(base).version_velocidades, repositorio.obtener(base).vias) == ("", ())


def prueba_guarda_el_dueno_y_una_copia_de_la_bodega_que_sobrevive_a_su_borrado(repositorio) -> None:
    """La ejecución guarda su dueño y la bodega usada (id, nombre, coordenadas y hora) y sale a esa hora; sin ellos lee None."""
    usuario = User.objects.create_user("p@correo.ec", password="Bodega-Ibarra-2026")
    bodega = Bodega(41, "Bodega Otavalo", Punto(0.2343, -78.2611), 6 * 3600 + 900)
    con_bodega = replace(EJECUCION, escenario=replace(EJECUCION.escenario, hora_salida_s=bodega.hora_salida_s), usuario_id=usuario.id, bodega=bodega)

    identificador = repositorio.guardar(con_bodega)
    usuario.delete()

    assert repositorio.obtener(identificador) == replace(con_bodega, id=identificador, usuario_id=None)
    anterior = repositorio.obtener(repositorio.guardar(EJECUCION))
    assert (anterior.usuario_id, anterior.bodega, anterior.escenario) == (None, None, EJECUCION.escenario)


def prueba_guarda_la_capacidad_los_kits_por_parada_y_los_pendientes_sin_maximo_de_escuelas(repositorio) -> None:
    """La capacidad, los kits de cada parada (de los que sale la carga) y los pendientes por AMIE se leen igual; el máximo queda NULL."""
    identificador = repositorio.guardar(EJECUCION)

    leida = repositorio.obtener(identificador)

    assert (leida.escenario.capacidad_camion, leida.con_capacidad) == (300, True)
    assert [ruta.carga for ruta in leida.rutas] == [120, 300]
    assert [p.kits for ruta in leida.rutas for p in ruta.paradas] == [120, 0, 300]
    assert leida.pendientes == (Pendiente(UNO, 450), Pendiente(DOS, 7))
    assert (columna(identificador, "capacidad_camion"), columna(identificador, "max_escuelas_por_ruta")) == (300, None)
    assert repositorio.obtener(repositorio.guardar(replace(EJECUCION, pendientes=()))).pendientes == ()


def prueba_una_ejecucion_anterior_se_lee_sin_capacidad_carga_ni_kits_y_conserva_su_maximo(repositorio) -> None:
    """Una ejecución guardada antes de este corte se lee con con_capacidad False, carga y kits None y sin pendientes, sin tocar su fila."""
    identificador = guardar_anterior()

    leida = repositorio.obtener(identificador)

    assert leida.con_capacidad is False
    assert [ruta.carga for ruta in leida.rutas] == [None]
    assert [p.kits for p in leida.rutas[0].paradas] == [None, None]
    assert [p.escuela.amie for p in leida.rutas[0].paradas] == ["10H2", "10H1"]
    assert leida.pendientes == ()
    assert (columna(identificador, "max_escuelas_por_ruta"), columna(identificador, "capacidad_camion")) == (4, None)


def prueba_el_esquema_rechaza_pendientes_sin_kits(repositorio) -> None:
    """pendiente_ejecucion solo guarda kits pendientes mayores que 0."""
    with pytest.raises(IntegrityError), transaction.atomic():
        repositorio.guardar(replace(EJECUCION, pendientes=(Pendiente(UNO, 0),)))


def prueba_guarda_una_copia_de_la_flota_que_no_cambia_al_editar_o_borrar_los_vehiculos(repositorio) -> None:
    """La flota (número, nombre, tipo, placa, conductor y capacidad) se lee igual y arma el escenario mixto, aunque después se editen o borren los vehículos."""
    usuario = User.objects.create_user("f@correo.ec", password="Bodega-Ibarra-2026")
    vehiculos = GestionarVehiculos(RepositorioVehiculosPostgres())
    grande = vehiculos.crear(usuario.id, Vehiculo(None, "Grande", "Camión", "IBA-1234", "Juan", 15000))
    chica = vehiculos.crear(usuario.id, Vehiculo(None, "Chica", "Camioneta", "IBA-999", "Eva", 6500))
    flota = flota_disponible(vehiculos.listar(usuario.id))
    con_flota = replace(EJECUCION, escenario=Escenario(2, 5, capacidades=(15000, 6500)), usuario_id=usuario.id, flota=flota)

    identificador = repositorio.guardar(con_flota)
    vehiculos.actualizar(usuario.id, grande.id, replace(grande, nombre="Otro", capacidad_kits=500, disponible=False))
    vehiculos.eliminar(usuario.id, chica.id)

    assert flota == (
        VehiculoEjecucion(1, "Grande", "Camión", "IBA-1234", "Juan", 15000),
        VehiculoEjecucion(2, "Chica", "Camioneta", "IBA-999", "Eva", 6500),
    )
    assert repositorio.obtener(identificador) == replace(con_flota, id=identificador)
    assert (columna(identificador, "vehiculos"), columna(identificador, "capacidad_camion")) == (2, 15000)


def prueba_una_ejecucion_sin_flota_se_lee_con_flota_vacia_y_sus_parametros(repositorio) -> None:
    """Las ejecuciones anteriores a la flota (guardadas sin ella o con la función de la capacidad) se leen sin flota y con su escenario homogéneo."""
    documento = {
        "vehiculos": 2, "dias_habiles": 5, "capacidad_camion": 300, "hormigas": 4, "iteraciones": 6, "semilla": 9,
        "distancia_total_m": 0.0, "factible": True, "duracion_s": 1.0, "incumplimientos": [], "rutas": [], "pendientes": [],
        "version_velocidades": "", "vias": [], "usuario_id": None, "bodega": None,
    }
    with connection.cursor() as cursor:
        cursor.execute("SELECT fn_guardar_ejecucion_ruteo_capacidad(%s::jsonb)", [json.dumps(documento)])
        anterior = cursor.fetchone()[0]

    for identificador in (anterior, repositorio.guardar(EJECUCION)):
        leida = repositorio.obtener(identificador)
        assert (leida.flota, leida.escenario, leida.con_capacidad) == ((), Escenario(2, 5, 300), True)


def prueba_guarda_y_lee_el_horario_de_visita_y_la_salida_de_cada_ruta(repositorio) -> None:
    """El inicio y el fin del horario arman el escenario leído y cada ruta conserva su salida en segundos."""
    escenario = replace(EJECUCION.escenario, hora_inicio_visita_s=8 * 3600, hora_limite_servicio_s=15 * 3600 + 1800)
    con_horario = replace(EJECUCION, escenario=escenario)

    identificador = repositorio.guardar(con_horario)

    assert repositorio.obtener(identificador) == replace(con_horario, id=identificador)
    assert [ruta.salida_s for ruta in repositorio.obtener(identificador).rutas] == [25200, 26400]
    assert (columna(identificador, "hora_inicio_visita_s"), columna(identificador, "hora_fin_visita_s")) == (28800, 55800)


def prueba_una_ejecucion_anterior_al_horario_se_lee_sin_horario_ni_salidas(repositorio) -> None:
    """Las guardadas con la función de la flota se leen con con_horario False, el horario por defecto en el escenario y salidas None."""
    documento = {
        "vehiculos": 2, "dias_habiles": 5, "capacidad_camion": 300, "hormigas": 4, "iteraciones": 6, "semilla": 9,
        "distancia_total_m": 8000.5, "factible": True, "duracion_s": 1.0, "incumplimientos": [],
        "rutas": [{"numero": 1, "dia": 1, "vehiculo": 1, "distancia_m": 8000.5, "paradas": [
            {"amie": "10H2", "fin_servicio_s": 27000, "kits": 120},
        ]}],
        "pendientes": [], "version_velocidades": "", "vias": [], "usuario_id": None, "bodega": None, "flota": [],
    }
    with connection.cursor() as cursor:
        cursor.execute("SELECT fn_guardar_ejecucion_ruteo_flota(%s::jsonb)", [json.dumps(documento)])
        identificador = cursor.fetchone()[0]

    leida = repositorio.obtener(identificador)

    assert (leida.con_horario, leida.escenario, [ruta.salida_s for ruta in leida.rutas]) == (False, Escenario(2, 5, 300), [None])
    assert repositorio.obtener(repositorio.guardar(EJECUCION)).con_horario is True


def prueba_guarda_y_lee_la_velocidad_segura_y_el_margen(repositorio) -> None:
    """La velocidad segura y el margen de contratiempos arman el escenario leído y quedan en sus columnas."""
    con_velocidad = replace(EJECUCION, escenario=replace(EJECUCION.escenario, velocidad_segura_kmh=45, margen_contratiempos_pct=30))

    identificador = repositorio.guardar(con_velocidad)

    assert repositorio.obtener(identificador) == replace(con_velocidad, id=identificador)
    assert (columna(identificador, "velocidad_segura_kmh"), columna(identificador, "margen_contratiempos_pct")) == (45, 30)


def prueba_una_ejecucion_anterior_a_la_velocidad_segura_se_lee_sin_ella(repositorio) -> None:
    """Las guardadas con la función del horario se leen con con_velocidad_segura False y los valores por defecto en el escenario; lo demás se conserva."""
    documento = {
        "vehiculos": 2, "dias_habiles": 5, "capacidad_camion": 300, "hormigas": 4, "iteraciones": 6, "semilla": 9,
        "distancia_total_m": 8000.5, "factible": True, "duracion_s": 1.0, "incumplimientos": [],
        "rutas": [{"numero": 1, "dia": 1, "vehiculo": 1, "distancia_m": 8000.5, "salida_s": 25200, "paradas": [
            {"amie": "10H2", "fin_servicio_s": 27000, "kits": 120},
        ]}],
        "pendientes": [], "version_velocidades": "", "vias": [], "usuario_id": None, "bodega": None, "flota": [],
        "hora_inicio_visita_s": 28800, "hora_fin_visita_s": 54000,
    }
    with connection.cursor() as cursor:
        cursor.execute("SELECT fn_guardar_ejecucion_ruteo_horario(%s::jsonb)", [json.dumps(documento)])
        identificador = cursor.fetchone()[0]

    leida = repositorio.obtener(identificador)

    assert (leida.con_velocidad_segura, leida.con_horario) == (False, True)
    assert leida.escenario == Escenario(2, 5, 300, hora_inicio_visita_s=28800, hora_limite_servicio_s=54000)
    assert [ruta.salida_s for ruta in leida.rutas] == [25200]
    assert repositorio.obtener(repositorio.guardar(EJECUCION)).con_velocidad_segura is True


@pytest.mark.parametrize("cambios", [
    {"velocidad_segura_kmh": 9}, {"velocidad_segura_kmh": 121}, {"margen_contratiempos_pct": -1}, {"margen_contratiempos_pct": 101},
])
def prueba_el_esquema_rechaza_velocidad_o_margen_fuera_de_rango(repositorio, cambios: dict) -> None:
    """ejecucion_ruteo solo guarda una velocidad segura entre 10 y 120 km/h y un margen entre 0 y 100 %."""
    with pytest.raises(IntegrityError), transaction.atomic():
        repositorio.guardar(replace(EJECUCION, escenario=replace(EJECUCION.escenario, **cambios)))


def prueba_el_esquema_rechaza_un_horario_invertido(repositorio) -> None:
    """ejecucion_ruteo solo guarda un inicio del horario anterior a su fin."""
    invertido = replace(EJECUCION.escenario, hora_inicio_visita_s=9 * 3600, hora_limite_servicio_s=9 * 3600)

    with pytest.raises(IntegrityError), transaction.atomic():
        repositorio.guardar(replace(EJECUCION, escenario=invertido))


def con_pospuestas() -> Ejecucion:
    """Registra dos corredores, uno cerrado, y devuelve la ejecución con sus vías y las dos escuelas pospuestas por el cerrado (la de AMIE menor primero)."""
    vias = RepositorioViasPostgres()
    vias.registrar("id-b", "IBARRA - PIMAMPIRO", ((0.35, -78.12), (0.39, -77.94)), ((5, 6), (6, 5)))
    vias.registrar("id-a", "COTACACHI - APUELA", ((0.29, -78.26), (0.38, -78.48)), ((1, 2), (2, 1)))
    vias.guardar_consulta([EstadoOficialVia("id-a", "a", "CERRADA", "")])
    cerrada = ViaEjecucion("id-a", "COTACACHI - APUELA", "CERRADA")
    return replace(
        EJECUCION, vias=(cerrada, ViaEjecucion("id-b", "IBARRA - PIMAMPIRO", None)),
        pospuestas=(Pospuesta(UNO, 450, (cerrada,)), Pospuesta(DOS, 0, (cerrada,))),
    )


def prueba_guarda_y_lee_las_escuelas_pospuestas_con_sus_kits_y_corredores(repositorio) -> None:
    """Cada pospuesta se lee igual, con su escuela, sus kits y los corredores cerrados que la aíslan; sin pospuestas se lee vacío."""
    ejecucion = con_pospuestas()

    identificador = repositorio.guardar(ejecucion)

    assert repositorio.obtener(identificador) == replace(ejecucion, id=identificador)
    assert repositorio.obtener(repositorio.guardar(EJECUCION)).pospuestas == ()


def prueba_una_ejecucion_anterior_a_las_pospuestas_se_lee_sin_ellas(repositorio) -> None:
    """Las guardadas con la función de la velocidad segura (antes de la 0017 abortaban si había escuelas sin acceso) se leen con pospuestas vacías."""
    documento = {
        "vehiculos": 2, "dias_habiles": 5, "capacidad_camion": 300, "hormigas": 4, "iteraciones": 6, "semilla": 9,
        "distancia_total_m": 0.0, "factible": True, "duracion_s": 1.0, "incumplimientos": [], "rutas": [],
        "pendientes": [], "version_velocidades": "", "vias": [], "usuario_id": None, "bodega": None, "flota": [],
        "hora_inicio_visita_s": 28800, "hora_fin_visita_s": 54000, "velocidad_segura_kmh": 60, "margen_contratiempos_pct": 15,
    }
    with connection.cursor() as cursor:
        cursor.execute("SELECT fn_guardar_ejecucion_ruteo_velocidad(%s::jsonb)", [json.dumps(documento)])
        identificador = cursor.fetchone()[0]

    leida = repositorio.obtener(identificador)

    assert (leida.pospuestas, leida.con_velocidad_segura) == ((), True)


def prueba_el_esquema_rechaza_pospuestas_con_kits_negativos(repositorio) -> None:
    """pospuesta_ejecucion solo guarda kits de 0 o más."""
    ejecucion = con_pospuestas()

    with pytest.raises(IntegrityError), transaction.atomic():
        repositorio.guardar(replace(ejecucion, pospuestas=(Pospuesta(UNO, -1, ejecucion.vias[:1]),)))


def prueba_guarda_el_dueno_mientras_existe(repositorio) -> None:
    """El dueño se lee con su id de auth_user."""
    usuario = User.objects.create_user("q@correo.ec", password="Bodega-Ibarra-2026")

    assert repositorio.obtener(repositorio.guardar(replace(EJECUCION, usuario_id=usuario.id))).usuario_id == usuario.id
