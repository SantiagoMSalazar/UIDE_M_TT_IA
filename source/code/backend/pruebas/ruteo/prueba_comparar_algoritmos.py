"""Pruebas de la comparación de Clarke-Wright contra ACO sobre la misma instancia y del comando que la imprime."""
from collections.abc import Sequence
from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from pruebas.ruteo.prueba_ejecutar_ruteo import DEPOSITO, ESCUELAS, FuenteFija, RepositorioFijo
from ruteo.aplicacion.comparar_algoritmos import CompararAlgoritmos, Comparacion, Resultado, resumir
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


def _comparacion(clarke_wright_m: float, distancias_m: Sequence[float]) -> Comparacion:
    """Arma una comparación con Clarke-Wright fijo y una corrida de ACO por distancia, de 1 s, 2 s, 3 s…"""
    return Comparacion(
        Resultado("Clarke-Wright", None, clarke_wright_m, 2, 1, True, 0.5),
        tuple(Resultado("ACO", i, d, 3, 2, True, i + 1.0) for i, d in enumerate(distancias_m)),
    )


def prueba_resume_aco_con_mejor_media_mediana_desviacion_iqr_peor_tiempo_y_brechas() -> None:
    """Desviación muestral, IQR con cuartiles inclusivos y brecha (aco − cw) / cw × 100."""
    estadisticas = resumir(_comparacion(100.0, (100.0, 80.0, 90.0, 100.0, 80.0)))

    assert (estadisticas.mejor_m, estadisticas.media_m, estadisticas.mediana_m, estadisticas.peor_m) == (80.0, 90.0, 90.0, 100.0)
    assert (estadisticas.desviacion_m, estadisticas.iqr_m, estadisticas.media_s) == (10.0, 20.0, 3.0)
    assert (estadisticas.brecha_mejor_pct, estadisticas.brecha_media_pct, estadisticas.brecha_mediana_pct) == (-20.0, -10.0, -10.0)


def prueba_wilcoxon_concluye_que_aco_es_menor_cuando_siempre_mejora() -> None:
    """Cinco corridas por debajo de Clarke-Wright dan p = 1/32 < 0,05."""
    wilcoxon = resumir(_comparacion(100.0, (99.0, 98.0, 97.0, 96.0, 95.0))).wilcoxon

    assert (wilcoxon.estadistico, wilcoxon.p, wilcoxon.significativa) == (0.0, 0.03125, True)


def prueba_wilcoxon_no_encuentra_diferencia_cuando_aco_es_peor() -> None:
    """Cinco corridas por encima de Clarke-Wright dan p = 1 y no hay diferencia significativa."""
    wilcoxon = resumir(_comparacion(100.0, (101.0, 102.0, 103.0, 104.0, 105.0))).wilcoxon

    assert (wilcoxon.estadistico, wilcoxon.p, wilcoxon.significativa) == (15.0, 1.0, False)


def prueba_wilcoxon_no_aplica_si_todas_las_corridas_igualan_a_clarke_wright() -> None:
    """Sin diferencias distintas de cero no hay prueba y una sola corrida tampoco rompe el resumen."""
    assert resumir(_comparacion(100.0, (100.0, 100.0))).wilcoxon is None
    assert resumir(_comparacion(100.0, (100.0,))).desviacion_m == 0.0


def prueba_comando_imprime_la_tabla_y_la_brecha(monkeypatch) -> None:
    """Imprime una fila por algoritmo y semilla, y el resumen de ACO con su brecha."""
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
    assert lineas[4:10] == [
        "ACO mejor: 20.000 km, brecha 0.00 % frente a Clarke-Wright",
        "ACO media: 20.000 km, brecha 0.00 % frente a Clarke-Wright",
        "ACO mediana: 20.000 km, brecha 0.00 % frente a Clarke-Wright",
        "ACO peor: 20.000 km",
        "ACO desviación estándar: 0.000 km",
        "ACO IQR (Q3 − Q1): 0.000 km",
    ]
    assert lineas[10].startswith("ACO tiempo medio: ")


def prueba_comando_falla_sin_escuelas(monkeypatch) -> None:
    """Sin escuelas el comando termina con un error legible."""
    monkeypatch.setattr(
        comparar_algoritmos, "construir_comparar_algoritmos",
        lambda: CompararAlgoritmos(RepositorioFijo(()), FuenteFija(), DEPOSITO),
    )

    with pytest.raises(CommandError, match="no hay escuelas PAE registradas"):
        call_command("comparar_algoritmos", stdout=StringIO())


class CasoFijo:
    def __init__(self, comparacion: Comparacion) -> None:
        """Guarda la comparación que devolverá y registra las semillas pedidas."""
        self._comparacion = comparacion
        self.semillas: list[int] = []

    def ejecutar(self, semillas: Sequence[int]) -> Comparacion:
        """Registra las semillas y devuelve la comparación fija."""
        self.semillas = list(semillas)
        return self._comparacion


