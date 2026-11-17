"""Puertos que el motor de ruteo necesita de la infraestructura."""
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass

from ruteo.dominio.modelo import Escuela, Punto


@dataclass(frozen=True, slots=True)
class Institucion:
    escuela: Escuela
    canton: str
    parroquia: str
    sostenimiento: str


class ErrorFuenteMatriz(Exception):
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
