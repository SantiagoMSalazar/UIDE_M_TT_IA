"""Pruebas de la comparación de Clarke-Wright, ACO, GWO y OR-Tools sobre la misma instancia y del comando que la imprime."""
from collections.abc import Sequence
from dataclasses import replace
from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from pruebas.ruteo.prueba_configuracion import RepositorioConfiguracionMemoria
from pruebas.ruteo.prueba_ejecutar_ruteo import DEPOSITO, ESCUELAS, FuenteFija, RepositorioFijo, velocidades
from pruebas.ruteo.prueba_vias import A, RepositorioViasMemoria
from ruteo.aplicacion.comparar_algoritmos import (
    CompararAlgoritmos, Comparacion, Resultado, contrastar, mann_whitney, resumir,
)
from ruteo.aplicacion.configuracion import GestionarConfiguracion
from ruteo.aplicacion.ejecutar_ruteo import SinEscuelasRegistradas
from ruteo.aplicacion.puertos import ErrorResolvedorReferencia, EscuelasSinAcceso, ResolvedorReferencia
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import Configuracion
from ruteo.dominio.modelo import Escenario, Instancia, Ruta
from ruteo.management.commands import comparar_algoritmos

ENCABEZADO = "Algoritmo     Semilla  Distancia (km)  Rutas  Días  Factible  Segundos  Ventana (%)"


