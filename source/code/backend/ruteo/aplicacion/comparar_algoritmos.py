"""Caso de uso: compara Clarke-Wright con ACO en varias semillas sobre la misma instancia, sin guardar ejecuciones."""
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from statistics import fmean
from time import perf_counter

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

    @property
    def mejor_aco_m(self) -> float:
        """Menor distancia de ACO entre las semillas."""
        return min(resultado.distancia_m for resultado in self.aco)

    @property
    def media_aco_m(self) -> float:
        """Distancia media de ACO entre las semillas."""
        return fmean(resultado.distancia_m for resultado in self.aco)

    def brecha_pct(self, distancia_m: float) -> float:
        """Brecha porcentual de una distancia frente a Clarke-Wright."""
        return (distancia_m - self.clarke_wright.distancia_m) / self.clarke_wright.distancia_m * 100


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
