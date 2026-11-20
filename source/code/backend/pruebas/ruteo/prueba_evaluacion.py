"""Pruebas del dominio de ruteo: instancia, evaluador de factibilidad y cronograma."""
import pytest

from ruteo.dominio.evaluacion import evaluar, planificar_cronograma
from ruteo.dominio.modelo import Escenario, Escuela, Instancia, Punto


def crear_instancia(escenario: Escenario = Escenario(), demandas: tuple[int, ...] = (0, 0, 0)) -> Instancia:
    """Instancia de tres escuelas con sus demandas y 10 minutos y 5 km entre cualquier par de nodos."""
    escuelas = tuple(
        Escuela(f"10H0000{i}", f"Escuela {i}", Punto(0.3 + i / 100, -78.1), demanda) for i, demanda in enumerate(demandas, 1)
    )
    distancias = tuple(tuple(0.0 if i == j else 5000.0 for j in range(4)) for i in range(4))
    tiempos = tuple(tuple(0.0 if i == j else 600.0 for j in range(4)) for i in range(4))
    return Instancia(Punto(0.3517, -78.1222), escuelas, distancias, tiempos, escenario)


def prueba_escenario_base_por_defecto() -> None:
    """El escenario por defecto es el base del pliego y de los supuestos de la tesis."""
    escenario = Escenario()

    assert (escenario.vehiculos, escenario.dias_habiles, escenario.capacidad_camion) == (3, 10, 15000)
    assert not hasattr(escenario, "max_escuelas_por_ruta")
    assert escenario.tiempo_servicio_s == 1200
    assert escenario.hora_salida_s == 7 * 3600
    assert escenario.hora_limite_servicio_s == 16 * 3600
    assert escenario.max_rutas == 30


@pytest.mark.parametrize("campo", ["vehiculos", "dias_habiles", "capacidad_camion"])
def prueba_escenario_rechaza_valores_menores_a_uno(campo: str) -> None:
    """Vehículos, días hábiles y capacidad del camión deben ser al menos 1; 1 es válido."""
    with pytest.raises(ValueError, match=f"^{campo} debe ser al menos 1$"):
        Escenario(**{campo: 0})
    assert getattr(Escenario(**{campo: 1}), campo) == 1


def prueba_escuela_rechaza_demanda_negativa() -> None:
    """La demanda en kits no puede ser negativa; cero es válido."""
    with pytest.raises(ValueError, match="^demanda debe ser al menos 0$"):
        Escuela("10H00001", "Escuela 1", Punto(0.3, -78.1), -1)
    assert Escuela("10H00001", "Escuela 1", Punto(0.3, -78.1), 0).demanda == 0


def prueba_instancia_toma_los_kits_de_la_demanda_de_cada_escuela() -> None:
    """Sin kits explícitos, cada nodo entrega la demanda de su escuela; si se dan, debe haber uno por escuela."""
    instancia = crear_instancia(demandas=(5, 0, 7))

    assert instancia.kits == (5, 0, 7)
    with pytest.raises(ValueError, match="^kits debe tener 3 valores, uno por escuela$"):
        Instancia(instancia.deposito, instancia.escuelas, instancia.distancias_m, instancia.tiempos_s, Escenario(), (1, 2))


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


def prueba_reporta_rutas_cuya_carga_supera_la_capacidad() -> None:
    """La carga de una ruta es la suma de sus kits: 6 cabe en 6 y no en 5, sin importar cuántas escuelas visite."""
    rutas = ((1, 2), (3,))

    assert evaluar(crear_instancia(Escenario(capacidad_camion=6), (3, 3, 4)), rutas).factible is True
    assert evaluar(crear_instancia(Escenario(capacidad_camion=5), (3, 3, 4)), rutas).incumplimientos == (
        "la ruta 1 lleva 6 kits y la capacidad es 5",
    )


def prueba_servicio_justo_en_el_limite_es_factible_y_despues_no() -> None:
    """Terminar exactamente a la hora límite cumple; después no. El regreso al depósito no cuenta."""
    en_limite = Escenario(hora_salida_s=7 * 3600, hora_inicio_visita_s=0, hora_limite_servicio_s=8 * 3600)
    antes = Escenario(hora_salida_s=7 * 3600, hora_inicio_visita_s=0, hora_limite_servicio_s=7 * 3600 + 59 * 60)

    assert evaluar(crear_instancia(en_limite), ((1, 2), (3,))).factible is True
    assert evaluar(crear_instancia(antes), ((1, 2), (3,))).incumplimientos == (
        "la ruta 1 termina el servicio en la escuela 10H00002 a las 08:00, después de las 07:59",
    )


def prueba_mas_rutas_que_vehiculos_por_dias_ya_no_es_un_incumplimiento() -> None:
    """Las rutas que no caben en K x D quedan pendientes en el cronograma, no como incumplimiento."""
    evaluacion = evaluar(crear_instancia(Escenario(vehiculos=1, dias_habiles=2)), ((1,), (2,), (3,)))

    assert evaluacion.incumplimientos == ()


def prueba_cronograma_no_pasa_del_ultimo_dia_habil() -> None:
    """Con 3 vehículos y 2 días solo se programan 6 de 7 rutas: una por vehículo y día."""
    cronograma = planificar_cronograma(7, Escenario(vehiculos=3, dias_habiles=2))

    assert [(asignacion.ruta, asignacion.dia, asignacion.vehiculo) for asignacion in cronograma] == [
        (1, 1, 1), (2, 1, 2), (3, 1, 3), (4, 2, 1), (5, 2, 2), (6, 2, 3),
    ]


def prueba_cronograma_con_turnos_escasos_programa_primero_las_rutas_de_mayor_carga() -> None:
    """Un vehículo de 10 kits en dos días con rutas de 3, 10 y 7: va la de 10 el día 1, la de 7 el día 2 y la de 3 queda fuera."""
    cronograma = planificar_cronograma(3, Escenario(vehiculos=1, dias_habiles=2, capacidad_camion=10), (3, 10, 7))

    assert [(asignacion.ruta, asignacion.dia, asignacion.vehiculo) for asignacion in cronograma] == [(2, 1, 1), (3, 2, 1)]


def prueba_cronograma_con_cargas_iguales_conserva_el_orden_de_las_rutas() -> None:
    """Con la misma carga desempata el orden de las rutas: 1 y 2 el día 1, 3 el día 2."""
    cronograma = planificar_cronograma(3, Escenario(vehiculos=2, dias_habiles=2, capacidad_camion=10), (5, 5, 5))

    assert [(asignacion.ruta, asignacion.dia, asignacion.vehiculo) for asignacion in cronograma] == [(1, 1, 1), (2, 1, 2), (3, 2, 1)]


def prueba_cronograma_asigna_hasta_k_rutas_por_dia() -> None:
    """Las rutas se reparten en orden: K por día, una por vehículo."""
    cronograma = planificar_cronograma(4, Escenario(vehiculos=3))

    assert [(asignacion.ruta, asignacion.dia, asignacion.vehiculo) for asignacion in cronograma] == [
        (1, 1, 1),
        (2, 1, 2),
        (3, 1, 3),
        (4, 2, 1),
    ]
