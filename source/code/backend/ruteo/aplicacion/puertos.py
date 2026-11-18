"""Puertos que el motor de ruteo necesita de la infraestructura."""
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass

from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.modelo import Escenario, Escuela, Instancia, Punto, Ruta


@dataclass(frozen=True, slots=True)
class Institucion:
    escuela: Escuela
    canton: str
    parroquia: str
    sostenimiento: str


@dataclass(frozen=True, slots=True)
class Parada:
    escuela: Escuela
    fin_servicio_s: int


@dataclass(frozen=True, slots=True)
class RutaProgramada:
    numero: int
    dia: int
    vehiculo: int
    distancia_m: float
    paradas: tuple[Parada, ...]


@dataclass(frozen=True, slots=True)
class Ejecucion:
    escenario: Escenario
    parametros: ParametrosAco
    factible: bool
    distancia_total_m: float
    duracion_s: float
    incumplimientos: tuple[str, ...]
    rutas: tuple[RutaProgramada, ...]
    id: int | None = None


class ErrorFuenteMatriz(Exception):
    pass


class ErrorResolvedorReferencia(Exception):
    pass


class RepositorioEscuelas(ABC):
    @abstractmethod
    def registrar(self, institucion: Institucion) -> None:
        """Guarda la institución o actualiza la que tenga el mismo AMIE."""

    @abstractmethod
    def listar(self) -> tuple[Escuela, ...]:
        """Devuelve las escuelas PAE registradas, ordenadas por AMIE."""


class FuenteMatriz(ABC):
    @abstractmethod
    def obtener(self, puntos: Sequence[Punto]) -> tuple[list[list[float]], list[list[float]]]:
        """Devuelve las matrices de distancias en metros y tiempos en segundos entre los puntos, en su orden."""


class FuenteGeometria(ABC):
    @abstractmethod
    def trazar(self, puntos: Sequence[Punto]) -> list[tuple[float, float]]:
        """Devuelve la polilínea por calles que recorre los puntos en orden, como pares (latitud, longitud)."""


class ResolvedorReferencia(ABC):
    @abstractmethod
    def resolver(self, instancia: Instancia) -> tuple[Ruta, ...]:
        """Devuelve las rutas no vacías de la solución de referencia como tuplas de nodos de escuela."""


class RepositorioEjecuciones(ABC):
    @abstractmethod
    def guardar(self, ejecucion: Ejecucion) -> int:
        """Guarda la ejecución completa y devuelve su id."""

    @abstractmethod
    def obtener(self, identificador: int) -> Ejecucion | None:
        """Devuelve la ejecución con ese id o None si no existe."""
