"""Adaptador que verifica el servicio de ruteo OSRM."""
import httpx

from monitoreo.aplicacion.puertos import VerificadorComponente
from monitoreo.dominio.reporte import ReporteComponente

LONGITUD_REFERENCIA = -78.1223
LATITUD_REFERENCIA = 0.3517


class VerificadorOsrm(VerificadorComponente):
    nombre = "osrm"

    def __init__(self, cliente: httpx.Client) -> None:
        """Recibe el cliente HTTP apuntado al servidor de OSRM."""
        self._cliente = cliente

    def verificar(self) -> ReporteComponente:
        """Busca la vía más cercana a Ibarra para confirmar que OSRM tiene el mapa."""
        try:
            respuesta = self._cliente.get(f"/nearest/v1/driving/{LONGITUD_REFERENCIA},{LATITUD_REFERENCIA}")
        except httpx.HTTPError as error:
            return ReporteComponente.no_disponible(self.nombre, f"{type(error).__name__}: {error}")
        codigo = self._leer_codigo(respuesta)
        if respuesta.status_code != 200 or codigo != "Ok":
            return ReporteComponente.no_disponible(
                self.nombre, f"OSRM respondió {respuesta.status_code} con código {codigo}"
            )
        return ReporteComponente.disponible(self.nombre, "Red vial de Ecuador cargada")

    @staticmethod
    def _leer_codigo(respuesta: httpx.Response) -> str:
        """Extrae el campo code de OSRM o devuelve 'desconocido'."""
        try:
            datos = respuesta.json()
        except ValueError:
            return "desconocido"
        return str(datos.get("code", "desconocido")) if isinstance(datos, dict) else "desconocido"
