"""Adaptador que obtiene la geometría por calles de una ruta con el servicio route de OSRM."""
from collections.abc import Sequence

import httpx

from ruteo.aplicacion.puertos import ErrorFuenteMatriz, FuenteGeometria
from ruteo.dominio.modelo import Punto


class ErrorRutaOsrm(ErrorFuenteMatriz):
    pass


class FuenteGeometriaOsrm(FuenteGeometria):
    def __init__(self, cliente: httpx.Client, perfil: str = "driving") -> None:
        """Recibe el cliente de OSRM y el perfil de transporte."""
        self._cliente = cliente
        self._perfil = perfil

    def trazar(self, puntos: Sequence[Punto]) -> list[tuple[float, float]]:
        """Pide la ruta completa en GeoJSON y voltea cada par [longitud, latitud] a (latitud, longitud)."""
        coordenadas = ";".join(f"{p.longitud},{p.latitud}" for p in puntos)
        try:
            respuesta = self._cliente.get(
                f"/route/v1/{self._perfil}/{coordenadas}", params={"overview": "full", "geometries": "geojson"}
            )
            datos = respuesta.json()
        except (httpx.HTTPError, ValueError) as error:
            raise ErrorRutaOsrm(f"no se pudo consultar la ruta en OSRM: {error}") from error
        if datos.get("code") != "Ok" or not datos.get("routes"):
            raise ErrorRutaOsrm(
                f"OSRM no devolvió la ruta: respondió {respuesta.status_code} con código "
                f"{datos.get('code', 'desconocido')}: {datos.get('message', '')}"
            )
        return [(latitud, longitud) for longitud, latitud in datos["routes"][0]["geometry"]["coordinates"]]
