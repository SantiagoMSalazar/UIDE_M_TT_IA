"""Pruebas del GWO con claves aleatorias y Split: factibilidad, reproducibilidad, escuelas inalcanzables y calidad."""
import math

from pruebas.ruteo.prueba_aco import crear_instancia, optimo_por_fuerza_bruta
from ruteo.dominio.evaluacion import evaluar
from ruteo.dominio.gwo import ParametrosGwo, resolver_gwo
from ruteo.dominio.modelo import Escenario

RAPIDOS = ParametrosGwo(lobos=10, iteraciones=40, semilla=7)


def prueba_parametros_por_defecto_igualan_el_presupuesto_de_aco() -> None:
    """Por defecto 20 lobos por 150 iteraciones, semilla 0 y búsqueda local activa."""
    assert ParametrosGwo() == ParametrosGwo(lobos=20, iteraciones=150, semilla=0, busqueda_local=True)


def prueba_solucion_factible_visita_cada_escuela_una_vez() -> None:
    """Con Q y hora límite activos, la solución es factible y cubre cada escuela exactamente una vez."""
    escenario = Escenario(max_escuelas_por_ruta=4, hora_limite_servicio_s=7 * 3600 + 2 * 3600)
    instancia = crear_instancia(25, escenario)

    rutas = resolver_gwo(instancia, RAPIDOS)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 26))


def prueba_sin_busqueda_local_tambien_es_factible() -> None:
    """Sin búsqueda local entre rutas el Split y el 2-opt ya dan una solución factible."""
    escenario = Escenario(max_escuelas_por_ruta=4, hora_limite_servicio_s=7 * 3600 + 2 * 3600)
    instancia = crear_instancia(25, escenario)

    rutas = resolver_gwo(instancia, ParametrosGwo(lobos=5, iteraciones=5, busqueda_local=False))

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 26))


def prueba_misma_semilla_da_las_mismas_rutas() -> None:
    """El GWO es reproducible: misma instancia y misma semilla producen las mismas rutas."""
    instancia = crear_instancia(30, Escenario(max_escuelas_por_ruta=5))

    assert resolver_gwo(instancia, RAPIDOS) == resolver_gwo(instancia, RAPIDOS)


def prueba_encuentra_el_optimo_en_una_instancia_pequena() -> None:
    """En cinco escuelas con Q = 3 alcanza el óptimo de la fuerza bruta."""
    instancia = crear_instancia(5, Escenario(max_escuelas_por_ruta=3), semilla=3)

    rutas = resolver_gwo(instancia, RAPIDOS)

    assert evaluar(instancia, rutas).factible is True
    assert math.isclose(evaluar(instancia, rutas).distancia_total_m, optimo_por_fuerza_bruta(instancia))


def prueba_escuela_inalcanzable_queda_sola_y_se_reporta() -> None:
    """Una escuela que no se puede atender ni sola no se descarta: va en su propia ruta y el evaluador la reporta."""
    instancia = crear_instancia(8, Escenario(max_escuelas_por_ruta=4), lejana=3)

    rutas = resolver_gwo(instancia, RAPIDOS)

    assert (3,) in rutas
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 9))
    assert len(evaluar(instancia, rutas).incumplimientos) == 1
    assert "termina el servicio en la escuela 10H00003" in evaluar(instancia, rutas).incumplimientos[0]
