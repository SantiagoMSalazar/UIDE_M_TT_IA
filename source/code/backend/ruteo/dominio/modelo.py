"""Entidades de una instancia del problema de ruteo del PAE."""
from collections.abc import Sequence
from dataclasses import dataclass

Matriz = Sequence[Sequence[float]]
Ruta = tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Punto:
    latitud: float
    longitud: float


@dataclass(frozen=True, slots=True)
class Escuela:
    amie: str
    nombre: str
    ubicacion: Punto


@dataclass(frozen=True, slots=True)
class Escenario:
    vehiculos: int = 3
    dias_habiles: int = 10
    max_escuelas_por_ruta: int = 12
    tiempo_servicio_s: int = 20 * 60
    hora_salida_s: int = 7 * 3600
    hora_limite_servicio_s: int = 16 * 3600

    def __post_init__(self) -> None:
        """Valida que haya al menos un vehículo, un día hábil y una escuela por ruta."""
        for campo in ("vehiculos", "dias_habiles", "max_escuelas_por_ruta"):
            if getattr(self, campo) < 1:
                raise ValueError(f"{campo} debe ser al menos 1")

    @property
    def max_rutas(self) -> int:
        """Rutas disponibles en el horizonte: una por vehículo y día hábil."""
        return self.vehiculos * self.dias_habiles


@dataclass(frozen=True, slots=True)
class Instancia:
    deposito: Punto
    escuelas: tuple[Escuela, ...]
    distancias_m: Matriz
    tiempos_s: Matriz
    escenario: Escenario

    def __post_init__(self) -> None:
        """Valida que las matrices cubran el depósito (nodo 0) y cada escuela (nodos 1..n)."""
        tamano = len(self.escuelas) + 1
        for nombre, matriz in (("distancias", self.distancias_m), ("tiempos", self.tiempos_s)):
            if len(matriz) != tamano or any(len(fila) != tamano for fila in matriz):
                raise ValueError(f"la matriz de {nombre} debe ser de {tamano} x {tamano}")
