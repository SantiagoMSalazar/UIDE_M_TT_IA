"""Pruebas de la flota mixta: capacidad por vehículo en el escenario, la división, el cronograma, `evaluar`, `programar` y cada motor."""
from collections import Counter
from dataclasses import replace

import numpy as np
import pytest

from pruebas.ruteo.prueba_aco import crear_instancia
from pruebas.ruteo.prueba_capacidad import MOTORES, instancia_de_dos_escuelas
from pruebas.ruteo.prueba_evaluacion import crear_instancia as crear_instancia_fija
from ruteo.aplicacion.puertos import ErrorResolvedorReferencia
from ruteo.dominio.busqueda_local import mejorar_con_capacidades
from ruteo.dominio.entregas import Pendiente, dividir_entregas, programar
from ruteo.dominio.evaluacion import evaluar, planificar_cronograma
from ruteo.dominio.modelo import Escenario
from ruteo.dominio.split import dividir_por_turnos

FLOTA = (15000, 9000, 6500)


def prueba_sin_capacidades_la_flota_es_homogenea_con_la_capacidad_del_camion() -> None:
    """Sin capacidades, cada uno de los K vehículos lleva `capacidad_camion` kits, como hasta ahora."""
    assert Escenario().capacidades == (15000, 15000, 15000)
    assert Escenario(vehiculos=2, capacidad_camion=40).capacidades == (40, 40)


def prueba_con_capacidades_la_capacidad_del_camion_es_la_mayor_de_la_flota() -> None:
    """Con flota mixta, `capacidad_camion` pasa a ser la mayor; una flota de iguales es el mismo escenario de siempre."""
    escenario = Escenario(vehiculos=3, capacidades=[9000, 15000, 6500])

    assert (escenario.capacidades, escenario.capacidad_camion) == ((9000, 15000, 6500), 15000)
    assert Escenario(vehiculos=3, capacidades=(5, 5, 5)) == Escenario(capacidad_camion=5)
    assert [escenario.capacidad_turno(turno) for turno in range(7)] == [9000, 15000, 6500, 9000, 15000, 6500, 9000]


@pytest.mark.parametrize(
    ("vehiculos", "capacidades", "mensaje"),
    [
        (3, (), "capacidades debe tener al menos un vehículo"),
        (2, (10, 0), "cada capacidad debe ser al menos 1"),
        (1, (-5,), "cada capacidad debe ser al menos 1"),
        (3, (10, 20), "vehiculos debe ser 2, uno por capacidad"),
    ],
)
def prueba_valida_las_capacidades(vehiculos: int, capacidades: tuple[int, ...], mensaje: str) -> None:
    """Las capacidades no pueden faltar ni ser menores a 1, y debe haber una por vehículo."""
    with pytest.raises(ValueError, match=f"^{mensaje}$"):
        Escenario(vehiculos=vehiculos, capacidades=capacidades)
    assert Escenario(vehiculos=1, capacidades=(1,)).capacidades == (1,)


def prueba_la_division_usa_la_capacidad_mayor_de_la_flota() -> None:
    """35000 kits con flota de 15000, 9000 y 6500 se parten en camiones de 15000: 15000, 15000 y 5000."""
    original = instancia_de_dos_escuelas(35000)
    instancia = dividir_entregas(replace(original, escenario=Escenario(vehiculos=3, capacidades=FLOTA)))

    assert instancia.kits == (15000, 15000, 5000, 4000)


def prueba_cada_ruta_va_en_el_vehiculo_libre_mas_chico_que_la_lleva() -> None:
    """En un día, 5000 va al de 6500, 14000 al de 15000 y 8000 al de 9000; el cronograma sale por día y vehículo."""
    cronograma = planificar_cronograma(3, Escenario(vehiculos=3, dias_habiles=1, capacidades=FLOTA), (5000, 14000, 8000))

    assert [(a.ruta, a.dia, a.vehiculo) for a in cronograma] == [(2, 1, 1), (3, 1, 2), (1, 1, 3)]


def prueba_una_ruta_que_necesita_el_camion_grande_nunca_va_en_uno_chico() -> None:
    """Tres rutas de 14000 en dos días: una por día en el de 15000 y la tercera no se programa."""
    cronograma = planificar_cronograma(3, Escenario(vehiculos=3, dias_habiles=2, capacidades=FLOTA), (14000, 14000, 14000))

    assert [(a.ruta, a.dia, a.vehiculo) for a in cronograma] == [(1, 1, 1), (2, 2, 1)]


