"""Reglas del ciclo de entregas del proveedor: lo entregado y lo que falta por escuela, las escuelas que aún hay que planificar y la validación de los kits entregados en una parada."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime

from ruteo.dominio.modelo import Escuela

KITS_INVALIDOS = "Los kits entregados deben ser un entero de 0 en adelante."
CICLO_COMPLETO = "Todas las escuelas tienen sus kits entregados en el ciclo; inicia un nuevo ciclo para volver a planificar."
CICLO_CERRADO = "La ejecución es de un ciclo anterior; sus entregas ya no se pueden cambiar."


class EntregaInvalida(Exception):
    def __init__(self, mensaje: str, campo: str = "kits") -> None:
        """Guarda el mensaje y el campo rechazado."""
        super().__init__(mensaje)
        self.campo = campo


@dataclass(frozen=True, slots=True)
class Ciclo:
    id: int
    numero: int
    iniciado_en: datetime


@dataclass(frozen=True, slots=True)
class AvanceEscuela:
    escuela: Escuela
    entregados: int
    registrada: bool

    @property
    def faltan(self) -> int:
        """Kits que le faltan a la escuela en el ciclo; nunca negativo."""
        return max(self.escuela.demanda - self.entregados, 0)

    @property
    def completa(self) -> bool:
        """La escuela tiene alguna entrega registrada en el ciclo y no le falta nada."""
        return self.registrada and self.faltan == 0


@dataclass(frozen=True, slots=True)
class ResumenCiclo:
    ciclo: Ciclo
    escuelas: tuple[AvanceEscuela, ...]

    @property
    def kits_total(self) -> int:
        """Demanda completa de las escuelas en kits."""
        return sum(a.escuela.demanda for a in self.escuelas)

    @property
    def kits_entregados(self) -> int:
        """Kits entregados en el ciclo, sin contar lo que pase de la demanda de cada escuela."""
        return sum(a.escuela.demanda - a.faltan for a in self.escuelas)

    @property
    def escuelas_completas(self) -> int:
        """Escuelas completas en el ciclo."""
        return sum(a.completa for a in self.escuelas)


def avance(escuelas: Sequence[Escuela], entregadas: Mapping[str, int]) -> tuple[AvanceEscuela, ...]:
    """Avance de cada escuela con los kits entregados por AMIE en el ciclo; registrada si su AMIE tiene alguna entrega, aunque sea 0."""
    return tuple(AvanceEscuela(e, entregadas.get(e.amie, 0), e.amie in entregadas) for e in escuelas)


def escuelas_por_entregar(escuelas: Sequence[Escuela], entregadas: Mapping[str, int]) -> tuple[Escuela, ...]:
    """Escuelas que aún hay que planificar en el ciclo, cada una con lo que le falta como demanda; omite las completas. Sin entregas devuelve las mismas."""
    if not entregadas:
        return tuple(escuelas)
    return tuple(replace(a.escuela, demanda=a.faltan) for a in avance(escuelas, entregadas) if not a.completa)


def validar_kits(kits: object, faltan: int) -> int:
    """Devuelve los kits si son un entero de 0 hasta lo que falta; si no, lanza EntregaInvalida en kits."""
    if not isinstance(kits, int) or isinstance(kits, bool) or kits < 0:
        raise EntregaInvalida(KITS_INVALIDOS)
    if kits > faltan:
        raise EntregaInvalida(f"Los kits entregados no pueden superar los {faltan} que le faltan a la escuela en el ciclo.")
    return kits
