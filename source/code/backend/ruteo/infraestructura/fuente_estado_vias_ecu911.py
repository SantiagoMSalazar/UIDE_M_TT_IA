"""Adaptador que lee el estado oficial de las vías del servicio web del ECU 911."""
import httpx

from ruteo.aplicacion.puertos import ErrorFuenteVias, EstadoOficialVia, FuenteEstadoVias


class FuenteEstadoViasEcu911(FuenteEstadoVias):
    def __init__(self, cliente: httpx.Client, provincia: str = "IMBABURA") -> None:
        """Recibe el cliente HTTP hacia ecu911.gob.ec y la provincia a conservar."""
        self._cliente = cliente
        self._provincia = provincia

    def consultar(self) -> tuple[EstadoOficialVia, ...]:
        """Pide las vías activas y devuelve id, descripción, EstadoActual.nombre y observaciones de las de la provincia."""
        prefijo = "no se pudo consultar el estado de vías del ECU 911: "
        try:
            respuesta = self._cliente.get("/Services/WSVias/ViasWeb.php", params={"estado": "A", "limit": 1000, "start": 0})
        except httpx.HTTPError as error:
            raise ErrorFuenteVias(f"{prefijo}{error}") from error
        if respuesta.status_code != 200:
            raise ErrorFuenteVias(f"{prefijo}respondió {respuesta.status_code}")
        try:
            return tuple(
                EstadoOficialVia(via["id"], via["descripcion"].strip(), via["EstadoActual"]["nombre"].strip(), (via["observaciones"] or "").strip())
                for via in respuesta.json()["data"]
                if via["Provincia"]["descripcion"].strip().upper() == self._provincia
            )
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise ErrorFuenteVias(f"{prefijo}respuesta inválida ({error!r})") from error