def prueba_la_ruta_chica_deja_libre_el_camion_grande_para_la_que_lo_necesita() -> None:
    """Dos rutas chicas y dos grandes con flota de 10 y 5 en dos días: las cuatro entran, aunque las chicas lleguen primero."""
    cronograma = planificar_cronograma(4, Escenario(vehiculos=2, dias_habiles=2, capacidades=(10, 5)), (5, 5, 10, 10))

    assert sorted((a.dia, a.vehiculo) for a in cronograma) == [(1, 1), (1, 2), (2, 1), (2, 2)]
    assert {a.ruta: a.vehiculo for a in cronograma} == {1: 2, 2: 2, 3: 1, 4: 1}


def prueba_las_rutas_llenan_el_primer_dia_antes_de_pasar_al_siguiente() -> None:
    """Tres rutas de 5000 en tres días van todas el día 1, del vehículo más chico al más grande."""
    cronograma = planificar_cronograma(3, Escenario(vehiculos=3, dias_habiles=3, capacidades=FLOTA), (5000, 5000, 5000))

    assert [(a.ruta, a.dia, a.vehiculo) for a in cronograma] == [(3, 1, 1), (2, 1, 2), (1, 1, 3)]


def prueba_si_faltan_turnos_se_quedan_las_rutas_de_mayor_carga_que_entran() -> None:
    """Flota de 10 y 5 en un día con rutas de 5, 10 y 5: entran la de 10 y, por orden, la primera de 5; la tercera no tiene turno."""
    cronograma = planificar_cronograma(3, Escenario(vehiculos=2, dias_habiles=1, capacidades=(10, 5)), (5, 10, 5))

    assert [(a.ruta, a.dia, a.vehiculo) for a in cronograma] == [(2, 1, 1), (1, 1, 2)]


def prueba_programar_respeta_la_capacidad_de_cada_vehiculo_y_deja_pendiente_lo_que_no_entra() -> None:
    """Con 12 y 5 kits en un día, la ruta de 12 va en el vehículo 1, la de 2 en el 2 y la de 7, sin vehículo libre que la lleve, queda pendiente."""
    original = crear_instancia_fija(Escenario(vehiculos=2, dias_habiles=1, capacidades=(12, 5)), (12, 2, 7))
    a, b, c = original.escuelas
    instancia = dividir_entregas(original)

    programacion = programar(instancia, ((2,), (3,), (1,)))

    assert [(r.numero, r.dia, r.vehiculo, r.carga) for r in programacion.rutas] == [(1, 1, 1, 12), (2, 1, 2, 2)]
    assert [r.entregas[0].escuela for r in programacion.rutas] == [a, b]
    assert programacion.pendientes == (Pendiente(c, 7),)


def prueba_evaluar_reporta_la_ruta_que_no_cabe_en_ningun_vehiculo() -> None:
    """Con flota de 6 y 3, una ruta de 6 kits es factible y una de 7 supera la capacidad del vehículo más grande."""
    escenario = Escenario(vehiculos=2, capacidades=(3, 6))

    assert evaluar(crear_instancia_fija(escenario, (3, 3, 1)), ((1, 2), (3,))).factible is True
    assert evaluar(crear_instancia_fija(escenario, (3, 4, 1)), ((1, 2), (3,))).incumplimientos == (
        "la ruta 1 lleva 7 kits y la capacidad es 6",
    )


def prueba_la_busqueda_local_respeta_la_capacidad_de_cada_ruta() -> None:
    """La escuela 2 cabe en la ruta de capacidad 2 y la 1 no cabe en la de capacidad 1: se une todo en la primera; volver hacia atrás cuesta 1 m."""
    puntos = [0.0, 10.0, 20.0]
    distancias = np.array([[1000 * abs(a - b) + (i > j > 0) for j, b in enumerate(puntos)] for i, a in enumerate(puntos)], dtype=float)
    cargas = np.array([0, 1, 1])

    assert mejorar_con_capacidades(distancias, distancias / 10, cargas, Escenario(), ((1,), (2,)), (2, 1)) == (((1, 2),), (2,))
    assert mejorar_con_capacidades(distancias, distancias / 10, cargas, Escenario(), ((1,), (2,)), (1, 1)) == (((1,), (2,)), (1, 1))


