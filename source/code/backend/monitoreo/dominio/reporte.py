"""Entidades que describen la salud de la plataforma."""
from dataclasses import dataclass
from enum import StrEnum


class EstadoComponente(StrEnum):
    DISPONIBLE = "disponible"
    NO_DISPONIBLE = "no_disponible"


@dataclass(frozen=True, slots=True)
class ReporteComponente:
    nombre: str
    estado: EstadoComponente
    detalle: str = ""

    @classmethod
    def disponible(cls, nombre: str, detalle: str = "") -> "ReporteComponente":
        """Crea el reporte de un componente que respondió correctamente."""
        return cls(nombre, EstadoComponente.DISPONIBLE, detalle)

    @classmethod
    def no_disponible(cls, nombre: str, detalle: str) -> "ReporteComponente":
        """Crea el reporte de un componente que no respondió."""
        return cls(nombre, EstadoComponente.NO_DISPONIBLE, detalle)


@dataclass(frozen=True, slots=True)
class ReporteSalud:
    componentes: tuple[ReporteComponente, ...]

    @property
    def esta_disponible(self) -> bool:
        """Indica si todos los componentes están disponibles."""
        return all(componente.estado is EstadoComponente.DISPONIBLE for componente in self.componentes)
