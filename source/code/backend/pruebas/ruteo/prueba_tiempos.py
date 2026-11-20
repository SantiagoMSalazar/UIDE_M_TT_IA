"""Pruebas de los tiempos de viaje a velocidad segura con margen para contratiempos, comunes a todos los motores."""
from dataclasses import replace

import pytest

from pruebas.ruteo.prueba_ejecutar_ruteo import DEPOSITO, ESCUELAS, FuenteFija, RepositorioFijo, velocidades
from ruteo.aplicacion.ejecutar_ruteo import armar_instancia, escenario_de_flota
from ruteo.aplicacion.puertos import VehiculoEjecucion
from ruteo.dominio.modelo import Escenario
from ruteo.dominio.tiempos import tiempos_seguros

DISTANCIAS = [[0.0, 5000.0, 10000.0], [5000.0, 0.0, 30000.0], [10000.0, 30000.0, 0.0]]
TIEMPOS = [[0.0, 600.0, 300.0], [600.0, 0.0, 1800.0], [300.0, 1800.0, 0.0]]


def prueba_por_defecto_la_velocidad_segura_es_60_km_h_y_el_margen_15_por_ciento() -> None:
    """El escenario por defecto limita los viajes a 60 km/h y les suma un 15 % para contratiempos."""
    escenario = Escenario()

    assert (escenario.velocidad_segura_kmh, escenario.margen_contratiempos_pct) == (60, 15)


def prueba_cada_viaje_dura_el_mayor_entre_osrm_y_la_velocidad_segura_mas_el_margen() -> None:
    """5 km en 10 min (30 km/h) quedan en 10 min + 15 %; 10 km en 5 min (120 km/h) pasan a 10 min a 60 km/h + 15 %; 30 km en 30 min (60 km/h) quedan en 30 min + 15 %; la diagonal sigue en 0."""
    assert tiempos_seguros(DISTANCIAS, TIEMPOS, 60, 15) == [[0.0, 690.0, 690.0], [690.0, 0.0, 2070.0], [690.0, 2070.0, 0.0]]


def prueba_la_velocidad_y_el_margen_cambian_cada_viaje() -> None:
    """A 20 km/h con 10 %: 5 km pasan de 10 a 15 min, 10 km a 30 min y 30 km a 90 min, más el 10 %."""
    assert tiempos_seguros(DISTANCIAS, TIEMPOS, 20, 10) == [[0.0, 990.0, 1980.0], [990.0, 0.0, 5940.0], [1980.0, 5940.0, 0.0]]


def prueba_sin_margen_y_con_un_tope_que_ningun_viaje_supera_los_tiempos_son_los_de_osrm() -> None:
    """Con margen 0 y tope de 120 km/h, que ningún par supera, los tiempos son los de OSRM: el comportamiento anterior."""
    assert tiempos_seguros(DISTANCIAS, TIEMPOS, 120, 0) == TIEMPOS


def prueba_la_instancia_usa_los_tiempos_seguros_del_escenario_y_conserva_las_distancias() -> None:
    """La matriz de tiempos de la instancia, común a todos los motores, sale de OSRM con el tope y el margen del escenario; las distancias no cambian."""
    escenario = Escenario(velocidad_segura_kmh=20, margen_contratiempos_pct=10)

    instancia, _, _ = armar_instancia(RepositorioFijo(ESCUELAS), FuenteFija(), DEPOSITO, escenario, velocidades())

    assert instancia.tiempos_s == [[0.0 if i == j else 990.0 for j in range(4)] for i in range(4)]
    assert instancia.distancias_m == [[0.0 if i == j else 5000.0 for j in range(4)] for i in range(4)]


@pytest.mark.parametrize(("velocidad", "margen", "viaje"), [(60, 15, 690.0), (120, 0, 600.0)])
def prueba_la_instancia_por_defecto_suma_el_margen_y_sin_el_es_la_de_osrm(velocidad: int, margen: int, viaje: float) -> None:
    """Con 60 km/h y 15 % los 10 min de OSRM pasan a 11 min 30 s; con 120 km/h y 0 % quedan los 10 min de OSRM."""
    escenario = Escenario(velocidad_segura_kmh=velocidad, margen_contratiempos_pct=margen)

    instancia, _, _ = armar_instancia(RepositorioFijo(ESCUELAS), FuenteFija(), DEPOSITO, escenario, velocidades())

    assert instancia.tiempos_s == [[0.0 if i == j else viaje for j in range(4)] for i in range(4)]


def prueba_el_escenario_de_la_flota_conserva_la_velocidad_segura_y_el_margen() -> None:
    """Al armar el escenario con la flota se copian la velocidad segura y el margen del escenario dado."""
    escenario = replace(Escenario(), velocidad_segura_kmh=40, margen_contratiempos_pct=25)

    con_flota = escenario_de_flota(escenario, (VehiculoEjecucion(1, "Grande", "Camión", "IBA-1234", "Juan", 1000),))

    assert (con_flota.velocidad_segura_kmh, con_flota.margen_contratiempos_pct) == (40, 25)
