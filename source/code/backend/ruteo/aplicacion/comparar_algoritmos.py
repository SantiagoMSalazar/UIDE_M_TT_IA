"""Caso de uso: compara Clarke-Wright con ACO en varias semillas sobre la misma instancia, sin guardar ejecuciones."""
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from statistics import fmean, median, quantiles, stdev
from time import perf_counter

from scipy.stats import wilcoxon

from ruteo.aplicacion.ejecutar_ruteo import armar_instancia
from ruteo.aplicacion.puertos import FuenteMatriz, RepositorioEscuelas
from ruteo.dominio.aco import ParametrosAco, resolver_aco
from ruteo.dominio.clarke_wright import resolver_clarke_wright
from ruteo.dominio.evaluacion import evaluar, planificar_cronograma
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


@dataclass(frozen=True, slots=True)
class Wilcoxon:
    estadistico: float
    p: float

    @property
    def significativa(self) -> bool:
        """ACO es significativamente menor que Clarke-Wright con α = 0,05."""
        return self.p < 0.05


@dataclass(frozen=True, slots=True)
class Estadisticas:
    mejor_m: float
    media_m: float
    mediana_m: float
    desviacion_m: float
    iqr_m: float
    peor_m: float
    media_s: float
    brecha_mejor_pct: float
    brecha_media_pct: float
    brecha_mediana_pct: float
    wilcoxon: Wilcoxon | None


def resumir(comparacion: Comparacion) -> Estadisticas:
    """Resume las corridas de ACO frente a Clarke-Wright con brechas y Wilcoxon de una muestra (ACO < CW)."""
    referencia = comparacion.clarke_wright.distancia_m
    distancias = [resultado.distancia_m for resultado in comparacion.aco]
    primero, _, tercero = quantiles(distancias, n=4, method="inclusive")
    mejor, media, mediana = min(distancias), fmean(distancias), median(distancias)
    prueba = None if all(d == referencia for d in distancias) else wilcoxon([d - referencia for d in distancias], alternative="less")
    return Estadisticas(
        mejor, media, mediana, stdev(distancias) if len(distancias) > 1 else 0.0, tercero - primero, max(distancias),
        fmean(resultado.duracion_s for resultado in comparacion.aco),
        *((valor - referencia) / referencia * 100 for valor in (mejor, media, mediana)),
        prueba and Wilcoxon(float(prueba.statistic), float(prueba.pvalue)),
    )


class CompararAlgoritmos:
    def __init__(self, repositorio: RepositorioEscuelas, fuente: FuenteMatriz, deposito: Punto) -> None:
        """Recibe el repositorio de escuelas, la fuente de matrices y la ubicación del depósito."""
        self._repositorio = repositorio
        self._fuente = fuente
        self._deposito = deposito

    def ejecutar(self, semillas: Sequence[int], escenario: Escenario = Escenario()) -> Comparacion:
        """Arma la instancia una vez, corre Clarke-Wright y ACO con cada semilla y evalúa cada solución."""
        instancia = armar_instancia(self._repositorio, self._fuente, self._deposito, escenario)
        return Comparacion(
            _medir(instancia, "Clarke-Wright", None, resolver_clarke_wright),
            tuple(
                _medir(instancia, "ACO", semilla, lambda instancia, s=semilla: resolver_aco(instancia, ParametrosAco(semilla=s)))
                for semilla in semillas
            ),
        )


def _medir(
    instancia: Instancia, algoritmo: str, semilla: int | None, resolver: Callable[[Instancia], tuple[Ruta, ...]]
) -> Resultado:
    """Resuelve la instancia cronometrando el algoritmo y resume su evaluación y su cronograma."""
    inicio = perf_counter()
    rutas = resolver(instancia)
    duracion = perf_counter() - inicio
    evaluacion = evaluar(instancia, rutas)
    dias = max((asignacion.dia for asignacion in planificar_cronograma(len(rutas), instancia.escenario)), default=0)
    return Resultado(algoritmo, semilla, evaluacion.distancia_total_m, len(rutas), dias, evaluacion.factible, duracion)
