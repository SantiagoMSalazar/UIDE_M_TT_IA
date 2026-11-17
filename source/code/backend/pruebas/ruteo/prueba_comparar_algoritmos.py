"""Pruebas de la comparación de Clarke-Wright contra ACO sobre la misma instancia y del comando que la imprime."""
from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from pruebas.ruteo.prueba_ejecutar_ruteo import DEPOSITO, ESCUELAS, FuenteFija, RepositorioFijo
from ruteo.aplicacion.comparar_algoritmos import CompararAlgoritmos, Comparacion, Resultado
from ruteo.aplicacion.ejecutar_ruteo import SinEscuelasRegistradas
from ruteo.management.commands import comparar_algoritmos


def prueba_corre_clarke_wright_una_vez_y_aco_por_semilla_sobre_la_misma_matriz() -> None:
    """Pide la matriz con el depósito primero y evalúa cada solución con el mismo evaluador."""
    fuente = FuenteFija()

    comparacion = CompararAlgoritmos(RepositorioFijo(ESCUELAS), fuente, DEPOSITO).ejecutar((0, 1))

    assert fuente.puntos == [DEPOSITO, *(escuela.ubicacion for escuela in ESCUELAS)]
    resultados = (comparacion.clarke_wright, *comparacion.aco)
    assert [(r.algoritmo, r.semilla) for r in resultados] == [("Clarke-Wright", None), ("ACO", 0), ("ACO", 1)]
    assert all((r.distancia_m, r.rutas, r.dias, r.factible) == (20000.0, 1, 1, True) for r in resultados)
    assert all(r.duracion_s >= 0 for r in resultados)


def prueba_falla_si_no_hay_escuelas_registradas() -> None:
    """Sin escuelas no hay instancia que comparar."""
    with pytest.raises(SinEscuelasRegistradas):
        CompararAlgoritmos(RepositorioFijo(()), FuenteFija(), DEPOSITO).ejecutar((0,))


def prueba_mejor_media_y_brecha_de_aco_frente_a_clarke_wright() -> None:
    """La brecha es (aco − cw) / cw × 100 para la mejor y la media de ACO."""
    comparacion = Comparacion(
        Resultado("Clarke-Wright", None, 100.0, 1, 1, True, 0.0),
        (Resultado("ACO", 0, 110.0, 1, 1, True, 0.0), Resultado("ACO", 1, 120.0, 1, 1, True, 0.0)),
    )

    assert (comparacion.mejor_aco_m, comparacion.media_aco_m) == (110.0, 115.0)
    assert (comparacion.brecha_pct(110.0), comparacion.brecha_pct(115.0)) == (10.0, 15.0)


def prueba_comando_imprime_la_tabla_y_la_brecha(monkeypatch) -> None:
    """Imprime una fila por algoritmo y semilla, y la mejor y la media de ACO con su brecha."""
    monkeypatch.setattr(
        comparar_algoritmos, "construir_comparar_algoritmos",
        lambda: CompararAlgoritmos(RepositorioFijo(ESCUELAS), FuenteFija(), DEPOSITO),
    )
    salida = StringIO()

    call_command("comparar_algoritmos", "--semillas", "3", "4", stdout=salida)

    lineas = salida.getvalue().splitlines()
    assert lineas[0] == "Algoritmo     Semilla  Distancia (km)  Rutas  Días  Factible  Segundos"
    assert [linea.split()[:6] for linea in lineas[1:4]] == [
        ["Clarke-Wright", "-", "20.000", "1", "1", "sí"],
        ["ACO", "3", "20.000", "1", "1", "sí"],
        ["ACO", "4", "20.000", "1", "1", "sí"],
    ]
    assert lineas[4:] == [
        "ACO mejor: 20.000 km, brecha 0.00 % frente a Clarke-Wright",
        "ACO media: 20.000 km, brecha 0.00 % frente a Clarke-Wright",
    ]


def prueba_comando_falla_sin_escuelas(monkeypatch) -> None:
    """Sin escuelas el comando termina con un error legible."""
    monkeypatch.setattr(
        comparar_algoritmos, "construir_comparar_algoritmos",
        lambda: CompararAlgoritmos(RepositorioFijo(()), FuenteFija(), DEPOSITO),
    )

    with pytest.raises(CommandError, match="no hay escuelas PAE registradas"):
        call_command("comparar_algoritmos", stdout=StringIO())
