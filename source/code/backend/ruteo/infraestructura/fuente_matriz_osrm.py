"""Adaptador que obtiene la matriz de distancias y tiempos del servicio table de OSRM."""
import hashlib
from collections.abc import Sequence

import httpx

from ruteo.aplicacion.puertos import ErrorFuenteMatriz, FuenteMatriz
from ruteo.dominio.modelo import Punto
from ruteo.infraestructura.cache_matriz import CacheMatrizPostgres, Matrices


class ErrorMatrizOsrm(ErrorFuenteMatriz):
    pass


class FuenteMatrizOsrm(FuenteMatriz):
    def __init__(
        self, cliente: httpx.Client, cache: CacheMatrizPostgres, perfil: str = "driving", max_puntos: int = 500
    ) -> None:
        """Recibe el cliente de OSRM, el caché, el perfil y el límite --max-table-size del servidor."""
        self._cliente = cliente
        self._cache = cache
        self._perfil = perfil
        self._max_puntos = max_puntos

    def obtener(self, puntos: Sequence[Punto], version: str = "") -> Matrices:
        """Devuelve las matrices del caché por puntos y versión de velocidades o, si no están, las pide a OSRM y las guarda."""
        if len(puntos) > self._max_puntos:
            raise ErrorMatrizOsrm(
                f"OSRM admite como máximo {self._max_puntos} puntos por tabla y se pidieron {len(puntos)}"
            )
        coordenadas = ";".join(f"{p.longitud},{p.latitud}" for p in puntos)
        clave = hashlib.sha256(f"{self._perfil}/{coordenadas}{version and '/' + version}".encode()).hexdigest()
        guardadas = self._cache.buscar(clave)
        if guardadas is not None:
            return guardadas
        distancias, tiempos = self._consultar(coordenadas)
        self._cache.guardar(clave, self._perfil, puntos, distancias, tiempos)
        return distancias, tiempos

    def _consultar(self, coordenadas: str) -> Matrices:
        """Pide la tabla a OSRM, falla si hay pares sin ruta indicando los puntos inaccesibles y recorta a cero los negativos."""
        respuesta = self._cliente.get(
            f"/table/v1/{self._perfil}/{coordenadas}", params={"annotations": "distance,duration"}
        )
        datos = self._leer_json(respuesta)
        if respuesta.status_code != 200 or datos.get("code") != "Ok":
            raise ErrorMatrizOsrm(
                f"OSRM respondió {respuesta.status_code} con código {datos.get('code', 'desconocido')}: "
                f"{datos.get('message', '')}"
            )
        distancias, tiempos = datos["distances"], datos["durations"]
        sin_ruta = [
            (i, j)
            for i, fila in enumerate(distancias)
            for j, valor in enumerate(fila)
            if valor is None or tiempos[i][j] is None
        ]
        if sin_ruta:
            raise ErrorMatrizOsrm(
                f"OSRM no encontró ruta en {len(sin_ruta)} pares de puntos; el primero es {sin_ruta[0][0]} -> {sin_ruta[0][1]}",
                tuple(sorted({j for i, j in sin_ruta if i == 0} | {i for i, j in sin_ruta if j == 0})),
            )
        return (
            [[max(0.0, float(v)) for v in fila] for fila in distancias],
            [[max(0.0, float(v)) for v in fila] for fila in tiempos],
        )

    @staticmethod
    def _leer_json(respuesta: httpx.Response) -> dict:
        """Devuelve el cuerpo JSON de OSRM o un diccionario vacío si no lo es."""
        try:
            datos = respuesta.json()
        except ValueError:
            return {}
        return datos if isinstance(datos, dict) else {}