def prueba_el_split_sigue_las_capacidades_de_los_turnos_y_salta_un_turno_solo_si_hace_falta() -> None:
    """Turnos de 1 y 2 kits: (1)(2 3) por 80 km; de 2 y 1: (1 2)(3) por 100 km sin saltar; si la escuela 1 lleva 2 kits salta el de 1."""
    puntos = [0.0, 10.0, 20.0, 30.0]
    distancias = np.array([[1000 * abs(a - b) for b in puntos] for a in puntos])

    def partir(capacidades: tuple[int, ...], cargas=(0, 1, 1, 1)):
        """Parte la permutación 1, 2, 3 con los turnos de la flota dada."""
        escenario = Escenario(vehiculos=len(capacidades), capacidades=capacidades)
        return dividir_por_turnos(np.array([[1, 2, 3]]), distancias, distancias / 10, np.array(cargas), escenario)[0]

    assert partir((1, 2)) == (((1,), (2, 3)), (1, 2), 80000.0)
    assert partir((2, 1)) == (((1, 2), (3,)), (2, 1), 100000.0)
    assert partir((1, 3), (0, 2, 1, 1)) == (((1, 2), (3,)), (3, 1), 100000.0)


@pytest.mark.parametrize("motor", MOTORES)
def prueba_cada_motor_arma_las_rutas_para_la_flota_mixta_sin_pendientes_cuando_alcanza(motor: str) -> None:
    """28 escuelas de 10 kits con flota de 100, 30 y 30 en dos días: entra todo, aunque con camiones de 100 sobraría una ruta grande."""
    escenario = Escenario(vehiculos=3, dias_habiles=2, capacidades=(100, 30, 30))
    instancia = dividir_entregas(crear_instancia(28, escenario, demanda=10))

    rutas = MOTORES[motor](instancia)
    programacion = programar(instancia, rutas)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert programacion.pendientes == ()
    assert all(ruta.carga <= escenario.capacidades[ruta.vehiculo - 1] for ruta in programacion.rutas)
    assert max(Counter((ruta.dia, ruta.vehiculo) for ruta in programacion.rutas).values()) == 1


@pytest.mark.parametrize("motor", MOTORES)
@pytest.mark.parametrize(("dias", "flota"), [(1, (60, 25, 10)), (2, (60, 25, 10)), (3, (80, 80, 80))])
def prueba_invariantes_de_la_programacion_con_flota_mixta_u_homogenea(motor: str, dias: int, flota: tuple[int, ...]) -> None:
    """Cada ruta cabe en su vehículo, uno por día, días 1..D, números 1..n; entregado más pendiente es la demanda, sin pendientes en 0."""
    demandas = (30, 70, 25, 10, 100, 41, 45, 5, 0, 60, 39, 20)
    base = crear_instancia(len(demandas), Escenario(vehiculos=3, dias_habiles=dias, capacidades=flota))
    escuelas = tuple(replace(escuela, demanda=demanda) for escuela, demanda in zip(base.escuelas, demandas))
    instancia = dividir_entregas(replace(base, escuelas=escuelas, kits=()))

    if motor == "OR-Tools" and dias < 3:
        with pytest.raises(ErrorResolvedorReferencia):
            MOTORES[motor](instancia)
        return
    programacion = programar(instancia, MOTORES[motor](instancia))

    rutas = programacion.rutas
    assert [ruta.numero for ruta in rutas] == list(range(1, len(rutas) + 1))
    assert all(1 <= ruta.dia <= dias and ruta.carga <= flota[ruta.vehiculo - 1] for ruta in rutas)
    assert all(ruta.carga == sum(e.kits for e in ruta.entregas) for ruta in rutas)
    assert len({(ruta.dia, ruta.vehiculo) for ruta in rutas}) == len(rutas)
    assert [(ruta.dia, ruta.vehiculo) for ruta in rutas] == sorted((ruta.dia, ruta.vehiculo) for ruta in rutas)
    entregado = Counter()
    for ruta in rutas:
        for entrega in ruta.entregas:
            entregado[entrega.escuela.amie] += entrega.kits
    pendiente = {p.escuela.amie: p.kits_pendientes for p in programacion.pendientes}
    assert all(kits > 0 for kits in pendiente.values()) and list(pendiente) == sorted(pendiente)
    assert all(entregado[e.amie] + pendiente.get(e.amie, 0) == e.demanda for e in escuelas)


def prueba_una_flota_de_iguales_da_el_mismo_resultado_que_vehiculos_y_capacidad() -> None:
    """Tres vehículos de 100 kits programan igual que `vehiculos=3` y `capacidad_camion=100` con cada motor."""
    homogenea = crear_instancia(15, Escenario(capacidad_camion=100), demanda=40)
    flota = replace(homogenea, escenario=Escenario(vehiculos=3, capacidades=(100, 100, 100)))

    for motor in ("ACO", "GWO", "Clarke-Wright"):
        assert programar(flota, MOTORES[motor](flota)) == programar(homogenea, MOTORES[motor](homogenea))
