"""Pruebas del resolvedor de referencia OR-Tools: óptimo conocido, capacidad, hora límite, factibilidad, escuela inalcanzable y error sin solución."""
import pytest

from pruebas.ruteo.prueba_aco import crear_instancia
from pruebas.ruteo.prueba_clarke_wright import instancia_a_mano
from ruteo.aplicacion.puertos import ErrorResolvedorReferencia
from ruteo.dominio.evaluacion import evaluar
from ruteo.dominio.modelo import Escenario
from ruteo.infraestructura.resolvedor_ortools import ResolvedorOrTools

resolvedor = ResolvedorOrTools(limite_segundos=1)


def prueba_encuentra_el_optimo_conocido() -> None:
    """Con 6000 kits por escuela y camión de 15000 el óptimo es 1→2 y 3↔4 con 45 km."""
    instancia = instancia_a_mano()

    rutas = resolvedor.resolver(instancia)

    assert (1, 2) in rutas
    assert len(rutas) == 2
    assert evaluar(instancia, rutas).distancia_total_m == 45000.0


def prueba_es_factible_respeta_la_capacidad_y_visita_cada_escuela_una_vez() -> None:
    """En una instancia aleatoria con capacidad y hora límite activas el evaluador no reporta incumplimientos."""
    instancia = crear_instancia(40, Escenario(capacidad_camion=4, hora_limite_servicio_s=9 * 3600))

    rutas = resolvedor.resolver(instancia)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 41))
    assert max(len(ruta) for ruta in rutas) <= 4
    assert all(ruta for ruta in rutas)


def prueba_la_dimension_de_carga_cuenta_kits_y_no_escuelas() -> None:
    """Con 40 kits por escuela y capacidad de 100 ninguna ruta lleva más de dos escuelas, aunque haya rutas de sobra."""
    instancia = crear_instancia(15, Escenario(capacidad_camion=100), demanda=40)

    rutas = resolvedor.resolver(instancia)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert max(sum(instancia.kits[nodo - 1] for nodo in ruta) for ruta in rutas) <= 100


def prueba_hora_limite_corta_las_rutas_aunque_la_capacidad_lo_permita() -> None:
    """Si el tiempo solo alcanza para dos escuelas, ninguna ruta tiene más aunque quepan más kits."""
    escenario = Escenario(tiempo_servicio_s=3600, hora_inicio_visita_s=0, hora_limite_servicio_s=7 * 3600 + 2 * 3600 + 1800)
    instancia = crear_instancia(10, escenario)

    rutas = resolvedor.resolver(instancia)

    assert evaluar(instancia, rutas).factible is True
    assert max(len(ruta) for ruta in rutas) == 2


def prueba_escuela_inalcanzable_queda_sola_y_se_reporta() -> None:
    """Una escuela que no se puede atender ni sola va en su propia ruta y el evaluador la reporta."""
    instancia = crear_instancia(8, Escenario(capacidad_camion=4), lejana=3)

    rutas = resolvedor.resolver(instancia)

    assert (3,) in rutas
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 9))
    assert len(evaluar(instancia, rutas).incumplimientos) == 1
    assert "termina el servicio en la escuela 10H00003" in evaluar(instancia, rutas).incumplimientos[0]


def prueba_sin_solucion_lanza_error_claro() -> None:
    """Si las rutas disponibles no alcanzan para todos los kits, falla con un mensaje en español con la capacidad."""
    instancia = crear_instancia(5, Escenario(vehiculos=1, dias_habiles=1, capacidad_camion=2))

    with pytest.raises(ErrorResolvedorReferencia, match="^OR-Tools no encontró solución en 1 s con 1 rutas de hasta 2 kits$"):
        resolvedor.resolver(instancia)
