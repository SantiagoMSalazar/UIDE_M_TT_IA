"""Pruebas del horario de visita a las escuelas: la ruta sale más tarde de la bodega para no llegar antes del inicio y termina antes del fin."""
from dataclasses import replace

import pytest

from pruebas.ruteo.prueba_aco import crear_instancia as crear_instancia_aleatoria
from pruebas.ruteo.prueba_busqueda_local import mejorar_en_linea
from pruebas.ruteo.prueba_evaluacion import crear_instancia
from pruebas.ruteo.prueba_split import dividir_en_linea
from ruteo.aplicacion.ejecutar_ruteo import escenario_de_flota
from ruteo.aplicacion.puertos import VehiculoEjecucion
from ruteo.dominio.aco import ParametrosAco, resolver_aco
from ruteo.dominio.clarke_wright import resolver_clarke_wright
from ruteo.dominio.entregas import programar
from ruteo.dominio.evaluacion import evaluar, fines_de_servicio_s, salida_ruta_s
from ruteo.dominio.gwo import ParametrosGwo, resolver_gwo
from ruteo.dominio.modelo import Escenario
from ruteo.infraestructura.resolvedor_ortools import ResolvedorOrTools

SALIDA = 7 * 3600
RESOLVEDORES = {
    "aco": lambda instancia: resolver_aco(instancia, ParametrosAco(hormigas=10, iteraciones=40, semilla=7)),
    "clarke_wright": resolver_clarke_wright,
    "gwo": lambda instancia: resolver_gwo(instancia, ParametrosGwo(lobos=10, iteraciones=40, semilla=7)),
    "gwo_sin_busqueda_local": lambda instancia: resolver_gwo(instancia, ParametrosGwo(lobos=5, iteraciones=5, busqueda_local=False)),
    "ortools": ResolvedorOrTools(limite_segundos=1).resolver,
}

MADRUGADA = 4 * 3600


def prueba_el_horario_de_visita_por_defecto_va_de_las_07_30_a_las_16_00() -> None:
    """El escenario por defecto empieza las visitas a las 07:30 y las termina a las 16:00."""
    escenario = Escenario()

    assert (escenario.hora_inicio_visita_s, escenario.hora_limite_servicio_s) == (7 * 3600 + 30 * 60, 16 * 3600)


def prueba_la_ruta_sale_mas_tarde_para_llegar_a_la_primera_escuela_al_inicio_y_acumula_sin_esperas() -> None:
    """Con la bodega abierta a las 04:00 y 10 minutos hasta la primera escuela, sale a las 07:20, sirve de 07:30 a 07:50 y la siguiente termina a las 08:20."""
    instancia = crear_instancia(Escenario(hora_salida_s=MADRUGADA))

    assert salida_ruta_s(instancia, (1, 2)) == 7 * 3600 + 20 * 60
    assert fines_de_servicio_s(instancia, (1, 2)) == [7 * 3600 + 50 * 60, 8 * 3600 + 20 * 60]


def prueba_si_la_bodega_abre_tarde_sale_a_su_hora_y_llega_despues_del_inicio() -> None:
    """Con la bodega abierta a las 08:00 la ruta sale a las 08:00: el inicio es solo un mínimo."""
    instancia = crear_instancia(Escenario(hora_salida_s=8 * 3600))

    assert salida_ruta_s(instancia, (1, 2)) == 8 * 3600
    assert fines_de_servicio_s(instancia, (1, 2)) == [8 * 3600 + 30 * 60, 9 * 3600]


def prueba_con_el_inicio_antes_de_la_llegada_los_horarios_no_cambian() -> None:
    """Con inicio 0 o igual a la salida más el viaje, la ruta sale a la hora de la bodega y los fines son los de siempre."""
    for inicio in (0, 7 * 3600 + 10 * 60):
        instancia = crear_instancia(Escenario(hora_salida_s=7 * 3600, hora_inicio_visita_s=inicio))

        assert salida_ruta_s(instancia, (1, 2)) == 7 * 3600
        assert fines_de_servicio_s(instancia, (1, 2)) == [7 * 3600 + 30 * 60, 8 * 3600]


def prueba_evaluar_reporta_el_fin_tardio_por_la_salida_retrasada() -> None:
    """Aunque la bodega abra a las 04:00, la ruta (1 2) empieza a las 07:30 y termina a las 08:20, después de las 08:00."""
    instancia = crear_instancia(Escenario(hora_salida_s=MADRUGADA, hora_limite_servicio_s=8 * 3600))

    assert evaluar(instancia, ((1, 2), (3,))).incumplimientos == (
        "la ruta 1 termina el servicio en la escuela 10H00002 a las 08:20, después de las 08:00",
    )
    assert evaluar(instancia, ((1,), (2,), (3,))).incumplimientos == ()


