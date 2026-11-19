"""Caso de uso: compara Clarke-Wright, ACO, GWO y OR-Tools sobre la misma instancia, sin guardar ejecuciones."""
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from statistics import fmean, median, quantiles, stdev
from time import perf_counter

from scipy.stats import mannwhitneyu, wilcoxon

from ruteo.aplicacion.ejecutar_ruteo import armar_instancia
from ruteo.aplicacion.puertos import FuenteMatriz, RepositorioEscuelas, ResolvedorReferencia
from ruteo.aplicacion.vias import AplicarVelocidades
from ruteo.dominio.aco import ParametrosAco, resolver_aco
from ruteo.dominio.clarke_wright import resolver_clarke_wright
from ruteo.dominio.entregas import dividir_entregas
from ruteo.dominio.evaluacion import evaluar, planificar_cronograma
from ruteo.dominio.gwo import ParametrosGwo, resolver_gwo
from ruteo.dominio.modelo import Escenario, Instancia, Punto, Ruta


@dataclass(frozen=True, slots=True)
class Resultado:
    algoritmo: str
    semilla: int | None
    distancia_m: float
    rutas: int
    dias: int
    factible: bool
    duracion_s: float


@dataclass(frozen=True, slots=True)
class Comparacion:
    clarke_wright: Resultado
    aco: tuple[Resultado, ...]
    gwo: tuple[Resultado, ...]
    ortools: Resultado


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


def _distancias(corridas: Sequence[Resultado]) -> list[float]:
    """Distancias de las corridas, en su orden."""
    return [resultado.distancia_m for resultado in corridas]


class CompararAlgoritmos:
    def __init__(
        self, repositorio: RepositorioEscuelas, fuente: FuenteMatriz, referencia: ResolvedorReferencia, deposito: Punto,
        velocidades: AplicarVelocidades,
    ) -> None:
        """Recibe el repositorio de escuelas, la fuente de matrices, el resolvedor de referencia, el depósito y las velocidades."""
        self._repositorio = repositorio
        self._fuente = fuente
        self._referencia = referencia
        self._deposito = deposito
        self._velocidades = velocidades

    def ejecutar(self, semillas: Sequence[int], escenario: Escenario = Escenario()) -> Comparacion:
        """Arma la instancia una vez con la demanda dividida por la mayor capacidad de la flota, corre OR-Tools primero para fallar pronto, Clarke-Wright, y ACO y GWO por semilla."""
        instancia, _ = armar_instancia(self._repositorio, self._fuente, self._deposito, escenario, self._velocidades)
        instancia = dividir_entregas(instancia)
        ortools = _medir(instancia, "OR-Tools", None, self._referencia.resolver)
        return Comparacion(
            _medir(instancia, "Clarke-Wright", None, resolver_clarke_wright),
            tuple(
                _medir(instancia, "ACO", semilla, lambda instancia, s=semilla: resolver_aco(instancia, ParametrosAco(semilla=s)))
                for semilla in semillas
            ),
            tuple(
                _medir(instancia, "GWO", semilla, lambda instancia, s=semilla: resolver_gwo(instancia, ParametrosGwo(semilla=s)))
                for semilla in semillas
            ),
            ortools,
        )


def _medir(
    instancia: Instancia, algoritmo: str, semilla: int | None, resolver: Callable[[Instancia], tuple[Ruta, ...]]
) -> Resultado:
    """Resuelve la instancia cronometrando el algoritmo y resume su evaluación y su cronograma."""
    inicio = perf_counter()
    rutas = resolver(instancia)
    duracion = perf_counter() - inicio
    evaluacion = evaluar(instancia, rutas)
    cargas = [sum(instancia.kits[nodo - 1] for nodo in ruta) for ruta in rutas]
    dias = max((asignacion.dia for asignacion in planificar_cronograma(len(rutas), instancia.escenario, cargas)), default=0)
    return Resultado(algoritmo, semilla, evaluacion.distancia_total_m, len(rutas), dias, evaluacion.factible, duracion)