def _llamar(monkeypatch, comparacion: Comparacion, *argumentos: str) -> tuple[CasoFijo, list[str]]:
    """Corre el comando con una comparación fija y devuelve el doble y las líneas impresas."""
    caso = CasoFijo(comparacion)
    monkeypatch.setattr(comparar_algoritmos, "construir_comparar_algoritmos", lambda: caso)
    salida = StringIO()
    call_command("comparar_algoritmos", *argumentos, stdout=salida)
    return caso, salida.getvalue().splitlines()


def prueba_comando_sin_opciones_usa_semillas_0_a_4(monkeypatch) -> None:
    """Sin --corridas ni --semillas corre las cinco semillas de siempre."""
    caso, _ = _llamar(monkeypatch, _comparacion(100.0, (100.0,)))

    assert caso.semillas == [0, 1, 2, 3, 4]


def prueba_comando_corridas_usa_semillas_0_a_n_e_imprime_estadisticas_y_wilcoxon(monkeypatch) -> None:
    """--corridas 6 corre las semillas 0 a 5 e imprime el resumen y la conclusión de Wilcoxon."""
    caso, lineas = _llamar(
        monkeypatch, _comparacion(100000.0, (99000.0, 98000.0, 97000.0, 96000.0, 95000.0)), "--corridas", "6"
    )

    assert caso.semillas == [0, 1, 2, 3, 4, 5]
    assert lineas[7:] == [
        "ACO mejor: 95.000 km, brecha -5.00 % frente a Clarke-Wright",
        "ACO media: 97.000 km, brecha -3.00 % frente a Clarke-Wright",
        "ACO mediana: 97.000 km, brecha -3.00 % frente a Clarke-Wright",
        "ACO peor: 99.000 km",
        "ACO desviación estándar: 1.581 km",
        "ACO IQR (Q3 − Q1): 2.000 km",
        "ACO tiempo medio: 3.00 s",
        "Wilcoxon de una muestra (ACO < Clarke-Wright, α = 0,05): estadístico = 0.0, p = 0.03125",
        "ACO es significativamente menor que Clarke-Wright (p = 0.03125)",
    ]


def prueba_comando_imprime_sin_diferencia_y_no_aplica(monkeypatch) -> None:
    """Sin mejora no hay diferencia significativa; sin diferencias la prueba no aplica."""
    _, peor = _llamar(monkeypatch, _comparacion(100000.0, (101000.0, 102000.0, 103000.0, 104000.0, 105000.0)))
    _, igual = _llamar(monkeypatch, _comparacion(100000.0, (100000.0, 100000.0)))

    assert peor[-1] == "no hay diferencia significativa (p = 1)"
    assert igual[-1] == "Wilcoxon: no aplica, todas las corridas de ACO igualan a Clarke-Wright"


def prueba_comando_falla_con_corridas_y_semillas_o_corridas_no_positivas(monkeypatch) -> None:
    """--corridas y --semillas se excluyen, --corridas pide al menos 1 y la comparación no se ejecuta."""
    caso = CasoFijo(_comparacion(100.0, (100.0,)))
    monkeypatch.setattr(comparar_algoritmos, "construir_comparar_algoritmos", lambda: caso)

    with pytest.raises(CommandError, match="^usa --corridas o --semillas, no ambas$"):
        call_command("comparar_algoritmos", "--corridas", "3", "--semillas", "1", stdout=StringIO())
    with pytest.raises(CommandError, match="^--corridas debe ser al menos 1$"):
        call_command("comparar_algoritmos", "--corridas", "0", stdout=StringIO())
    assert caso.semillas == []


def prueba_comando_escribe_csv_con_una_fila_por_corrida(monkeypatch, tmp_path) -> None:
    """--csv escribe en UTF-8 Clarke-Wright y cada corrida de ACO, creando la carpeta si falta."""
    ruta = tmp_path / "resultados" / "comparacion.csv"

    _llamar(monkeypatch, _comparacion(100000.0, (99000.0, 101234.6)), "--semillas", "0", "1", "--csv", str(ruta))

    assert ruta.read_text(encoding="utf-8").splitlines() == [
        "algoritmo,semilla,distancia_km,rutas,dias,factible,segundos",
        "Clarke-Wright,,100.000,2,1,sí,0.50",
        "ACO,0,99.000,3,2,sí,1.00",
        "ACO,1,101.235,3,2,sí,2.00",
    ]


def prueba_comando_sin_csv_no_escribe_archivos(monkeypatch, tmp_path) -> None:
    """Sin --csv el comando solo imprime."""
    monkeypatch.chdir(tmp_path)

    _llamar(monkeypatch, _comparacion(100.0, (100.0,)))

    assert list(tmp_path.iterdir()) == []
