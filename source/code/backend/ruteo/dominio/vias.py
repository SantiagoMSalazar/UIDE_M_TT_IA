"""Reglas del estado de vías: estado efectivo, recorte urbano y archivo de velocidades por tramo para OSRM."""
import hashlib
from collections.abc import Iterable, Sequence
from math import asin, cos, radians, sin, sqrt

from ruteo.dominio.modelo import Punto

ESTADOS = ("CERRADA", "PARCIALMENTE HABILITADA", "HABILITADA CON RESTRICCIÓN VEHICULAR", "HABILITADA")
REDUCIDOS = ("PARCIALMENTE HABILITADA", "HABILITADA CON RESTRICCIÓN VEHICULAR")
PROVINCIA_IMBABURA = "IMBABURA"

Par = tuple[int, int]
Fila = tuple[int, int, int]
Tramo = tuple[Par, Punto | None, Punto | None]
RADIO_TIERRA_KM = 6371.0


def estado_efectivo(oficial: str | None, forzado: str | None) -> str | None:
    """Devuelve el estado forzado si existe; si no, el oficial."""
    return forzado or oficial


def pares_consecutivos(tramos: Iterable[Sequence[int]]) -> tuple[Par, ...]:
    """Une los nodos OSM consecutivos de cada tramo de la ruta en ambos sentidos, ordenados y sin repetir."""
    return tuple(sorted({
        par for nodos in tramos for a, b in zip(nodos, nodos[1:]) if a != b for par in ((a, b), (b, a))
    }))


def coordenadas_nodos(tramos: Iterable[tuple[Sequence[int], Sequence[Punto]]]) -> dict[int, Punto]:
    """Asocia cada nodo a su coordenada en los tramos; la interior, exacta, gana a la de un extremo, que OSRM pone en el punto de paso ajustado."""
    tramos = [(nodos, puntos) for nodos, puntos in tramos if nodos]
    extremos = {n: p for nodos, puntos in tramos for n, p in ((nodos[0], puntos[0]), (nodos[-1], puntos[-1]))}
    return extremos | {n: p for nodos, puntos in tramos for n, p in zip(nodos[1:-1], puntos[1:-1])}


def distancia_km(a: Punto, b: Punto) -> float:
    """Distancia haversine en kilómetros entre dos puntos."""
    fa, fb = radians(a.latitud), radians(b.latitud)
    h = sin((fb - fa) / 2) ** 2 + cos(fa) * cos(fb) * sin(radians(b.longitud - a.longitud) / 2) ** 2
    return 2 * RADIO_TIERRA_KM * asin(sqrt(h))


def pares_fuera_de_poblados(tramos: Iterable[Tramo], poblados: Sequence[Punto], radio_km: float) -> tuple[Par, ...]:
    """Descarta los pares con sus dos nodos a radio_km o menos de un mismo pueblo; conserva los que no tienen coordenadas."""
    return tuple(par for par, desde, hasta in tramos if not (desde and hasta and any(
        distancia_km(desde, p) <= radio_km and distancia_km(hasta, p) <= radio_km for p in poblados
    )))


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
