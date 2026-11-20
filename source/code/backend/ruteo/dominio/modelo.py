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
    demanda: int = 0

    def __post_init__(self) -> None:
        """Valida que la demanda en kits no sea negativa."""
        if self.demanda < 0:
            raise ValueError("demanda debe ser al menos 0")


@dataclass(frozen=True, slots=True)
class Escenario:
    vehiculos: int = 3
    dias_habiles: int = 10
    capacidad_camion: int = 15000
    tiempo_servicio_s: int = 20 * 60
    hora_salida_s: int = 7 * 3600
    hora_inicio_visita_s: int = 7 * 3600 + 30 * 60
    hora_limite_servicio_s: int = 16 * 3600
    capacidades: tuple[int, ...] | None = None
    velocidad_segura_kmh: int = 60
    margen_contratiempos_pct: int = 15

    def __post_init__(self) -> None:
        """Valida vehículos, días y capacidades; sin capacidades la flota son K camiones de `capacidad_camion`, y con ellas debe haber una por vehículo y `capacidad_camion` pasa a ser la mayor."""
        for campo in ("vehiculos", "dias_habiles", "capacidad_camion"):
            if getattr(self, campo) < 1:
                raise ValueError(f"{campo} debe ser al menos 1")
        if self.capacidades is None:
            object.__setattr__(self, "capacidades", (self.capacidad_camion,) * self.vehiculos)
            return
        capacidades = tuple(self.capacidades)
        if not capacidades:
            raise ValueError("capacidades debe tener al menos un vehículo")
        if min(capacidades) < 1:
            raise ValueError("cada capacidad debe ser al menos 1")
        if len(capacidades) != self.vehiculos:
            raise ValueError(f"vehiculos debe ser {len(capacidades)}, uno por capacidad")
        object.__setattr__(self, "capacidades", capacidades)
        object.__setattr__(self, "capacidad_camion", max(capacidades))

    @property
    def max_rutas(self) -> int:
        """Rutas disponibles en el horizonte: una por vehículo y día hábil."""
        return self.vehiculos * self.dias_habiles

    def capacidad_turno(self, turno: int) -> int:
        """Capacidad del turno en el orden fijo día 1 vehículos 1..K, día 2 vehículos 1..K, y así en ciclo."""
        return self.capacidades[turno % self.vehiculos]


@dataclass(frozen=True, slots=True)
class Instancia:
    deposito: Punto
    escuelas: tuple[Escuela, ...]
    distancias_m: Matriz
    tiempos_s: Matriz
    escenario: Escenario
    kits: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        """Toma por defecto los kits de la demanda de cada escuela y valida kits y matrices del depósito (nodo 0) y las escuelas (1..n)."""
        if not self.kits and self.escuelas:
            object.__setattr__(self, "kits", tuple(escuela.demanda for escuela in self.escuelas))
        if len(self.kits) != len(self.escuelas):
            raise ValueError(f"kits debe tener {len(self.escuelas)} valores, uno por escuela")
        tamano = len(self.escuelas) + 1
        for nombre, matriz in (("distancias", self.distancias_m), ("tiempos", self.tiempos_s)):
            if len(matriz) != tamano or any(len(fila) != tamano for fila in matriz):
                raise ValueError(f"la matriz de {nombre} debe ser de {tamano} x {tamano}")
