"""Pruebas del resolvedor de referencia OR-Tools: óptimo conocido, Q, hora límite, factibilidad, escuela inalcanzable y error sin solución."""
import pytest

from pruebas.ruteo.prueba_aco import crear_instancia
from pruebas.ruteo.prueba_clarke_wright import instancia_a_mano
from ruteo.aplicacion.puertos import ErrorResolvedorReferencia
from ruteo.dominio.evaluacion import evaluar
from ruteo.dominio.modelo import Escenario
from ruteo.infraestructura.resolvedor_ortools import ResolvedorOrTools

resolvedor = ResolvedorOrTools(limite_segundos=1)


def prueba_encuentra_el_optimo_conocido() -> None:
    """Con Q = 2 el óptimo es 1→2 y 3↔4 con 45 km."""
    instancia = instancia_a_mano()

    rutas = resolvedor.resolver(instancia)

    assert (1, 2) in rutas
    assert len(rutas) == 2
    assert evaluar(instancia, rutas).distancia_total_m == 45000.0


def prueba_es_factible_respeta_q_y_visita_cada_escuela_una_vez() -> None:
    """En una instancia aleatoria con Q y hora límite activos el evaluador no reporta incumplimientos."""
    instancia = crear_instancia(40, Escenario(max_escuelas_por_ruta=4, hora_limite_servicio_s=9 * 3600))

    rutas = resolvedor.resolver(instancia)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 41))
    assert max(len(ruta) for ruta in rutas) <= 4
    assert all(ruta for ruta in rutas)


def prueba_hora_limite_corta_las_rutas_aunque_q_lo_permita() -> None:
    """Si el tiempo solo alcanza para dos escuelas, ninguna ruta tiene más aunque Q sea mayor."""
    escenario = Escenario(tiempo_servicio_s=3600, hora_limite_servicio_s=7 * 3600 + 2 * 3600 + 1800)
    instancia = crear_instancia(10, escenario)

    rutas = resolvedor.resolver(instancia)

    assert evaluar(instancia, rutas).factible is True
    assert max(len(ruta) for ruta in rutas) == 2


def prueba_escuela_inalcanzable_queda_sola_y_se_reporta() -> None:
    """Una escuela que no se puede atender ni sola va en su propia ruta y el evaluador la reporta."""
    instancia = crear_instancia(8, Escenario(max_escuelas_por_ruta=4), lejana=3)

    rutas = resolvedor.resolver(instancia)

    assert (3,) in rutas
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 9))
    assert len(evaluar(instancia, rutas).incumplimientos) == 1
    assert "termina el servicio en la escuela 10H00003" in evaluar(instancia, rutas).incumplimientos[0]


def prueba_sin_solucion_lanza_error_claro() -> None:
    """Si las rutas disponibles no alcanzan para todas las escuelas, falla con un mensaje en español."""
    instancia = crear_instancia(5, Escenario(vehiculos=1, dias_habiles=1, max_escuelas_por_ruta=2))

    with pytest.raises(ErrorResolvedorReferencia, match="OR-Tools no encontró solución"):
        resolvedor.resolver(instancia)
