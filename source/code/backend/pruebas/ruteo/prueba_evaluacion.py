"""Pruebas del dominio de ruteo: instancia, evaluador de factibilidad y cronograma."""
import pytest

from ruteo.dominio.evaluacion import evaluar, planificar_cronograma
from ruteo.dominio.modelo import Escenario, Escuela, Instancia, Punto


def crear_instancia(escenario: Escenario = Escenario()) -> Instancia:
    """Instancia de tres escuelas con 10 minutos y 5 km entre cualquier par de nodos."""
    escuelas = tuple(Escuela(f"10H0000{i}", f"Escuela {i}", Punto(0.3 + i / 100, -78.1)) for i in range(1, 4))
    distancias = tuple(tuple(0.0 if i == j else 5000.0 for j in range(4)) for i in range(4))
    tiempos = tuple(tuple(0.0 if i == j else 600.0 for j in range(4)) for i in range(4))
    return Instancia(Punto(0.3517, -78.1222), escuelas, distancias, tiempos, escenario)


def prueba_escenario_base_por_defecto() -> None:
    """El escenario por defecto es el base del pliego y de los supuestos de la tesis."""
    escenario = Escenario()

    assert (escenario.vehiculos, escenario.dias_habiles, escenario.max_escuelas_por_ruta) == (3, 10, 12)
    assert escenario.tiempo_servicio_s == 1200
    assert escenario.hora_salida_s == 7 * 3600
    assert escenario.hora_limite_servicio_s == 16 * 3600
    assert escenario.max_rutas == 30


@pytest.mark.parametrize("campo", ["vehiculos", "dias_habiles", "max_escuelas_por_ruta"])
def prueba_escenario_rechaza_valores_menores_a_uno(campo: str) -> None:
    """K, D y Q deben ser al menos 1."""
    with pytest.raises(ValueError, match=f"{campo} debe ser al menos 1"):
        Escenario(**{campo: 0})


def prueba_instancia_rechaza_matriz_de_tamano_incorrecto() -> None:
    """Las matrices deben cubrir el depósito y cada escuela."""
    instancia = crear_instancia()

    with pytest.raises(ValueError, match="matriz de distancias debe ser de 4 x 4"):
        Instancia(instancia.deposito, instancia.escuelas, instancia.distancias_m[:3], instancia.tiempos_s, Escenario())
    with pytest.raises(ValueError, match="matriz de tiempos debe ser de 4 x 4"):
        Instancia(instancia.deposito, instancia.escuelas, instancia.distancias_m, ((0.0,) * 3,) * 4, Escenario())


def prueba_solucion_factible_suma_la_distancia_de_cada_ruta() -> None:
    """Dos rutas que cubren las tres escuelas una vez son factibles."""
    evaluacion = evaluar(crear_instancia(), ((1, 2), (3,)))

    assert evaluacion.factible is True
    assert evaluacion.incumplimientos == ()
    assert evaluacion.distancia_total_m == 25000.0
    assert evaluacion.rutas == ((1, 2), (3,))


def prueba_reporta_escuelas_no_visitadas_y_repetidas() -> None:
    """Cada escuela se visita exactamente una vez en el horizonte."""
    evaluacion = evaluar(crear_instancia(), ((1, 1), (2,)))

    assert evaluacion.factible is False
    assert evaluacion.incumplimientos == (
        "la escuela 10H00001 se visita 2 veces",
        "la escuela 10H00003 no se visita",
    )


def prueba_reporta_nodos_fuera_de_rango_y_rutas_vacias() -> None:
    """Una ruta solo puede contener escuelas existentes y no puede estar vacía."""
    evaluacion = evaluar(crear_instancia(), ((1, 2, 3), (), (0, 4)))

    assert evaluacion.factible is False
    assert evaluacion.incumplimientos == (
        "la ruta 2 está vacía",
        "la ruta 3 contiene el nodo 0, que no es una escuela",
        "la ruta 3 contiene el nodo 4, que no es una escuela",
    )


def prueba_reporta_rutas_con_mas_escuelas_que_el_maximo() -> None:
    """Ninguna ruta supera Q escuelas."""
    evaluacion = evaluar(crear_instancia(Escenario(max_escuelas_por_ruta=2)), ((1, 2, 3),))

    assert evaluacion.incumplimientos == ("la ruta 1 visita 3 escuelas y el máximo es 2",)


def prueba_servicio_justo_en_el_limite_es_factible_y_despues_no() -> None:
    """Terminar exactamente a la hora límite cumple; después no. El regreso al depósito no cuenta."""
    en_limite = Escenario(hora_salida_s=7 * 3600, hora_limite_servicio_s=8 * 3600)
    antes = Escenario(hora_salida_s=7 * 3600, hora_limite_servicio_s=7 * 3600 + 59 * 60)

    assert evaluar(crear_instancia(en_limite), ((1, 2), (3,))).factible is True
    assert evaluar(crear_instancia(antes), ((1, 2), (3,))).incumplimientos == (
        "la ruta 1 termina el servicio en la escuela 10H00002 a las 08:00, después de las 07:59",
    )


def prueba_reporta_mas_rutas_que_vehiculos_por_dias() -> None:
    """Como máximo K x D rutas en el horizonte."""
    evaluacion = evaluar(crear_instancia(Escenario(vehiculos=1, dias_habiles=2)), ((1,), (2,), (3,)))

    assert evaluacion.incumplimientos == ("se usan 3 rutas y el máximo es 2 (1 vehículos x 2 días)",)


def prueba_cronograma_asigna_hasta_k_rutas_por_dia() -> None:
    """Las rutas se reparten en orden: K por día, una por vehículo."""
    cronograma = planificar_cronograma(4, Escenario(vehiculos=3))

    assert [(asignacion.ruta, asignacion.dia, asignacion.vehiculo) for asignacion in cronograma] == [
        (1, 1, 1),
        (2, 1, 2),
        (3, 1, 3),
        (4, 2, 1),
    ]
