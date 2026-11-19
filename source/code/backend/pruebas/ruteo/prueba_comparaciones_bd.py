"""Pruebas de integración del repositorio de comparaciones sobre las funciones almacenadas de PostgreSQL."""
from dataclasses import replace

import pytest
from django.db import IntegrityError, transaction

from pruebas.ruteo.prueba_comparaciones import COMPARACION, PUBLICABLES
from pruebas.ruteo.prueba_ejecutar_ruteo import ESCUELAS
from ruteo.aplicacion.puertos import Institucion, ResumenComparacion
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
])
def prueba_el_esquema_rechaza_ventanas_fuera_de_rango_semillas_repetidas_y_aco_no_publicable(repositorio, invalida) -> None:
    """Las restricciones CHECK y UNIQUE repiten las reglas en la base y no queda nada guardado."""
    with pytest.raises(IntegrityError), transaction.atomic():
        repositorio.guardar(invalida)

    assert repositorio.listar() == ()