def prueba_programar_informa_la_salida_de_cada_ruta() -> None:
    """Cada ruta programada guarda su hora de salida de la bodega: 07:20 si abre a las 04:00, 08:00 si abre a las 08:00."""
    temprano = programar(crear_instancia(Escenario(hora_salida_s=MADRUGADA)), ((1, 2), (3,)))
    tarde = programar(crear_instancia(Escenario(hora_salida_s=8 * 3600)), ((1, 2), (3,)))

    assert [ruta.salida_s for ruta in temprano.rutas] == [7 * 3600 + 20 * 60] * 2
    assert [entrega.fin_servicio_s for entrega in temprano.rutas[0].entregas] == [7 * 3600 + 50 * 60, 8 * 3600 + 20 * 60]
    assert [ruta.salida_s for ruta in tarde.rutas] == [8 * 3600] * 2


def prueba_el_escenario_de_la_flota_conserva_el_horario_de_visita() -> None:
    """Con flota, el escenario cambia los vehículos y sus capacidades, pero conserva la salida y el horario de visita."""
    escenario = Escenario(hora_salida_s=5 * 3600, hora_inicio_visita_s=8 * 3600, hora_limite_servicio_s=15 * 3600)

    resultado = escenario_de_flota(escenario, (VehiculoEjecucion(1, "Grande", "Camión", "IBA-1234", "Juan", 9000),))

    assert resultado == Escenario(1, hora_salida_s=5 * 3600, hora_inicio_visita_s=8 * 3600, hora_limite_servicio_s=15 * 3600, capacidades=(9000,))


@pytest.mark.parametrize("nombre", RESOLVEDORES)
def prueba_cada_motor_respeta_el_horario_con_la_salida_retrasada(nombre: str) -> None:
    """Con la bodega abierta a las 05:00 y visitas de 07:30 a 09:00, cada motor da rutas factibles que cubren cada escuela una vez."""
    instancia = crear_instancia_aleatoria(25, Escenario(capacidad_camion=4, hora_salida_s=5 * 3600, hora_limite_servicio_s=9 * 3600))

    rutas = RESOLVEDORES[nombre](instancia)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 26))


@pytest.mark.parametrize("nombre", [nombre for nombre in RESOLVEDORES if nombre != "ortools"])
def prueba_con_el_inicio_antes_de_cada_llegada_cada_motor_da_las_mismas_rutas(nombre: str) -> None:
    """Sin inicio o con el inicio en la llegada a la escuela más cercana, ningún motor cambia sus rutas."""
    base = crear_instancia_aleatoria(25, Escenario(capacidad_camion=4, hora_inicio_visita_s=0, hora_limite_servicio_s=9 * 3600))
    cercana = SALIDA + min(base.tiempos_s[0][1:])

    con_inicio = replace(base, escenario=replace(base.escenario, hora_inicio_visita_s=cercana))

    assert RESOLVEDORES[nombre](con_inicio) == RESOLVEDORES[nombre](base)


def prueba_la_busqueda_local_cuenta_la_salida_retrasada_al_cambiar_la_primera_escuela() -> None:
    """Con inicio a salida + 2000 s, unir 1 y 2 termina a salida + 5400 s: se acepta en ese límite y se rechaza un segundo antes."""
    en_limite = Escenario(hora_salida_s=SALIDA, hora_inicio_visita_s=SALIDA + 2000, hora_limite_servicio_s=SALIDA + 5400)
    antes = replace(en_limite, hora_limite_servicio_s=SALIDA + 5399)

    assert mejorar_en_linea([10, 20], ((1,), (2,)), en_limite) == ((1, 2),)
    assert mejorar_en_linea([10, 20], ((1,), (2,)), antes) == ((1,), (2,))


def prueba_split_cuenta_la_salida_retrasada_de_cada_tramo() -> None:
    """Con inicio a salida + 2500 s, (2 3) termina a salida + 5900 s: cabe en ese límite y un segundo antes cada escuela va sola."""
    en_limite = Escenario(
        capacidad_camion=2, hora_salida_s=SALIDA, hora_inicio_visita_s=SALIDA + 2500, hora_limite_servicio_s=SALIDA + 5900
    )
    antes = replace(en_limite, hora_limite_servicio_s=SALIDA + 5899)

    assert dividir_en_linea(en_limite) == (((1,), (2, 3)), 80000.0)
    assert dividir_en_linea(antes) == (((1,), (2,), (3,)), 120000.0)
