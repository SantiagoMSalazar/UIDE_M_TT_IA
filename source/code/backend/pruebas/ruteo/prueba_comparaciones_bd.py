"""Pruebas de integración del repositorio de comparaciones sobre las funciones almacenadas de PostgreSQL."""
from dataclasses import replace

import pytest
from django.db import IntegrityError, connection, transaction

from pruebas.ruteo.prueba_comparaciones import COMPARACION, PUBLICABLES, RUTAS_ACO, RUTAS_ORTOOLS
from pruebas.ruteo.prueba_ejecutar_ruteo import ESCUELAS
from ruteo.aplicacion.puertos import Institucion, ResumenComparacion, RutaProgramada
from ruteo.dominio.configuracion import Configuracion
from ruteo.dominio.modelo import Escenario
from ruteo.infraestructura.repositorio_comparaciones import RepositorioComparacionesPostgres
from ruteo.infraestructura.repositorio_configuracion import RepositorioConfiguracionPostgres
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]


@pytest.fixture
def repositorio() -> RepositorioComparacionesPostgres:
    """Registra las escuelas de las paradas y devuelve el repositorio de comparaciones."""
    escuelas = RepositorioEscuelasPostgres()
    for escuela in ESCUELAS:
        escuelas.registrar(Institucion(escuela, "IBARRA", "SAGRARIO", "Fiscal"))
    return RepositorioComparacionesPostgres()


def prueba_guarda_y_lee_la_comparacion_completa(repositorio: RepositorioComparacionesPostgres) -> None:
    """Se lee igual: escenario, depósito, ACO, cada corrida con su ventana y las rutas guardadas con paradas, kits y carga."""
    identificador = repositorio.guardar(replace(COMPARACION, id=None, creada=None))

    leida = repositorio.obtener(identificador)

    assert leida.creada is not None and leida.creada.tzinfo is not None
    assert leida == replace(COMPARACION, id=identificador, creada=leida.creada)


def prueba_guarda_y_lee_el_horario_de_visita_y_la_salida_de_cada_ruta(repositorio) -> None:
    """El inicio y el fin del horario arman el escenario leído y cada ruta guardada conserva su salida en segundos."""
    escenario = Escenario(dias_habiles=15, hora_inicio_visita_s=8 * 3600, hora_limite_servicio_s=15 * 3600)
    con_horario = replace(COMPARACION, escenario=escenario)

    leida = repositorio.obtener(repositorio.guardar(con_horario))

    assert leida == replace(con_horario, id=leida.id, creada=leida.creada)
    assert [r.salida_s for r in leida.aco[0].rutas_programadas] == [25200, 25800]


def prueba_guarda_y_lee_la_velocidad_segura_y_el_margen(repositorio) -> None:
    """La velocidad segura y el margen de contratiempos arman el escenario leído."""
    con_velocidad = replace(COMPARACION, escenario=Escenario(dias_habiles=15, velocidad_segura_kmh=45, margen_contratiempos_pct=30))

    leida = repositorio.obtener(repositorio.guardar(con_velocidad))

    assert leida == replace(con_velocidad, id=leida.id, creada=leida.creada)


def prueba_una_comparacion_anterior_a_la_velocidad_segura_se_lee_sin_ella(repositorio) -> None:
    """Con la velocidad y el margen en NULL, como quedan las guardadas antes, se lee con con_velocidad_segura False y lo demás igual."""
    identificador = repositorio.guardar(COMPARACION)
    with connection.cursor() as cursor:
        cursor.execute("UPDATE comparacion_algoritmos SET velocidad_segura_kmh = NULL, margen_contratiempos_pct = NULL")

    leida = repositorio.obtener(identificador)

    assert leida == replace(COMPARACION, id=identificador, creada=leida.creada, con_velocidad_segura=False)


