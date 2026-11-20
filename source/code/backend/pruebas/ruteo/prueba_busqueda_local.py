"""Pruebas de la búsqueda local entre rutas: relocate, swap, capacidad, hora límite y factibilidad."""
import numpy as np

from pruebas.ruteo.prueba_aco import crear_instancia
from ruteo.dominio.aco import ParametrosAco, resolver_aco
from ruteo.dominio.busqueda_local import mejorar_entre_rutas
from ruteo.dominio.evaluacion import evaluar
from ruteo.dominio.modelo import Escenario

SALIDA = 7 * 3600


def mejorar_en_linea(posiciones_km: list[float], rutas, escenario: Escenario = Escenario(), kits=None):
    """Mejora rutas sobre escuelas en una recta, con un kit por escuela si no se indican; ir hacia una de menor número cuesta 1 m más."""
    puntos = [0.0, *posiciones_km]
    distancias = np.array(
        [[1000 * abs(a - b) + (i > j > 0) for j, b in enumerate(puntos)] for i, a in enumerate(puntos)], dtype=float
    )
    cargas = np.array([0, *(kits or [1] * len(posiciones_km))])
    return mejorar_entre_rutas(distancias, distancias / 10, cargas, escenario, rutas)


def prueba_relocate_une_rutas_y_elimina_la_vacia() -> None:
    """Mover la escuela 1 a la ruta de la 2 ahorra 20 km; la ruta vacía desaparece y la 3 queda igual."""
    assert mejorar_en_linea([10, 20, -10], ((1,), (2,), (3,))) == ((1, 2), (3,))


def prueba_swap_intercambia_escuelas_cuando_la_capacidad_impide_mover() -> None:
    """Con capacidad para dos escuelas no cabe ningún relocate entre rutas; intercambiar 3 y 2 baja de 84 km a 44 km."""
    rutas = mejorar_en_linea([10, 11, -10, -11], ((1, 3), (2, 4)), Escenario(capacidad_camion=2))

    assert rutas == ((1, 2), (3, 4))


def prueba_swap_que_excede_la_capacidad_se_rechaza() -> None:
    """Con 2, 2, 1 y 1 kits y capacidad 3, el swap que acorta deja una ruta con 4 kits y no se aplica."""
    rutas = mejorar_en_linea([10, 11, -10, -11], ((1, 3), (2, 4)), Escenario(capacidad_camion=3), [2, 2, 1, 1])

    assert rutas == ((1, 3), (2, 4))


def prueba_relocate_que_excede_la_capacidad_se_rechaza_y_en_el_borde_se_acepta() -> None:
    """Con 6 y 5 kits, unir las rutas pide 11: se rechaza con capacidad 10 y se acepta con 11."""
    assert mejorar_en_linea([10, 20], ((1,), (2,)), Escenario(capacidad_camion=10), [6, 5]) == ((1,), (2,))
    assert mejorar_en_linea([10, 20], ((1,), (2,)), Escenario(capacidad_camion=11), [6, 5]) == ((1, 2),)


def prueba_hora_limite_se_respeta_sin_contar_el_regreso() -> None:
    """Unir 1 y 2 termina el servicio a salida + 4400 s: se acepta en el límite y se rechaza un segundo antes."""
    en_limite = Escenario(hora_inicio_visita_s=0, hora_limite_servicio_s=SALIDA + 4400, tiempo_servicio_s=1200)
    antes = Escenario(hora_inicio_visita_s=0, hora_limite_servicio_s=SALIDA + 4399, tiempo_servicio_s=1200)

    assert mejorar_en_linea([10, 20], ((1,), (2,)), en_limite) == ((1, 2),)
    assert mejorar_en_linea([10, 20], ((1,), (2,)), antes) == ((1,), (2,))


def prueba_mejora_sin_perder_ni_repetir_escuelas_y_es_factible() -> None:
    """Sobre la solución del ACO sin búsqueda local, el resultado es factible, no más largo y cubre cada escuela una vez."""
    escenario = Escenario(capacidad_camion=4, hora_limite_servicio_s=SALIDA + 2 * 3600)
    instancia = crear_instancia(40, escenario)
    inicial = resolver_aco(instancia, ParametrosAco(hormigas=5, iteraciones=5, semilla=3, busqueda_local=False))
    distancias, tiempos = np.asarray(instancia.distancias_m), np.asarray(instancia.tiempos_s)
    cargas = np.array([0, *instancia.kits])

    rutas = mejorar_entre_rutas(distancias, tiempos, cargas, escenario, inicial)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 41))
    assert evaluar(instancia, rutas).distancia_total_m < evaluar(instancia, inicial).distancia_total_m
    assert rutas == mejorar_entre_rutas(distancias, tiempos, cargas, escenario, inicial)
