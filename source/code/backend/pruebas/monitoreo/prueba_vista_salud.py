"""Pruebas del endpoint GET /api/salud/."""
from django.urls import resolve
from rest_framework.test import APIRequestFactory

from monitoreo.aplicacion.consultar_salud import ConsultarSalud
from monitoreo.aplicacion.puertos import VerificadorComponente
from monitoreo.dominio.reporte import ReporteComponente
from monitoreo.presentacion.vistas import VistaSalud


class VerificadorFijo(VerificadorComponente):
    def __init__(self, reporte: ReporteComponente) -> None:
        """Guarda el reporte que devolverá."""
        self.nombre = reporte.nombre
        self._reporte = reporte

    def verificar(self) -> ReporteComponente:
        """Devuelve el reporte fijo."""
        return self._reporte


def consultar(*reportes: ReporteComponente):
    """Invoca la vista con verificadores fijos y devuelve la respuesta."""
    vista = VistaSalud.as_view(fabrica_caso_uso=lambda: ConsultarSalud([VerificadorFijo(r) for r in reportes]))
    return vista(APIRequestFactory().get("/api/salud/"))


def prueba_la_ruta_api_salud_apunta_a_la_vista() -> None:
    """La URL pública del endpoint resuelve a VistaSalud."""
    assert resolve("/api/salud/").func.view_class is VistaSalud


def prueba_responde_200_cuando_todo_esta_disponible() -> None:
    """Con todos los componentes disponibles responde 200 y su detalle."""
    respuesta = consultar(
        ReporteComponente.disponible("base_datos", "PostgreSQL 17"), ReporteComponente.disponible("osrm", "Ok")
    )

    assert respuesta.status_code == 200
    assert respuesta.data == {
        "estado": "disponible",
        "componentes": [
            {"nombre": "base_datos", "estado": "disponible", "detalle": "PostgreSQL 17"},
            {"nombre": "osrm", "estado": "disponible", "detalle": "Ok"},
        ],
    }


def prueba_responde_503_cuando_un_componente_no_esta_disponible() -> None:
    """Si un componente falla responde 503 y lo identifica."""
    respuesta = consultar(
        ReporteComponente.disponible("base_datos", "PostgreSQL 17"),
        ReporteComponente.no_disponible("osrm", "ConnectError: conexión rechazada"),
    )

    assert respuesta.status_code == 503
    assert respuesta.data["estado"] == "no_disponible"
    assert respuesta.data["componentes"][1] == {
        "nombre": "osrm",
        "estado": "no_disponible",
        "detalle": "ConnectError: conexión rechazada",
    }
