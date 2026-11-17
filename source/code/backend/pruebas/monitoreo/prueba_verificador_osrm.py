"""Pruebas del adaptador que verifica OSRM."""
import httpx

from monitoreo.dominio.reporte import EstadoComponente
from monitoreo.infraestructura.verificador_osrm import VerificadorOsrm


def crear_verificador(manejador) -> VerificadorOsrm:
    """Crea el verificador con un transporte HTTP simulado."""
    cliente = httpx.Client(base_url="http://osrm:5000", transport=httpx.MockTransport(manejador))
    return VerificadorOsrm(cliente)


def prueba_osrm_disponible_cuando_responde_ok() -> None:
    """Una respuesta Ok del servicio nearest marca OSRM como disponible."""
    rutas_consultadas = []

    def manejador(peticion: httpx.Request) -> httpx.Response:
        """Registra la ruta pedida y responde como OSRM."""
        rutas_consultadas.append(peticion.url.path)
        return httpx.Response(200, json={"code": "Ok", "waypoints": []})

    reporte = crear_verificador(manejador).verificar()

    assert reporte.nombre == "osrm"
    assert reporte.estado is EstadoComponente.DISPONIBLE
    assert rutas_consultadas == ["/nearest/v1/driving/-78.1223,0.3517"]


def prueba_osrm_no_disponible_cuando_el_codigo_no_es_ok() -> None:
    """Un código distinto de Ok indica que OSRM no tiene datos útiles."""
    reporte = crear_verificador(lambda peticion: httpx.Response(400, json={"code": "NoSegment"})).verificar()

    assert reporte.estado is EstadoComponente.NO_DISPONIBLE
    assert reporte.detalle == "OSRM respondió 400 con código NoSegment"


def prueba_osrm_no_disponible_cuando_la_respuesta_no_es_json() -> None:
    """Una respuesta que no es JSON se reporta sin lanzar errores."""
    reporte = crear_verificador(lambda peticion: httpx.Response(502, text="Bad Gateway")).verificar()

    assert reporte.estado is EstadoComponente.NO_DISPONIBLE
    assert reporte.detalle == "OSRM respondió 502 con código desconocido"


def prueba_osrm_no_disponible_cuando_no_hay_conexion() -> None:
    """Un error de red se convierte en un componente no disponible."""

    def manejador(peticion: httpx.Request) -> httpx.Response:
        """Simula que el servidor de OSRM no acepta conexiones."""
        raise httpx.ConnectError("conexión rechazada", request=peticion)

    reporte = crear_verificador(manejador).verificar()

    assert reporte.estado is EstadoComponente.NO_DISPONIBLE
    assert reporte.detalle == "ConnectError: conexión rechazada"
