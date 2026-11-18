"""Pruebas del Split óptimo: rutas y costo exactos, Q y hora límite con su borde."""
import numpy as np

from ruteo.dominio.modelo import Escenario
from ruteo.dominio.split import dividir

SALIDA = 7 * 3600


def dividir_en_linea(escenario: Escenario, permutacion=(1, 2, 3)):
    """Parte una permutación de escuelas a 10, 20 y 30 km del depósito sobre una recta, a 10 m/s."""
    puntos = [0.0, 10.0, 20.0, 30.0]
    distancias = np.array([[1000 * abs(a - b) for b in puntos] for a in puntos])
    return dividir(np.array([permutacion]), distancias, distancias / 10, escenario)[0]


def prueba_elige_la_particion_mas_corta_que_cabe_en_q() -> None:
    """Con Q = 2, (1)(2 3) cuesta 80 km y le gana a (1 2)(3) con 100 km; con Q = 3 una sola ruta de 60 km."""
    assert dividir_en_linea(Escenario(max_escuelas_por_ruta=2)) == (((1,), (2, 3)), 80000.0)
    assert dividir_en_linea(Escenario(max_escuelas_por_ruta=3)) == (((1, 2, 3),), 60000.0)


def prueba_respeta_el_orden_de_la_permutacion() -> None:
    """La permutación (3, 1, 2) solo se corta, no se reordena: una ruta de 80 km y no la de 60 km en orden 1, 2, 3."""
    assert dividir_en_linea(Escenario(max_escuelas_por_ruta=3), (3, 1, 2)) == (((3, 1, 2),), 80000.0)


def prueba_hora_limite_se_acepta_en_el_borde_y_se_rechaza_un_segundo_antes() -> None:
    """La ruta (2 3) termina el servicio a salida + 5400 s: cabe en ese límite y no un segundo antes."""
    en_limite = Escenario(max_escuelas_por_ruta=2, tiempo_servicio_s=1200, hora_limite_servicio_s=SALIDA + 5400)
    antes = Escenario(max_escuelas_por_ruta=2, tiempo_servicio_s=1200, hora_limite_servicio_s=SALIDA + 5399)

    assert dividir_en_linea(en_limite) == (((1,), (2, 3)), 80000.0)
    assert dividir_en_linea(antes) == (((1, 2), (3,)), 100000.0)


def prueba_parte_varias_permutaciones_a_la_vez() -> None:
    """Cada fila es una permutación independiente con su propio resultado."""
    puntos = [0.0, 10.0, 20.0, 30.0]
    distancias = np.array([[1000 * abs(a - b) for b in puntos] for a in puntos])

    resultado = dividir(np.array([[1, 2, 3], [3, 2, 1]]), distancias, distancias / 10, Escenario(max_escuelas_por_ruta=3))

    assert resultado == [(((1, 2, 3),), 60000.0), (((3, 2, 1),), 60000.0)]