def prueba_cada_ruta_guarda_su_salida_aunque_otras_corridas_repitan_el_numero(repositorio) -> None:
    """La ruta 1 de ACO semilla 0 y 1, de GWO semilla 1 y de OR-Tools conserva cada una su propia salida."""
    def ruta_1(salida_s: int) -> tuple[RutaProgramada]:
        """La primera ruta de ACO con la salida dada."""
        return (replace(RUTAS_ACO[0], salida_s=salida_s),)

    comparacion = replace(
        COMPARACION,
        aco=(replace(COMPARACION.aco[0], rutas_programadas=ruta_1(301)), replace(COMPARACION.aco[1], rutas_programadas=ruta_1(311))),
        gwo=(COMPARACION.gwo[0], replace(COMPARACION.gwo[1], rutas_programadas=ruta_1(421))),
        ortools=replace(COMPARACION.ortools, rutas_programadas=(replace(RUTAS_ORTOOLS[0], salida_s=501),)),
    )

    leida = repositorio.obtener(repositorio.guardar(comparacion))

    salidas = [[r.salida_s for r in c.rutas_programadas] for c in (*leida.aco, *leida.gwo, leida.ortools)]
    assert salidas == [[301], [311], [], [421], [501]]


def prueba_una_comparacion_anterior_al_horario_se_lee_sin_horario_ni_salidas(repositorio) -> None:
    """Con el horario y las salidas en NULL, como quedan las guardadas antes, se lee con con_horario False y salidas None."""
    identificador = repositorio.guardar(COMPARACION)
    with connection.cursor() as cursor:
        cursor.execute("UPDATE comparacion_algoritmos SET hora_inicio_visita_s = NULL, hora_fin_visita_s = NULL")
        cursor.execute("UPDATE ruta_corrida SET salida_s = NULL")

    leida = repositorio.obtener(identificador)

    assert (leida.con_horario, leida.escenario) == (False, COMPARACION.escenario)
    assert {r.salida_s for c in (*leida.aco, *leida.gwo, leida.ortools) for r in c.rutas_programadas} == {None}


def prueba_lista_de_la_mas_nueva_a_la_mas_vieja_y_una_desconocida_es_none(repositorio) -> None:
    """La lista resume cada comparación con sus corridas por algoritmo; un id desconocido devuelve None."""
    primera = repositorio.guardar(COMPARACION)
    segunda = repositorio.guardar(replace(COMPARACION, aco=COMPARACION.aco[:1], gwo=COMPARACION.gwo[:1], instituciones=229))

    resumenes = repositorio.listar()

    assert [(r.id, r.corridas, r.instituciones) for r in resumenes] == [(segunda, 1, 229), (primera, 2, 3)]
    assert resumenes[1] == ResumenComparacion(primera, repositorio.obtener(primera).creada, 2, 3, Escenario(dias_habiles=15), PUBLICABLES)
    assert repositorio.obtener(segunda + 1) is None


def prueba_la_configuracion_solo_publica_comparaciones_existentes(repositorio) -> None:
    """comparacion_id de la configuración vigente es una clave foránea: con una inexistente no se guarda."""
    configuraciones = RepositorioConfiguracionPostgres()
    identificador = repositorio.guardar(COMPARACION)

    configuraciones.guardar(Configuracion(20, PUBLICABLES, identificador))
    with pytest.raises(IntegrityError), transaction.atomic():
        configuraciones.guardar(Configuracion(20, PUBLICABLES, identificador + 1))

    assert configuraciones.obtener() == Configuracion(20, PUBLICABLES, identificador)


@pytest.mark.parametrize("invalida", [
    replace(COMPARACION, aco=(replace(COMPARACION.aco[0], ventana_pct=100.5),)),
    replace(COMPARACION, aco=(COMPARACION.aco[0], COMPARACION.aco[0])),
    replace(COMPARACION, parametros=replace(PUBLICABLES, rho=0.0)),
    replace(COMPARACION, escenario=Escenario(dias_habiles=15, hora_inicio_visita_s=9 * 3600, hora_limite_servicio_s=9 * 3600)),
    replace(COMPARACION, escenario=Escenario(dias_habiles=15, velocidad_segura_kmh=121)),
    replace(COMPARACION, escenario=Escenario(dias_habiles=15, margen_contratiempos_pct=-1)),
])
def prueba_el_esquema_rechaza_ventanas_fuera_de_rango_semillas_repetidas_y_aco_no_publicable(repositorio, invalida) -> None:
    """Las restricciones CHECK y UNIQUE repiten las reglas en la base y no queda nada guardado."""
    with pytest.raises(IntegrityError), transaction.atomic():
        repositorio.guardar(invalida)

    assert repositorio.listar() == ()
