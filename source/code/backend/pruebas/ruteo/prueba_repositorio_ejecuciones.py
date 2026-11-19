"""Pruebas de integración del repositorio de ejecuciones sobre PostgreSQL."""
from dataclasses import replace

import pytest
from django.contrib.auth.models import User

from ruteo.aplicacion.puertos import EstadoOficialVia, Ejecucion, Institucion, Parada, RutaProgramada, ViaEjecucion
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.bodegas import Bodega
from ruteo.dominio.modelo import Escenario, Escuela, Punto
from ruteo.infraestructura.repositorio_ejecuciones import RepositorioEjecucionesPostgres
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres
from ruteo.infraestructura.repositorio_vias import RepositorioViasPostgres

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]

UNO, DOS = Escuela("10H1", "Escuela Uno", Punto(0.351, -78.121)), Escuela("10H2", "Escuela Dos", Punto(0.3243, -78.2132))
EJECUCION = Ejecucion(
    Escenario(2, 5, 3),
    ParametrosAco(hormigas=4, iteraciones=6, semilla=9),
    False,
    12345.678,
    1.25,
    ("ruta 2: termina el servicio a las 16:10, después de las 16:00", "faltan escuelas"),
    (
        RutaProgramada(1, 1, 1, 8000.5, (Parada(DOS, 27000), Parada(UNO, 28800))),
        RutaProgramada(2, 1, 2, 4345.178, (Parada(UNO, 58200),)),
    ),
)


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


def prueba_guarda_el_dueno_mientras_existe(repositorio) -> None:
    """El dueño se lee con su id de auth_user."""
    usuario = User.objects.create_user("q@correo.ec", password="Bodega-Ibarra-2026")

    assert repositorio.obtener(repositorio.guardar(replace(EJECUCION, usuario_id=usuario.id))).usuario_id == usuario.id
