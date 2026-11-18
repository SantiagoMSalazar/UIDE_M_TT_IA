"""Adaptador que obtiene la geometría por calles de una ruta con el servicio route de OSRM."""
from collections.abc import Sequence

import httpx

from ruteo.aplicacion.puertos import ErrorFuenteMatriz, FuenteGeometria, FuenteTrazado, TrazadoRuta
from ruteo.dominio.modelo import Punto


class ErrorRutaOsrm(ErrorFuenteMatriz):
    pass


class FuenteGeometriaOsrm(FuenteGeometria, FuenteTrazado):
    def __init__(self, cliente: httpx.Client, perfil: str = "driving") -> None:
        """Recibe el cliente de OSRM y el perfil de transporte."""
        self._cliente = cliente
        self._perfil = perfil

    def trazar(self, puntos: Sequence[Punto]) -> list[tuple[float, float]]:
        """Pide la ruta en GeoJSON permitiendo dar la vuelta en cada parada, como la matriz, y la voltea a (latitud, longitud)."""
        return list(self._geometria(self._ruta(puntos, {"continue_straight": "false"})))

    def trazar_con_nodos(self, puntos: Sequence[Punto]) -> TrazadoRuta:
        """Pide la ruta con annotations=nodes y devuelve su geometría, los nodos OSM de cada tramo y la distancia."""
        ruta = self._ruta(puntos, {"annotations": "nodes"})
        nodos = tuple(tuple(tramo["annotation"]["nodes"]) for tramo in ruta["legs"])
        return TrazadoRuta(self._geometria(ruta), nodos, float(ruta["distance"]))

    def _ruta(self, puntos: Sequence[Punto], extra: dict) -> dict:
        """Consulta route/v1 con la geometría completa en GeoJSON y devuelve la primera ruta."""
        coordenadas = ";".join(f"{p.longitud},{p.latitud}" for p in puntos)
        try:
            respuesta = self._cliente.get(
                f"/route/v1/{self._perfil}/{coordenadas}", params={"overview": "full", "geometries": "geojson", **extra}
            )
            datos = respuesta.json()
        except (httpx.HTTPError, ValueError) as error:
            raise ErrorRutaOsrm(f"no se pudo consultar la ruta en OSRM: {error}") from error
        if datos.get("code") != "Ok" or not datos.get("routes"):
            raise ErrorRutaOsrm(
                f"OSRM no devolvió la ruta: respondió {respuesta.status_code} con código "
                f"{datos.get('code', 'desconocido')}: {datos.get('message', '')}"
            )
        return datos["routes"][0]

    @staticmethod
    def _geometria(ruta: dict) -> tuple[tuple[float, float], ...]:
        """Voltea cada par GeoJSON [longitud, latitud] de la ruta a (latitud, longitud)."""
        return tuple((latitud, longitud) for longitud, latitud in ruta["geometry"]["coordinates"])
