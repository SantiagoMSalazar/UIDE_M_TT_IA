"""Pruebas de la protección de /api/ruteo/ y de /api/salud/ sin sesión."""
import pytest
from rest_framework.test import APIClient

from monitoreo.aplicacion.consultar_salud import ConsultarSalud
from monitoreo.presentacion.vistas import VistaSalud

SIN_SESION = {"detalle": "Inicia sesión para continuar."}


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [
        ("post", "/api/ruteo/ejecuciones/"),
        ("get", "/api/ruteo/ejecuciones/1/"),
        ("get", "/api/ruteo/ejecuciones/1/geometrias/"),
        ("get", "/api/ruteo/vias/"),
        ("put", "/api/ruteo/vias/id-a/forzado/"),
        ("delete", "/api/ruteo/vias/id-a/forzado/"),
    ],
)
def prueba_ruteo_sin_sesion_responde_401(metodo: str, ruta: str) -> None:
    """Cada endpoint de ruteo rechaza la petición sin sesión con 401 y el detalle exacto."""
    respuesta = getattr(APIClient(), metodo)(ruta, {}, format="json")

    assert respuesta.status_code == 401
    assert respuesta.json() == SIN_SESION


def prueba_salud_sigue_publica(monkeypatch) -> None:
    """GET /api/salud/ responde 200 sin sesión."""
    monkeypatch.setattr(VistaSalud, "fabrica_caso_uso", staticmethod(lambda: ConsultarSalud([])))

    respuesta = APIClient().get("/api/salud/")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "disponible", "componentes": []}


def prueba_post_sesion_sin_campos_responde_400_por_campo() -> None:
    """Sin identificador ni contraseña responde 400 con un error por cada campo."""
    respuesta = APIClient().post("/api/cuentas/sesion/", {}, format="json")

    assert respuesta.status_code == 400
    assert set(respuesta.json()) == {"identificador", "contrasena"}
