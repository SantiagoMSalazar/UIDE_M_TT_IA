"""Pruebas de la capacidad del camión: escuelas divididas en entregas, carga por ruta en cada motor y programación con pendientes."""
from dataclasses import replace

import pytest

from pruebas.ruteo.prueba_aco import crear_instancia
from pruebas.ruteo.prueba_evaluacion import crear_instancia as crear_instancia_fija
from ruteo.dominio.aco import ParametrosAco, resolver_aco
from ruteo.dominio.clarke_wright import resolver_clarke_wright
from ruteo.dominio.entregas import Entrega, Pendiente, Programacion, RutaPlanificada, dividir_entregas, programar
from ruteo.dominio.evaluacion import evaluar
from ruteo.dominio.gwo import ParametrosGwo, resolver_gwo
from ruteo.dominio.modelo import Escenario, Escuela, Instancia, Punto
from ruteo.infraestructura.resolvedor_ortools import ResolvedorOrTools

DEMANDAS = (30, 70, 250, 10, 100, 101, 45, 5, 0, 60, 99, 20)
MOTORES = {
    "ACO": lambda instancia: resolver_aco(instancia, ParametrosAco(hormigas=10, iteraciones=30, semilla=3)),
    "GWO": lambda instancia: resolver_gwo(instancia, ParametrosGwo(lobos=10, iteraciones=30, semilla=3)),
    "Clarke-Wright": resolver_clarke_wright,
    "OR-Tools": ResolvedorOrTools(limite_segundos=1).resolver,
}


def instancia_de_dos_escuelas(demanda_a: int, capacidad: int = 15000) -> Instancia:
    """Escuela A con la demanda dada y B con 4000 kits; matriz de distancias a mano y tiempos de 1 s por cada 10 m."""
    escuelas = (Escuela("10HA", "Escuela A", Punto(0.3, -78.1), demanda_a), Escuela("10HB", "Escuela B", Punto(0.4, -78.1), 4000))
    distancias = ((0.0, 1.0, 2.0), (1.0, 0.0, 3.0), (2.0, 3.0, 0.0))
    tiempos = tuple(tuple(valor / 10 for valor in fila) for fila in distancias)
    return Instancia(Punto(0.35, -78.12), escuelas, distancias, tiempos, Escenario(capacidad_camion=capacidad))


def prueba_divide_la_escuela_que_supera_la_capacidad_en_entregas_que_comparten_su_fila() -> None:
    """35000 kits con camión de 15000 son 3 entregas (15000, 15000 y 5000) de la misma escuela; B cabe y no se divide."""
    original = instancia_de_dos_escuelas(35000)
    a, b = original.escuelas

    instancia = dividir_entregas(original)

    assert instancia.escuelas == (a, a, a, b)
    assert instancia.kits == (15000, 15000, 5000, 4000)
    assert instancia.distancias_m == (
        (0.0, 1.0, 1.0, 1.0, 2.0),
        (1.0, 0.0, 0.0, 0.0, 3.0),
        (1.0, 0.0, 0.0, 0.0, 3.0),
        (1.0, 0.0, 0.0, 0.0, 3.0),
        (2.0, 3.0, 3.0, 3.0, 0.0),
    )
    assert instancia.tiempos_s[4] == (0.2, 0.3, 0.3, 0.3, 0.0)
    assert (instancia.deposito, instancia.escenario) == (original.deposito, original.escenario)


@pytest.mark.parametrize(("demanda", "kits"), [(15000, (15000, 4000)), (15001, (15000, 1, 4000)), (0, (0, 4000))])
def prueba_la_division_empieza_un_kit_despues_de_la_capacidad(demanda: int, kits: tuple[int, ...]) -> None:
    """Una demanda igual a la capacidad va en una sola entrega; un kit más ya pide dos; cero kits sigue siendo una parada."""
    assert dividir_entregas(instancia_de_dos_escuelas(demanda)).kits == kits


def prueba_dividir_dos_veces_da_lo_mismo() -> None:
    """Las entregas ya divididas caben en el camión y no se vuelven a dividir."""
    una_vez = dividir_entregas(instancia_de_dos_escuelas(35000))

    assert dividir_entregas(una_vez) == una_vez


