"""Caso de uso: compara Clarke-Wright, ACO, GWO y OR-Tools sobre la misma instancia, con sus estadísticas, y opcionalmente guarda la comparación."""
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from math import isnan
from statistics import fmean, median, quantiles, stdev
from time import perf_counter

from scipy.stats import friedmanchisquare, mannwhitneyu, wilcoxon

from ruteo.aplicacion.ejecutar_ruteo import armar_instancia, rutas_programadas
from ruteo.aplicacion.puertos import (
    Comparacion, FuenteMatriz, RepositorioComparaciones, RepositorioEscuelas, ResolvedorReferencia, Resultado, RutaProgramada,
)
from ruteo.aplicacion.vias import AplicarVelocidades
from ruteo.dominio.aco import ParametrosAco, resolver_aco
from ruteo.dominio.clarke_wright import resolver_clarke_wright
from ruteo.dominio.entregas import dividir_entregas, en_ventana_pct, programar
from ruteo.dominio.evaluacion import evaluar
from ruteo.dominio.gwo import ParametrosGwo, resolver_gwo
from ruteo.dominio.modelo import Escenario, Instancia, Punto, Ruta

NOMBRES = {"aco": "ACO", "gwo": "GWO", "clarke_wright": "Clarke-Wright", "ortools": "OR-Tools"}


@dataclass(frozen=True, slots=True)
class Prueba:
    estadistico: float
    p: float

    @property
    def significativa(self) -> bool:
        """La prueba rechaza la hipótesis nula con α = 0,05."""
        return self.p < 0.05


@dataclass(frozen=True, slots=True)
class MannWhitney(Prueba):
    a12: float


@dataclass(frozen=True, slots=True)
class Wilcoxon:
    contra: str
    p: float | None
    mejor: str | None


@dataclass(frozen=True, slots=True)
class Estadisticas:
    mejor_m: float
    media_m: float
    mediana_m: float
    desviacion_m: float
    iqr_m: float
    peor_m: float
    media_s: float


@dataclass(frozen=True, slots=True)
class Contraste:
    brecha_mejor_pct: float
    brecha_media_pct: float
    brecha_mediana_pct: float
    wilcoxon: Prueba | None


@dataclass(frozen=True, slots=True)
class ResumenAlgoritmo:
    clave: str
    nombre: str
    corridas: tuple[Resultado, ...]
    media_m: float
    desviacion_m: float | None
    mejor_m: float
    peor_m: float
    ventana_pct: float
    computo_s: float
    brecha_pct: float
    mejor: bool
    rutas: tuple[RutaProgramada, ...]


def resumir(corridas: Sequence[Resultado]) -> Estadisticas:
    """Resume las corridas de un algoritmo: mejor, media, mediana, desviación muestral, IQR, peor y tiempo medio."""
    distancias = _distancias(corridas)
    primero, _, tercero = quantiles(distancias, n=4, method="inclusive")
    return Estadisticas(
        min(distancias), fmean(distancias), median(distancias), stdev(distancias) if len(distancias) > 1 else 0.0,
        tercero - primero, max(distancias), fmean(resultado.duracion_s for resultado in corridas),
    )


def contrastar(corridas: Sequence[Resultado], referencia_m: float) -> Contraste:
    """Brechas de la mejor, la media y la mediana contra la referencia y Wilcoxon de una muestra (corridas < referencia)."""
    resumen, distancias = resumir(corridas), _distancias(corridas)
    prueba = None if all(d == referencia_m for d in distancias) else wilcoxon([d - referencia_m for d in distancias], alternative="less")
    return Contraste(
        *((valor - referencia_m) / referencia_m * 100 for valor in (resumen.mejor_m, resumen.media_m, resumen.mediana_m)),
        prueba and Prueba(float(prueba.statistic), float(prueba.pvalue)),
    )


