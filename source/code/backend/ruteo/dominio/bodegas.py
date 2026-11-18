"""Reglas de las bodegas del proveedor: hora de salida, nombre único y ubicación en Imbabura cerca de una vía."""
from dataclasses import dataclass

from ruteo.dominio.modelo import Escenario, Punto

LIMITE_SALIDA_S = Escenario().hora_limite_servicio_s
NOMBRE_REPETIDO = "Ya tienes una bodega con ese nombre."


@dataclass(frozen=True, slots=True)
class Bodega:
    id: int | None
    nombre: str
    ubicacion: Punto
    hora_salida_s: int
    principal: bool = False


@dataclass(frozen=True, slots=True)
class Rectangulo:
    latitud_min: float
    latitud_max: float
    longitud_min: float
    longitud_max: float

    def contiene(self, punto: Punto) -> bool:
        """Indica si el punto cae dentro del rectángulo, bordes incluidos."""
        return self.latitud_min <= punto.latitud <= self.latitud_max and self.longitud_min <= punto.longitud <= self.longitud_max


@dataclass(frozen=True, slots=True)
class Verificacion:
    dentro_imbabura: bool
    distancia_red_m: float
    conectada: bool


class BodegaInvalida(Exception):
    def __init__(self, mensaje: str, campo: str | None = None) -> None:
        """Guarda el mensaje y el campo rechazado, o None si el problema es la ubicación."""
        super().__init__(mensaje)
        self.campo = campo


def verificar(punto: Punto, imbabura: Rectangulo, distancia_red_m: float, maximo_m: float) -> Verificacion:
    """Indica si el punto está en Imbabura y si su distancia a la red vial no pasa del máximo."""
    return Verificacion(imbabura.contiene(punto), distancia_red_m, distancia_red_m <= maximo_m)


def validar_datos(nombre: str, hora_salida_s: int, otros_nombres: set[str]) -> None:
    """Exige salir antes del límite de servicio y un nombre distinto al de las demás bodegas del proveedor."""
    if hora_salida_s >= LIMITE_SALIDA_S:
        raise BodegaInvalida("La hora de salida debe ser anterior a las 16:00.", "hora_salida")
    if nombre in otros_nombres:
        raise BodegaInvalida(NOMBRE_REPETIDO, "nombre")


def validar_ubicacion(verificacion: Verificacion, maximo_m: float) -> None:
    """Exige que la bodega esté en Imbabura y conectada a la red vial."""
    if not verificacion.dentro_imbabura:
        raise BodegaInvalida("La bodega debe estar dentro de Imbabura.")
    if not verificacion.conectada:
        raise BodegaInvalida(f"El punto está a más de {maximo_m:g} m de una vía. Acércalo a una calle.")


def nueva_principal(restantes: tuple[Bodega, ...]) -> Bodega | None:
    """Si quedan bodegas y ninguna es principal, devuelve la más antigua (menor id); si no, None."""
    if not restantes or any(b.principal for b in restantes):
        return None
    return min(restantes, key=lambda b: b.id)
