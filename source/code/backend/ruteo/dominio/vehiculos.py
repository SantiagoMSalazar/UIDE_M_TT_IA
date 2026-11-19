"""Reglas de los vehículos de la flota del proveedor: datos válidos y nombre y placa únicos por proveedor."""
import re
from dataclasses import dataclass, replace

TIPOS = ("Camión", "Furgón", "Camioneta")
CAPACIDAD_MINIMA_KITS, CAPACIDAD_MAXIMA_KITS = 500, 50000
FORMATO_PLACA = re.compile(r"[A-Z]{3}-[0-9]{3,4}")
NOMBRE_REPETIDO = "Ya tienes un vehículo con ese nombre."
PLACA_REPETIDA = "Ya tienes un vehículo con esa placa."


@dataclass(frozen=True, slots=True)
class Vehiculo:
    id: int | None
    nombre: str
    tipo: str
    placa: str
    conductor: str
    capacidad_kits: int
    disponible: bool = True


class VehiculoInvalido(Exception):
    def __init__(self, errores: dict[str, str]) -> None:
        """Guarda el mensaje de cada campo rechazado."""
        super().__init__(" ".join(errores.values()))
        self.errores = errores


def validar(vehiculo: Vehiculo, otros: tuple[Vehiculo, ...]) -> Vehiculo:
    """Devuelve el vehículo con la placa en mayúsculas si cumple las reglas frente a los demás del proveedor; si no, lanza VehiculoInvalido con el error de cada campo."""
    v = replace(vehiculo, placa=vehiculo.placa.upper())
    errores = {campo: mensaje for campo, mensaje in (
        ("nombre", "El nombre debe tener entre 1 y 40 caracteres." if not 1 <= len(v.nombre) <= 40
         else NOMBRE_REPETIDO if v.nombre in {o.nombre for o in otros} else None),
        ("tipo", None if v.tipo in TIPOS else "El tipo debe ser Camión, Furgón o Camioneta."),
        ("placa", "La placa debe tener el formato ABC-1234 o ABC-123." if not FORMATO_PLACA.fullmatch(v.placa)
         else PLACA_REPETIDA if v.placa in {o.placa for o in otros} else None),
        ("conductor", None if 1 <= len(v.conductor) <= 80 else "El conductor debe tener entre 1 y 80 caracteres."),
        ("capacidad_kits", None if CAPACIDAD_MINIMA_KITS <= v.capacidad_kits <= CAPACIDAD_MAXIMA_KITS
         else f"La capacidad debe estar entre {CAPACIDAD_MINIMA_KITS} y {CAPACIDAD_MAXIMA_KITS} kits."),
    ) if mensaje is not None}
    if errores:
        raise VehiculoInvalido(errores)
    return v