def mann_whitney(primeras: Sequence[Resultado], segundas: Sequence[Resultado]) -> MannWhitney | None:
    """Mann-Whitney U bilateral y A12 de Vargha-Delaney: probabilidad de que una de las primeras sea más corta (empates a medias)."""
    x, y = _distancias(primeras), _distancias(segundas)
    if len({*x, *y}) == 1:
        return None
    prueba = mannwhitneyu(x, y, alternative="two-sided")
    return MannWhitney(float(prueba.statistic), float(prueba.pvalue), 1 - float(prueba.statistic) / (len(x) * len(y)))


def corridas_de(comparacion: Comparacion, clave: str) -> tuple[Resultado, ...]:
    """Corridas del algoritmo con esa clave (aco, gwo, clarke_wright u ortools); los deterministas tienen una."""
    return {
        "aco": comparacion.aco, "gwo": comparacion.gwo,
        "clarke_wright": (comparacion.clarke_wright,), "ortools": (comparacion.ortools,),
    }[clave]


def mejor_corrida(corridas: Sequence[Resultado]) -> Resultado:
    """La corrida de menor distancia; ante empate, la primera."""
    return min(corridas, key=lambda resultado: resultado.distancia_m)


def friedman(comparacion: Comparacion) -> Prueba | None:
    """Friedman sobre las distancias de los 4 algoritmos pareadas por semilla, con los deterministas repetidos; None con menos de 2 semillas o sin diferencias."""
    gwo = {resultado.semilla: resultado.distancia_m for resultado in comparacion.gwo}
    pares = [(resultado.distancia_m, gwo[resultado.semilla]) for resultado in comparacion.aco if resultado.semilla in gwo]
    referencias = {comparacion.clarke_wright.distancia_m, comparacion.ortools.distancia_m}
    if len(pares) < 2 or len({*referencias, *(d for par in pares for d in par)}) == 1:
        return None
    n = len(pares)
    try:
        prueba = friedmanchisquare(
            [aco for aco, _ in pares], [gwo for _, gwo in pares],
            [comparacion.clarke_wright.distancia_m] * n, [comparacion.ortools.distancia_m] * n,
        )
    except ValueError:
        return None
    if isnan(prueba.statistic) or isnan(prueba.pvalue):
        return None
    return Prueba(float(prueba.statistic), float(prueba.pvalue))


def contrastes_aco(comparacion: Comparacion) -> tuple[Wilcoxon, ...]:
    """Wilcoxon unilateral (alternativa: ACO menor) de ACO pareado con GWO por semilla y de una muestra frente a Clarke-Wright y OR-Tools."""
    gwo = {resultado.semilla: resultado.distancia_m for resultado in comparacion.gwo}
    diferencias = (
        ("gwo", [r.distancia_m - gwo[r.semilla] for r in comparacion.aco if r.semilla in gwo]),
        ("clarke_wright", [r.distancia_m - comparacion.clarke_wright.distancia_m for r in comparacion.aco]),
        ("ortools", [r.distancia_m - comparacion.ortools.distancia_m for r in comparacion.aco]),
    )
    return tuple(_wilcoxon(contra, valores) for contra, valores in diferencias)


def _wilcoxon(contra: str, diferencias: Sequence[float]) -> Wilcoxon:
    """Sin diferencias distintas de cero p y mejor son None; si p < 0,05, ACO es significativamente menor y mejor es aco."""
    if not any(diferencias):
        return Wilcoxon(contra, None, None)
    p = float(wilcoxon(diferencias, alternative="less").pvalue)
    return Wilcoxon(contra, p, "aco" if p < 0.05 else None)


def resumir_algoritmos(comparacion: Comparacion) -> tuple[ResumenAlgoritmo, ...]:
    """Resume cada algoritmo, ordenados por distancia media: desviación (None en los deterministas), ventana y cómputo medios, brecha frente a la mejor media, marca de mejor y rutas de su mejor corrida."""
    resumenes = {clave: resumir(corridas_de(comparacion, clave)) for clave in NOMBRES}
    minima = min(resumen.media_m for resumen in resumenes.values())
    return tuple(sorted(
        (
            ResumenAlgoritmo(
                clave, nombre, corridas, resumen.media_m, None if corridas[0].semilla is None else resumen.desviacion_m,
                resumen.mejor_m, resumen.peor_m, fmean(r.ventana_pct for r in corridas), resumen.media_s,
                (resumen.media_m - minima) / minima * 100, resumen.media_m == minima, mejor_corrida(corridas).rutas_programadas,
            )
            for clave, nombre in NOMBRES.items()
            for corridas, resumen in ((corridas_de(comparacion, clave), resumenes[clave]),)
        ),
        key=lambda resumen: resumen.media_m,
    ))


