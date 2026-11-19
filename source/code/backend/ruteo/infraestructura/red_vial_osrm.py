"""Adaptador que mide la distancia de un punto a la vía más cercana con el servicio nearest de OSRM."""
import httpx

from ruteo.aplicacion.puertos import ErrorFuenteMatriz, FuenteRedVial
from ruteo.dominio.modelo import Punto


class RedVialOsrm(FuenteRedVial):
    def __init__(self, cliente: httpx.Client, perfil: str = "driving") -> None:
        """Recibe el cliente de OSRM y el perfil de transporte."""
        self._cliente = cliente
        self._perfil = perfil

    def distancia_m(self, punto: Punto) -> float:
        """Pide a nearest/v1 el punto de la red más cercano y devuelve su distancia en metros."""
        try:
            respuesta = self._cliente.get(f"/nearest/v1/{self._perfil}/{punto.longitud},{punto.latitud}", params={"number": 1})
            datos = respuesta.json()
        except (httpx.HTTPError, ValueError) as error:
            raise ErrorFuenteMatriz(f"no se pudo consultar la vía más cercana en OSRM: {error}") from error
        if datos.get("code") != "Ok" or not datos.get("waypoints"):
            raise ErrorFuenteMatriz(
                f"OSRM no devolvió la vía más cercana: respondió {respuesta.status_code} con código "
                f"{datos.get('code', 'desconocido')}: {datos.get('message', '')}"
            )
        return float(datos["waypoints"][0]["distance"])
