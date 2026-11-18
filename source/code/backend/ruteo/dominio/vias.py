"""Reglas del estado de vías: estado efectivo y archivo de velocidades por tramo para OSRM."""
import hashlib
from collections.abc import Iterable, Sequence

ESTADOS = ("CERRADA", "PARCIALMENTE HABILITADA", "HABILITADA CON RESTRICCIÓN VEHICULAR", "HABILITADA")
REDUCIDOS = ("PARCIALMENTE HABILITADA", "HABILITADA CON RESTRICCIÓN VEHICULAR")

Par = tuple[int, int]
Fila = tuple[int, int, int]


def estado_efectivo(oficial: str | None, forzado: str | None) -> str | None:
    """Devuelve el estado forzado si existe; si no, el oficial."""
    return forzado or oficial


def pares_consecutivos(tramos: Iterable[Sequence[int]]) -> tuple[Par, ...]:
    """Une los nodos OSM consecutivos de cada tramo de la ruta en ambos sentidos, ordenados y sin repetir."""
    return tuple(sorted({
        par for nodos in tramos for a, b in zip(nodos, nodos[1:]) if a != b for par in ((a, b), (b, a))
    }))


def filas_velocidades(corredores: Iterable[tuple[str | None, Iterable[Par]]], velocidad_parcial_kmh: int) -> tuple[Fila, ...]:
    """Convierte los pares de cada corredor según su estado efectivo en filas (desde, hasta, km/h), la menor por par."""
    velocidades: dict[Par, int] = {}
    for estado, pares in corredores:
        velocidad = 0 if estado == "CERRADA" else velocidad_parcial_kmh if estado in REDUCIDOS else None
        if velocidad is None:
            continue
        for par in pares:
            velocidades[par] = min(velocidad, velocidades.get(par, velocidad))
    return tuple((a, b, v) for (a, b), v in sorted(velocidades.items()))


def csv_velocidades(filas: Iterable[Fila]) -> str:
    """Devuelve el archivo de velocidades de osrm-customize: una línea desde,hasta,km/h por fila."""
    return "".join(f"{a},{b},{v}\n" for a, b, v in filas)


def version_velocidades(filas: Iterable[Fila]) -> str:
    """Devuelve el SHA-256 del CSV de filas, que identifica la versión de las velocidades; vacía si no hay filas (velocidades base)."""
    texto = csv_velocidades(filas)
    return hashlib.sha256(texto.encode()).hexdigest() if texto else ""