def _distancias(corridas: Sequence[Resultado]) -> list[float]:
    """Distancias de las corridas, en su orden."""
    return [resultado.distancia_m for resultado in corridas]


def _solo_mejores_rutas(comparacion: Comparacion) -> Comparacion:
    """Deja las rutas solo en la mejor corrida de cada algoritmo."""
    def podar(corridas: tuple[Resultado, ...]) -> tuple[Resultado, ...]:
        """Quita las rutas de las corridas que no son la mejor."""
        mejor = mejor_corrida(corridas)
        return tuple(c if c is mejor else replace(c, rutas_programadas=()) for c in corridas)

    return replace(comparacion, aco=podar(comparacion.aco), gwo=podar(comparacion.gwo))


class CompararAlgoritmos:
    def __init__(
        self, repositorio: RepositorioEscuelas, fuente: FuenteMatriz, referencia: ResolvedorReferencia, deposito: Punto,
        velocidades: AplicarVelocidades, comparaciones: RepositorioComparaciones | None = None,
    ) -> None:
        """Recibe el repositorio de escuelas, la fuente de matrices, el resolvedor de referencia, el depósito, las velocidades y dónde guardar las comparaciones."""
        self._repositorio = repositorio
        self._fuente = fuente
        self._referencia = referencia
        self._deposito = deposito
        self._velocidades = velocidades
        self._comparaciones = comparaciones

    def ejecutar(
        self, semillas: Sequence[int], escenario: Escenario = Escenario(), parametros: ParametrosAco = ParametrosAco(),
        guardar: bool = False,
    ) -> Comparacion:
        """Arma la instancia una vez con la demanda dividida por la mayor capacidad de la flota, corre OR-Tools primero para fallar pronto, Clarke-Wright, y ACO con los parámetros dados y GWO por semilla; con guardar, persiste la comparación con las rutas de la mejor corrida de cada algoritmo y la devuelve con su id."""
        instancia, _, _ = armar_instancia(self._repositorio, self._fuente, self._deposito, escenario, self._velocidades)
        instituciones = len(instancia.escuelas)
        instancia = dividir_entregas(instancia)
        ortools = _medir(instancia, "OR-Tools", None, self._referencia.resolver)
        comparacion = Comparacion(
            _medir(instancia, "Clarke-Wright", None, resolver_clarke_wright),
            tuple(
                _medir(instancia, "ACO", semilla, lambda instancia, s=semilla: resolver_aco(instancia, replace(parametros, semilla=s)))
                for semilla in semillas
            ),
            tuple(
                _medir(instancia, "GWO", semilla, lambda instancia, s=semilla: resolver_gwo(instancia, ParametrosGwo(semilla=s)))
                for semilla in semillas
            ),
            ortools, escenario, self._deposito, instituciones, parametros,
        )
        if not guardar:
            return comparacion
        return replace(comparacion, id=self._comparaciones.guardar(_solo_mejores_rutas(comparacion)))


def _medir(
    instancia: Instancia, algoritmo: str, semilla: int | None, resolver: Callable[[Instancia], tuple[Ruta, ...]]
) -> Resultado:
    """Resuelve la instancia cronometrando el algoritmo, la evalúa y la programa: días, ventana y rutas programadas."""
    inicio = perf_counter()
    rutas = resolver(instancia)
    duracion = perf_counter() - inicio
    evaluacion = evaluar(instancia, rutas)
    programacion = programar(instancia, rutas)
    return Resultado(
        algoritmo, semilla, evaluacion.distancia_total_m, len(rutas), max((r.dia for r in programacion.rutas), default=0),
        evaluacion.factible, duracion, en_ventana_pct(programacion, instancia.escenario.hora_limite_servicio_s),
        rutas_programadas(programacion),
    )