@pytest.mark.parametrize("motor", MOTORES)
def prueba_cada_motor_respeta_la_capacidad_y_reparte_la_escuela_dividida_en_rutas_distintas(motor: str) -> None:
    """Cada ruta lleva a lo sumo 100 kits; cada escuela recibe exactamente su demanda y sus entregas van en camiones distintos."""
    base = crear_instancia(len(DEMANDAS), Escenario(capacidad_camion=100))
    escuelas = tuple(replace(escuela, demanda=demanda) for escuela, demanda in zip(base.escuelas, DEMANDAS))
    instancia = dividir_entregas(replace(base, escuelas=escuelas, kits=()))

    rutas = MOTORES[motor](instancia)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert max(sum(instancia.kits[nodo - 1] for nodo in ruta) for ruta in rutas) <= 100
    entregas: dict[str, list[tuple[int, int]]] = {}
    for numero, ruta in enumerate(rutas):
        for nodo in ruta:
            entregas.setdefault(instancia.escuelas[nodo - 1].amie, []).append((numero, instancia.kits[nodo - 1]))
    assert {amie: sum(kits for _, kits in lista) for amie, lista in entregas.items()} == {e.amie: e.demanda for e in escuelas}
    assert sorted(kits for _, kits in entregas["10H00003"]) == [50, 100, 100]
    assert len({numero for numero, _ in entregas["10H00003"]}) == 3
    assert len({numero for numero, _ in entregas["10H00006"]}) == 2


def prueba_programa_una_ruta_por_vehiculo_y_dia_y_deja_pendiente_lo_que_no_cabe() -> None:
    """Con un vehículo y dos días se programan dos rutas; la segunda entrega de la escuela dividida queda pendiente."""
    original = crear_instancia_fija(Escenario(vehiculos=1, dias_habiles=2, capacidad_camion=12), (20, 2, 7))
    a, b, c = original.escuelas
    instancia = dividir_entregas(original)

    programacion = programar(instancia, ((1,), (3, 4), (2,)))

    assert programacion == Programacion(
        (
            RutaPlanificada(1, 1, 1, 10000.0, 12, (Entrega(a, 12, 28200.0),), 26400.0),
            RutaPlanificada(2, 2, 1, 15000.0, 9, (Entrega(b, 2, 28200.0), Entrega(c, 7, 30000.0)), 26400.0),
        ),
        (Pendiente(a, 8),),
    )


def prueba_suma_los_pendientes_por_escuela_ordenados_por_amie_y_queda_vacio_si_todo_cabe() -> None:
    """Las entregas pendientes de una misma escuela se suman; si todas las rutas caben no hay pendientes."""
    original = crear_instancia_fija(Escenario(vehiculos=1, dias_habiles=1, capacidad_camion=12), (24, 2, 12))
    a, b, c = original.escuelas
    instancia = dividir_entregas(original)

    escasa = programar(instancia, ((4,), (3,), (1,), (2,)))
    holgada = programar(replace(instancia, escenario=Escenario(vehiculos=2, dias_habiles=2, capacidad_camion=12)), ((4,), (3,), (1,), (2,)))

    assert [ruta.entregas for ruta in escasa.rutas] == [(Entrega(c, 12, 28200.0),)]
    assert escasa.pendientes == (Pendiente(a, 24), Pendiente(b, 2))
    assert [(ruta.numero, ruta.dia, ruta.vehiculo) for ruta in holgada.rutas] == [(1, 1, 1), (2, 1, 2), (3, 2, 1), (4, 2, 2)]
    assert holgada.pendientes == ()


def prueba_una_escuela_sin_kits_en_una_ruta_que_no_cabe_no_queda_pendiente() -> None:
    """Una escuela con demanda 0 en una ruta fuera del horizonte no se anota como pendiente de 0 kits."""
    original = crear_instancia_fija(Escenario(vehiculos=1, dias_habiles=1, capacidad_camion=12), (0, 2, 7))
    a, b, c = original.escuelas

    programacion = programar(dividir_entregas(original), ((3,), (1, 2)))

    assert [ruta.entregas for ruta in programacion.rutas] == [(Entrega(c, 7, 28200.0),)]
    assert programacion.pendientes == (Pendiente(b, 2),)
