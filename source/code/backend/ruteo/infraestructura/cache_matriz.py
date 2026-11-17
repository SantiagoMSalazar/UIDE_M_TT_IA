"""Caché de matrices de OSRM sobre las funciones almacenadas de PostgreSQL."""
import json
from collections.abc import Sequence

from django.db import connections

from ruteo.dominio.modelo import Punto

Matrices = tuple[list[list[float]], list[list[float]]]


class CacheMatrizPostgres:
    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a usar."""
        self._alias = alias

    def buscar(self, clave: str) -> Matrices | None:
        """Devuelve las matrices guardadas bajo la clave o None si no existen."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute("SELECT distancias_m, tiempos_s FROM fn_buscar_matriz_osrm(%s)", [clave])
            fila = cursor.fetchone()
        return (json.loads(fila[0]), json.loads(fila[1])) if fila else None

    def guardar(self, clave: str, perfil: str, puntos: Sequence[Punto], distancias_m, tiempos_s) -> None:
        """Guarda las matrices y los puntos que las originaron."""
        coordenadas = [[p.latitud, p.longitud] for p in puntos]
        with connections[self._alias].cursor() as cursor:
            cursor.execute(
                "SELECT fn_guardar_matriz_osrm(%s, %s, %s::jsonb, %s::jsonb, %s::jsonb)",
                [clave, perfil, json.dumps(coordenadas), json.dumps(distancias_m), json.dumps(tiempos_s)],
            )