@pytest.fixture(autouse=True)
def configuracion_vigente(monkeypatch) -> RepositorioConfiguracionMemoria:
    """El comando lee una configuración vigente en memoria de 12 días hábiles."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(12))
    monkeypatch.setattr(comparar_algoritmos, "construir_gestionar_configuracion", lambda: GestionarConfiguracion(repositorio))
    return repositorio


class ReferenciaFija(ResolvedorReferencia):
    def __init__(self, error: str | None = None) -> None:
        """Guarda el error que lanzará, si lo hay, y registra las instancias recibidas."""
        self._error = error
        self.instancias: list[Instancia] = []

    def resolver(self, instancia: Instancia) -> tuple[Ruta, ...]:
        """Devuelve cada escuela en su propia ruta o lanza el error configurado."""
        self.instancias.append(instancia)
        if self._error:
            raise ErrorResolvedorReferencia(self._error)
        return tuple((nodo,) for nodo in range(1, len(instancia.escuelas) + 1))


def _caso(escuelas=ESCUELAS, referencia: ResolvedorReferencia | None = None) -> CompararAlgoritmos:
    """Arma la comparación con dobles en memoria."""
    return CompararAlgoritmos(RepositorioFijo(escuelas), FuenteFija(), referencia or ReferenciaFija(), DEPOSITO, velocidades())


def prueba_corre_clarke_wright_y_or_tools_una_vez_y_aco_y_gwo_por_semilla_sobre_la_misma_matriz() -> None:
    """Pide la matriz con el depósito primero, pasa la misma instancia a OR-Tools y evalúa cada solución igual."""
    eventos, vias = [], RepositorioViasMemoria()
    vias.forzar(A, "CERRADA")
    fuente, referencia = FuenteFija(eventos), ReferenciaFija()
    caso = CompararAlgoritmos(RepositorioFijo(ESCUELAS), fuente, referencia, DEPOSITO, velocidades(vias, eventos))

    comparacion = caso.ejecutar((0, 1))

    version = eventos[0][2]
    assert eventos == [("aplicar", ((1, 2, 0), (2, 1, 0)), version), ("matriz", version), "liberar"]

    assert fuente.puntos == [DEPOSITO, *(escuela.ubicacion for escuela in ESCUELAS)]
    assert [instancia.escuelas for instancia in referencia.instancias] == [ESCUELAS]
    metaheuristicas = (comparacion.clarke_wright, *comparacion.aco, *comparacion.gwo)
    assert [(r.algoritmo, r.semilla) for r in (*metaheuristicas, comparacion.ortools)] == [
        ("Clarke-Wright", None), ("ACO", 0), ("ACO", 1), ("GWO", 0), ("GWO", 1), ("OR-Tools", None),
    ]
    assert all((r.distancia_m, r.rutas, r.dias, r.factible) == (20000.0, 1, 1, True) for r in metaheuristicas)
    ortools = comparacion.ortools
    assert (ortools.distancia_m, ortools.rutas, ortools.dias, ortools.factible) == (30000.0, 3, 1, True)
    assert all(r.duracion_s >= 0 for r in (*metaheuristicas, ortools))


def prueba_los_cuatro_motores_comparan_la_misma_instancia_con_la_demanda_dividida_por_capacidad() -> None:
    """Con 25, 5 y 5 kits y camión de 10, la primera escuela son tres entregas y cada motor carga a lo sumo 10 kits por ruta."""
    escuelas = tuple(replace(escuela, demanda=demanda) for escuela, demanda in zip(ESCUELAS, (25, 5, 5)))
    referencia = ReferenciaFija()

    comparacion = _caso(escuelas, referencia).ejecutar((0,), Escenario(capacidad_camion=10))

    primera = escuelas[0]
    assert [(i.escuelas, i.kits) for i in referencia.instancias] == [((primera, primera, primera, *escuelas[1:]), (10, 10, 5, 5, 5))]
    resultados = (comparacion.clarke_wright, *comparacion.aco, *comparacion.gwo, comparacion.ortools)
    assert all(r.factible for r in resultados)
    assert min(r.rutas for r in resultados) == 4
    assert comparacion.ortools.rutas == 5


def prueba_con_flota_mixta_divide_por_el_camion_mas_grande_y_cuenta_los_dias_por_vehiculo() -> None:
    """Con 25, 5 y 5 kits y flota de 10 y 5, la primera escuela son tres entregas de hasta 10; las 5 rutas de OR-Tools entran en 3 días."""
    escuelas = tuple(replace(escuela, demanda=demanda) for escuela, demanda in zip(ESCUELAS, (25, 5, 5)))
    referencia = ReferenciaFija()

    comparacion = _caso(escuelas, referencia).ejecutar((0,), Escenario(vehiculos=2, capacidades=(10, 5)))

    assert [i.kits for i in referencia.instancias] == [(10, 10, 5, 5, 5)]
    assert all(r.factible for r in (comparacion.clarke_wright, *comparacion.aco, *comparacion.gwo, comparacion.ortools))
    assert (comparacion.ortools.rutas, comparacion.ortools.dias) == (5, 3)


def prueba_los_cuatro_motores_comparan_con_los_tiempos_a_velocidad_segura_del_escenario() -> None:
    """Con 20 km/h y 10 % los 5 km de cada viaje duran 15 min + 10 % en la instancia común; las distancias no cambian y la comparación guarda el escenario."""
    referencia = ReferenciaFija()
    escenario = Escenario(velocidad_segura_kmh=20, margen_contratiempos_pct=10)

    comparacion = _caso(ESCUELAS, referencia).ejecutar((0,), escenario)

    instancia = referencia.instancias[0]
    assert [list(fila) for fila in instancia.tiempos_s] == [[0.0 if i == j else 990.0 for j in range(4)] for i in range(4)]
    assert [list(fila) for fila in instancia.distancias_m] == [[0.0 if i == j else 5000.0 for j in range(4)] for i in range(4)]
    assert comparacion.escenario == escenario


def prueba_falla_si_no_hay_escuelas_registradas() -> None:
    """Sin escuelas no hay instancia que comparar ni se llama a OR-Tools."""
    referencia = ReferenciaFija()

    with pytest.raises(SinEscuelasRegistradas):
        _caso((), referencia).ejecutar((0,))
    assert referencia.instancias == []


def prueba_sigue_fallando_si_las_vias_dejan_escuelas_sin_acceso() -> None:
    """La comparación no pospone escuelas: con una sola aislada falla con ella, sin llamar a OR-Tools, para comparar siempre la instancia completa."""
    referencia = ReferenciaFija()
    caso = CompararAlgoritmos(RepositorioFijo(ESCUELAS), FuenteFija(inaccesibles=(2,)), referencia, DEPOSITO, velocidades())

    with pytest.raises(EscuelasSinAcceso) as error:
        caso.ejecutar((0,))
    assert error.value.escuelas == (ESCUELAS[1],)
    assert referencia.instancias == []


def _corridas(algoritmo: str, distancias_m: Sequence[float]) -> tuple[Resultado, ...]:
    """Una corrida por distancia, con semillas 0, 1, 2… y duraciones de 1 s, 2 s, 3 s…"""
    return tuple(Resultado(algoritmo, i, d, 3, 2, True, i + 1.0) for i, d in enumerate(distancias_m))


def _comparacion(
    clarke_wright_m: float, aco_m: Sequence[float], gwo_m: Sequence[float] | None = None, ortools_m: float | None = None
) -> Comparacion:
    """Arma una comparación fija; por defecto GWO repite las distancias de ACO y OR-Tools iguala a Clarke-Wright."""
    return Comparacion(
        Resultado("Clarke-Wright", None, clarke_wright_m, 2, 1, True, 0.5),
        _corridas("ACO", aco_m),
        _corridas("GWO", aco_m if gwo_m is None else gwo_m),
        Resultado("OR-Tools", None, clarke_wright_m if ortools_m is None else ortools_m, 2, 1, True, 60.0),
    )


def prueba_resume_mejor_media_mediana_desviacion_iqr_peor_y_tiempo_de_cualquier_algoritmo() -> None:
    """Desviación muestral e IQR con cuartiles inclusivos, para ACO y para GWO con datos distintos."""
    aco = resumir(_corridas("ACO", (100.0, 80.0, 90.0, 100.0, 80.0)))
    gwo = resumir(_corridas("GWO", (130.0, 110.0, 120.0)))

    assert (aco.mejor_m, aco.media_m, aco.mediana_m, aco.peor_m, aco.desviacion_m, aco.iqr_m, aco.media_s) == (
        80.0, 90.0, 90.0, 100.0, 10.0, 20.0, 3.0,
    )
    assert (gwo.mejor_m, gwo.media_m, gwo.mediana_m, gwo.peor_m, gwo.desviacion_m, gwo.iqr_m, gwo.media_s) == (
        110.0, 120.0, 120.0, 130.0, 10.0, 10.0, 2.0,
    )
    assert resumir(_corridas("ACO", (100.0,))).desviacion_m == 0.0


def prueba_contrasta_brechas_contra_la_referencia() -> None:
    """Brecha (algoritmo − referencia) / referencia × 100 de la mejor, la media y la mediana."""
    contraste = contrastar(_corridas("GWO", (130.0, 110.0, 120.0)), 100.0)

    assert (contraste.brecha_mejor_pct, contraste.brecha_media_pct, contraste.brecha_mediana_pct) == (10.0, 20.0, 20.0)


def prueba_wilcoxon_concluye_que_aco_es_menor_cuando_siempre_mejora() -> None:
    """Cinco corridas por debajo de la referencia dan p = 1/32 < 0,05."""
    wilcoxon = contrastar(_corridas("ACO", (99.0, 98.0, 97.0, 96.0, 95.0)), 100.0).wilcoxon

    assert (wilcoxon.estadistico, wilcoxon.p, wilcoxon.significativa) == (0.0, 0.03125, True)


def prueba_wilcoxon_contra_or_tools_no_encuentra_diferencia_cuando_aco_es_peor() -> None:
    """Cinco corridas por encima del valor de OR-Tools dan p = 1 y no hay diferencia significativa."""
    wilcoxon = contrastar(_corridas("ACO", (101.0, 102.0, 103.0, 104.0, 105.0)), 100.0).wilcoxon

    assert (wilcoxon.estadistico, wilcoxon.p, wilcoxon.significativa) == (15.0, 1.0, False)


def prueba_wilcoxon_no_aplica_si_todas_las_corridas_igualan_a_la_referencia() -> None:
    """Sin diferencias distintas de cero no hay prueba."""
    assert contrastar(_corridas("ACO", (100.0, 100.0)), 100.0).wilcoxon is None


def prueba_mann_whitney_da_a12_uno_cuando_toda_corrida_de_aco_es_mas_corta() -> None:
    """U = 0 y A12 = 1; con 5 y 5 corridas el p exacto bilateral es 2/252."""
    prueba = mann_whitney(_corridas("ACO", (95.0, 96.0, 97.0, 98.0, 99.0)), _corridas("GWO", (101.0, 102.0, 103.0, 104.0, 105.0)))

    assert (prueba.estadistico, prueba.p, prueba.a12, prueba.significativa) == (0.0, pytest.approx(2 / 252), 1.0, True)


def prueba_mann_whitney_da_a12_un_medio_con_listas_iguales_y_cero_si_aco_siempre_es_mas_largo() -> None:
    """Listas idénticas: U = 4,5, A12 = 0,5 y p = 1; ACO siempre más largo: A12 = 0."""
    iguales = mann_whitney(_corridas("ACO", (1.0, 2.0, 3.0)), _corridas("GWO", (1.0, 2.0, 3.0)))
    peor = mann_whitney(_corridas("ACO", (4.0, 5.0, 6.0)), _corridas("GWO", (1.0, 2.0, 3.0)))

    assert (iguales.estadistico, iguales.p, iguales.a12, iguales.significativa) == (4.5, 1.0, 0.5, False)
    assert (peor.estadistico, peor.p, peor.a12) == (9.0, pytest.approx(0.1), 0.0)


def prueba_mann_whitney_no_aplica_si_todas_las_corridas_tienen_la_misma_distancia() -> None:
    """Sin variación en ninguna de las dos muestras no hay prueba."""
    assert mann_whitney(_corridas("ACO", (5.0, 5.0)), _corridas("GWO", (5.0, 5.0))) is None


def prueba_comando_imprime_la_tabla_de_los_cuatro_algoritmos_y_las_brechas(monkeypatch) -> None:
    """Imprime una fila por algoritmo y semilla con dobles en memoria, y el resumen con brechas frente a ambas referencias."""
    monkeypatch.setattr(comparar_algoritmos, "construir_comparar_algoritmos", _caso)
    salida = StringIO()

    call_command("comparar_algoritmos", "--semillas", "3", "4", stdout=salida)

    lineas = salida.getvalue().splitlines()
    assert lineas[0] == ENCABEZADO
    assert [linea.split()[:6] + linea.split()[-1:] for linea in lineas[1:7]] == [
        ["Clarke-Wright", "-", "20.000", "1", "1", "sí", "100.00"],
        ["ACO", "3", "20.000", "1", "1", "sí", "100.00"],
        ["ACO", "4", "20.000", "1", "1", "sí", "100.00"],
        ["GWO", "3", "20.000", "1", "1", "sí", "100.00"],
        ["GWO", "4", "20.000", "1", "1", "sí", "100.00"],
        ["OR-Tools", "-", "30.000", "3", "1", "sí", "100.00"],
    ]
    assert lineas[7:13] == [
        "ACO mejor: 20.000 km, brecha 0.00 % frente a Clarke-Wright y -33.33 % frente a OR-Tools",
        "ACO media: 20.000 km, brecha 0.00 % frente a Clarke-Wright y -33.33 % frente a OR-Tools",
        "ACO mediana: 20.000 km, brecha 0.00 % frente a Clarke-Wright y -33.33 % frente a OR-Tools",
        "ACO peor: 20.000 km",
        "ACO desviación estándar: 0.000 km",
        "ACO IQR (Q3 − Q1): 0.000 km",
    ]
    assert lineas[13].startswith("ACO tiempo medio: ")
    assert lineas[14] == "GWO mejor: 20.000 km, brecha 0.00 % frente a Clarke-Wright y -33.33 % frente a OR-Tools"
    assert lineas[-6:] == [
        "Wilcoxon: no aplica, todas las corridas de ACO igualan a Clarke-Wright",
        "Wilcoxon de una muestra (ACO < OR-Tools, α = 0,05): estadístico = 0.0, p = 0.25",
        "ACO no es significativamente menor que OR-Tools (p = 0.25)",
        "Mann-Whitney U bilateral (ACO frente a GWO, α = 0,05): no aplica, todas las corridas tienen la misma distancia",
        "Friedman de los 4 algoritmos pareados por semilla (α = 0,05): χ² = 6.000, p = 0.1116",
        "no hay diferencia significativa entre los 4 algoritmos (p = 0.1116)",
    ]


def prueba_comando_falla_sin_escuelas_o_si_or_tools_no_resuelve(monkeypatch) -> None:
    """Sin escuelas o sin solución de OR-Tools el comando termina con un error legible."""
    monkeypatch.setattr(comparar_algoritmos, "construir_comparar_algoritmos", lambda: _caso(()))
    with pytest.raises(CommandError, match="no hay escuelas PAE registradas"):
        call_command("comparar_algoritmos", stdout=StringIO())

    monkeypatch.setattr(
        comparar_algoritmos, "construir_comparar_algoritmos", lambda: _caso(referencia=ReferenciaFija("OR-Tools no encontró solución"))
    )
    with pytest.raises(CommandError, match="^OR-Tools no encontró solución$"):
        call_command("comparar_algoritmos", "--semillas", "0", stdout=StringIO())


class CasoFijo:
    def __init__(self, comparacion: Comparacion) -> None:
        """Guarda la comparación que devolverá y registra las semillas pedidas."""
        self._comparacion = comparacion
        self.semillas: list[int] = []
        self.escenario, self.parametros, self.guardar = None, None, None

    def ejecutar(
        self, semillas: Sequence[int], escenario: Escenario = Escenario(), parametros: ParametrosAco = ParametrosAco(),
        guardar: bool = False,
    ) -> Comparacion:
        """Registra semillas, escenario, parámetros y guardado y devuelve la comparación fija, con id 7 si se guardó."""
        self.semillas, self.escenario, self.parametros, self.guardar = list(semillas), escenario, parametros, guardar
        return replace(self._comparacion, id=7) if guardar else self._comparacion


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


def prueba_comando_corridas_usa_semillas_0_a_n_e_imprime_estadisticas_wilcoxon_y_mann_whitney(monkeypatch) -> None:
    """--corridas 6 corre las semillas 0 a 5 e imprime los resúmenes, ambos Wilcoxon, Mann-Whitney, A12 y sus conclusiones."""
    caso, lineas = _llamar(
        monkeypatch,
        _comparacion(
            100000.0, (99000.0, 98000.0, 97000.0, 96000.0, 95000.0), (101000.0, 102000.0, 103000.0, 104000.0, 105000.0), 94000.0,
        ),
        "--corridas", "6",
    )

    assert caso.semillas == [0, 1, 2, 3, 4, 5]
    assert lineas[13:] == [
        "ACO mejor: 95.000 km, brecha -5.00 % frente a Clarke-Wright y 1.06 % frente a OR-Tools",
        "ACO media: 97.000 km, brecha -3.00 % frente a Clarke-Wright y 3.19 % frente a OR-Tools",
        "ACO mediana: 97.000 km, brecha -3.00 % frente a Clarke-Wright y 3.19 % frente a OR-Tools",
        "ACO peor: 99.000 km",
        "ACO desviación estándar: 1.581 km",
        "ACO IQR (Q3 − Q1): 2.000 km",
        "ACO tiempo medio: 3.00 s",
        "GWO mejor: 101.000 km, brecha 1.00 % frente a Clarke-Wright y 7.45 % frente a OR-Tools",
        "GWO media: 103.000 km, brecha 3.00 % frente a Clarke-Wright y 9.57 % frente a OR-Tools",
        "GWO mediana: 103.000 km, brecha 3.00 % frente a Clarke-Wright y 9.57 % frente a OR-Tools",
        "GWO peor: 105.000 km",
        "GWO desviación estándar: 1.581 km",
        "GWO IQR (Q3 − Q1): 2.000 km",
        "GWO tiempo medio: 3.00 s",
        "Wilcoxon de una muestra (ACO < Clarke-Wright, α = 0,05): estadístico = 0.0, p = 0.03125",
        "ACO es significativamente menor que Clarke-Wright (p = 0.03125)",
        "Wilcoxon de una muestra (ACO < OR-Tools, α = 0,05): estadístico = 15.0, p = 1",
        "ACO no es significativamente menor que OR-Tools (p = 1)",
        "Mann-Whitney U bilateral (ACO frente a GWO, α = 0,05): U = 0.0, p = 0.007937",
        "ACO y GWO difieren significativamente (p = 0.007937)",
        "A12 de Vargha-Delaney: probabilidad de que una corrida de ACO sea más corta que una de GWO (los empates cuentan la mitad)",
        "A12 = 1.000",
        "Friedman de los 4 algoritmos pareados por semilla (α = 0,05): χ² = 15.000, p = 0.001817",
        "los 4 algoritmos difieren significativamente (p = 0.001817)",
    ]


def prueba_comando_imprime_sin_diferencia_y_no_aplica(monkeypatch) -> None:
    """Sin diferencia entre ACO y GWO lo dice; sin diferencias con la referencia Wilcoxon no aplica."""
    _, iguales = _llamar(monkeypatch, _comparacion(100000.0, (1000.0, 2000.0, 3000.0)))
    _, sin_variacion = _llamar(monkeypatch, _comparacion(100000.0, (100000.0, 100000.0)))

    assert iguales[-5] == "no hay diferencia significativa entre ACO y GWO (p = 1)"
    assert iguales[-2:] == [
        "Friedman de los 4 algoritmos pareados por semilla (α = 0,05): χ² = 9.000, p = 0.02929",
        "los 4 algoritmos difieren significativamente (p = 0.02929)",
    ]
    assert sin_variacion[-4:] == [
        "Wilcoxon: no aplica, todas las corridas de ACO igualan a Clarke-Wright",
        "Wilcoxon: no aplica, todas las corridas de ACO igualan a OR-Tools",
        "Mann-Whitney U bilateral (ACO frente a GWO, α = 0,05): no aplica, todas las corridas tienen la misma distancia",
        "Friedman: no aplica, hacen falta al menos 2 semillas y alguna diferencia entre las distancias",
    ]


def prueba_comando_falla_con_corridas_y_semillas_o_corridas_no_positivas(monkeypatch) -> None:
    """--corridas y --semillas se excluyen, --corridas pide al menos 1 y la comparación no se ejecuta."""
    caso = CasoFijo(_comparacion(100.0, (100.0,)))
    monkeypatch.setattr(comparar_algoritmos, "construir_comparar_algoritmos", lambda: caso)

    with pytest.raises(CommandError, match="^usa --corridas o --semillas, no ambas$"):
        call_command("comparar_algoritmos", "--corridas", "3", "--semillas", "1", stdout=StringIO())
    with pytest.raises(CommandError, match="^--corridas debe ser al menos 1$"):
        call_command("comparar_algoritmos", "--corridas", "0", stdout=StringIO())
    assert caso.semillas == []


def prueba_comando_escribe_csv_con_una_fila_por_corrida_de_los_cuatro_algoritmos(monkeypatch, tmp_path) -> None:
    """--csv escribe en UTF-8 Clarke-Wright, cada corrida de ACO y de GWO, y OR-Tools, creando la carpeta si falta."""
    ruta = tmp_path / "resultados" / "comparacion.csv"

    _llamar(
        monkeypatch, _comparacion(100000.0, (99000.0, 101234.6), (102000.0, 98765.4), 97500.0),
        "--semillas", "0", "1", "--csv", str(ruta),
    )

    assert ruta.read_text(encoding="utf-8").splitlines() == [
        "algoritmo,semilla,distancia_km,rutas,dias,factible,segundos,ventana_pct",
        "Clarke-Wright,,100.000,2,1,sí,0.50,100.00",
        "ACO,0,99.000,3,2,sí,1.00,100.00",
        "ACO,1,101.235,3,2,sí,2.00,100.00",
        "GWO,0,102.000,3,2,sí,1.00,100.00",
        "GWO,1,98.765,3,2,sí,2.00,100.00",
        "OR-Tools,,97.500,2,1,sí,60.00,100.00",
    ]


def prueba_comando_sin_csv_no_escribe_archivos(monkeypatch, tmp_path) -> None:
    """Sin --csv el comando solo imprime."""
    monkeypatch.chdir(tmp_path)

    _llamar(monkeypatch, _comparacion(100.0, (100.0,)))

    assert list(tmp_path.iterdir()) == []


def prueba_comando_usa_los_dias_habiles_vigentes_y_los_parametros_aco_por_defecto_sin_guardar(monkeypatch) -> None:
    """Sin opciones de ACO corre con ParametrosAco, el escenario fijo con los días de la configuración vigente y no guarda."""
    caso, lineas = _llamar(monkeypatch, _comparacion(100.0, (100.0,)))

    assert (caso.escenario, caso.parametros, caso.guardar) == (Escenario(dias_habiles=12), ParametrosAco(), False)
    assert not any("guardada" in linea for linea in lineas)


def prueba_comando_usa_el_horario_de_visita_vigente(monkeypatch, configuracion_vigente) -> None:
    """El escenario de la comparación lleva el inicio y el fin (límite de servicio) del horario vigente."""
    configuracion_vigente.configuracion = Configuracion(12, hora_inicio_visita_s=8 * 3600, hora_fin_visita_s=15 * 3600)

    caso, _ = _llamar(monkeypatch, _comparacion(100.0, (100.0,)))

    assert caso.escenario == Escenario(dias_habiles=12, hora_inicio_visita_s=8 * 3600, hora_limite_servicio_s=15 * 3600)


def prueba_comando_usa_la_velocidad_segura_y_el_margen_vigentes(monkeypatch, configuracion_vigente) -> None:
    """El escenario de la comparación lleva la velocidad segura y el margen de contratiempos vigentes."""
    configuracion_vigente.configuracion = Configuracion(12, velocidad_segura_kmh=40, margen_contratiempos_pct=25)

    caso, _ = _llamar(monkeypatch, _comparacion(100.0, (100.0,)))

    assert caso.escenario == Escenario(dias_habiles=12, velocidad_segura_kmh=40, margen_contratiempos_pct=25)


def prueba_comando_pasa_las_opciones_de_aco_y_con_guardar_informa_el_id(monkeypatch) -> None:
    """--hormigas, --iteraciones, --alfa, --beta, --rho y --p-mejor llegan a ACO; con --guardar imprime el id guardado al final."""
    caso, lineas = _llamar(
        monkeypatch, _comparacion(100.0, (100.0,)), "--guardar", "--hormigas", "30", "--iteraciones", "200", "--alfa", "1.5",
        "--beta", "3", "--rho", "0.1", "--p-mejor", "0.2",
    )

    assert caso.parametros == ParametrosAco(hormigas=30, iteraciones=200, alfa=1.5, beta=3.0, rho=0.1, p_mejor=0.2)
    assert caso.guardar is True
    assert lineas[-1] == "Comparación guardada con id 7."


@pytest.mark.parametrize(("argumentos", "mensaje"), [
    (("--hormigas", "0"), "hormigas debe ser al menos 1"),
    (("--rho", "0"), "rho debe ser mayor que 0 y a lo sumo 1"),
    (("--p-mejor", "1"), "p_mejor debe ser mayor que 0 y menor que 1"),
    (("--semillas", "1", "1"), "--semillas no puede repetir semillas"),
])
def prueba_comando_falla_con_parametros_aco_invalidos_o_semillas_repetidas_sin_comparar(monkeypatch, argumentos, mensaje) -> None:
    """Parámetros que la configuración no podría publicar o semillas repetidas terminan con error antes de comparar."""
    caso = CasoFijo(_comparacion(100.0, (100.0,)))
    monkeypatch.setattr(comparar_algoritmos, "construir_comparar_algoritmos", lambda: caso)

    with pytest.raises(CommandError, match=f"^{mensaje}$"):
        call_command("comparar_algoritmos", *argumentos, stdout=StringIO())
    assert caso.semillas == []


def prueba_comando_guardar_persiste_la_comparacion_real_en_el_repositorio(monkeypatch) -> None:
    """Con --guardar y la comparación real en memoria, el repositorio recibe las 2 semillas, los parámetros y los 12 días vigentes."""
    from pruebas.ruteo.prueba_comparaciones import RepositorioComparacionesMemoria

    repositorio = RepositorioComparacionesMemoria()
    monkeypatch.setattr(
        comparar_algoritmos, "construir_comparar_algoritmos",
        lambda: CompararAlgoritmos(RepositorioFijo(ESCUELAS), FuenteFija(), ReferenciaFija(), DEPOSITO, velocidades(), repositorio),
    )
    salida = StringIO()

    call_command("comparar_algoritmos", "--guardar", "--semillas", "0", "1", "--hormigas", "2", "--iteraciones", "2", stdout=salida)

    guardada = repositorio.comparaciones[1]
    assert ([r.semilla for r in guardada.aco], guardada.escenario.dias_habiles) == ([0, 1], 12)
    assert (guardada.parametros.hormigas, guardada.parametros.iteraciones) == (2, 2)
    assert salida.getvalue().splitlines()[-1] == "Comparación guardada con id 1."
