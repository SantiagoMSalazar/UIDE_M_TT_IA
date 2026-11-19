"""Pruebas del ACO (MAX-MIN Ant System con 2-opt): factibilidad, capacidad, reproducibilidad y calidad."""
import itertools
import math
import random

from ruteo.dominio.aco import ParametrosAco, resolver_aco
from ruteo.dominio.evaluacion import distancia_ruta_m, evaluar, fines_de_servicio_s
from ruteo.dominio.modelo import Escenario, Escuela, Instancia, Punto

RAPIDOS = ParametrosAco(hormigas=10, iteraciones=40, semilla=7)


def crear_instancia(n: int, escenario: Escenario, semilla: int = 1, lejana: int | None = None, demanda: int = 1) -> Instancia:
    """Instancia euclidiana aleatoria a 40 km/h con `demanda` kits por escuela; la escuela `lejana`, si existe, queda a 1000 km."""
    azar = random.Random(semilla)
    puntos = [(0.0, 0.0)] + [(azar.uniform(-20, 20), azar.uniform(-20, 20)) for _ in range(n)]
    if lejana is not None:
        puntos[lejana] = (1000.0, 0.0)
    distancias = tuple(tuple(math.dist(a, b) * 1000 for b in puntos) for a in puntos)
    tiempos = tuple(tuple(d / (40 / 3.6) for d in fila) for fila in distancias)
    escuelas = tuple(Escuela(f"10H{i:05d}", f"Escuela {i}", Punto(x, y), demanda) for i, (x, y) in enumerate(puntos[1:], 1))
    return Instancia(Punto(0.3517, -78.1222), escuelas, distancias, tiempos, escenario)


def optimo_por_fuerza_bruta(instancia: Instancia) -> float:
    """Menor distancia total entre todas las particiones ordenadas factibles en capacidad y hora límite."""
    n, mejor = len(instancia.escuelas), math.inf
    for orden in itertools.permutations(range(1, n + 1)):
        for cortes in itertools.product((False, True), repeat=n - 1):
            rutas, actual = [], [orden[0]]
            for nodo, cortar in zip(orden[1:], cortes):
                if cortar:
                    rutas.append(tuple(actual))
                    actual = []
                actual.append(nodo)
            rutas.append(tuple(actual))
            if evaluar(instancia, tuple(rutas)).factible:
                mejor = min(mejor, sum(distancia_ruta_m(instancia, ruta) for ruta in rutas))
    return mejor


def prueba_parametros_por_defecto_son_configurables() -> None:
    """Hormigas, iteraciones, alfa, beta, rho y semilla se pueden cambiar."""
    parametros = ParametrosAco(hormigas=3, iteraciones=4, alfa=2.0, beta=3.0, rho=0.1, semilla=9)

    assert (parametros.hormigas, parametros.iteraciones, parametros.alfa) == (3, 4, 2.0)
    assert (parametros.beta, parametros.rho, parametros.semilla) == (3.0, 0.1, 9)


def prueba_solucion_factible_visita_cada_escuela_una_vez() -> None:
    """Con capacidad y hora límite activas, la solución es factible y cubre cada escuela exactamente una vez."""
    escenario = Escenario(capacidad_camion=4, hora_limite_servicio_s=7 * 3600 + 2 * 3600)
    instancia = crear_instancia(25, escenario)

    rutas = resolver_aco(instancia, RAPIDOS)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 26))
    assert all(1 <= len(ruta) <= 4 for ruta in rutas)
    assert all(max(fines_de_servicio_s(instancia, ruta)) <= escenario.hora_limite_servicio_s for ruta in rutas)


def prueba_la_carga_de_cada_ruta_no_supera_la_capacidad() -> None:
    """Con 40 kits por escuela y capacidad de 100 ninguna ruta lleva más de dos escuelas."""
    instancia = crear_instancia(15, Escenario(capacidad_camion=100), demanda=40)

    rutas = resolver_aco(instancia, RAPIDOS)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert max(sum(instancia.kits[nodo - 1] for nodo in ruta) for ruta in rutas) <= 100


def prueba_hora_limite_corta_las_rutas_aunque_la_capacidad_lo_permita() -> None:
    """Si el tiempo solo alcanza para dos escuelas, ninguna ruta tiene más aunque quepan más kits."""
    escenario = Escenario(capacidad_camion=12, tiempo_servicio_s=3600, hora_limite_servicio_s=7 * 3600 + 2 * 3600 + 1800)
    instancia = crear_instancia(10, escenario)

    rutas = resolver_aco(instancia, RAPIDOS)

    assert evaluar(instancia, rutas).factible is True
    assert max(len(ruta) for ruta in rutas) <= 2


def prueba_misma_semilla_da_las_mismas_rutas() -> None:
    """El ACO es reproducible: misma instancia y misma semilla producen las mismas rutas."""
    instancia = crear_instancia(30, Escenario(capacidad_camion=5))

    assert resolver_aco(instancia, RAPIDOS) == resolver_aco(instancia, RAPIDOS)


def prueba_encuentra_el_optimo_en_una_instancia_pequena() -> None:
    """En cinco escuelas con capacidad para tres alcanza el óptimo de la fuerza bruta."""
    instancia = crear_instancia(5, Escenario(capacidad_camion=3), semilla=3)

    rutas = resolver_aco(instancia, RAPIDOS)

    assert evaluar(instancia, rutas).factible is True
    assert math.isclose(evaluar(instancia, rutas).distancia_total_m, optimo_por_fuerza_bruta(instancia))


def prueba_escuela_inalcanzable_queda_sola_y_se_reporta() -> None:
    """Una escuela que no se puede atender ni sola no se descarta: va en su propia ruta y el evaluador la reporta."""
    instancia = crear_instancia(8, Escenario(capacidad_camion=4), lejana=3)

    rutas = resolver_aco(instancia, RAPIDOS)

    assert (3,) in rutas
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 9))
    assert len(evaluar(instancia, rutas).incumplimientos) == 1
    assert evaluar(instancia, rutas).incumplimientos[0].startswith("la ruta ")
    assert "termina el servicio en la escuela 10H00003" in evaluar(instancia, rutas).incumplimientos[0]
