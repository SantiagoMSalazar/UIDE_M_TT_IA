"""Pruebas de integración de /api/cuentas/sesion/ con la sesión de Django sobre PostgreSQL."""
import pytest
from django.contrib.auth.models import User
from django.contrib.sessions.backends.db import SessionStore
from rest_framework.test import APIClient

from cuentas.dominio.perfiles import Perfil
from cuentas.infraestructura.usuarios import crear_usuario

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]

RUTA = "/api/cuentas/sesion/"
CONTRASENA = "Bodega-Ibarra-2026"
PROVEEDOR = {"identificador": "1790012345001", "nombre": "Alimentos del Norte", "rol": "proveedor"}
INCORRECTAS = {"detalle": "Correo, RUC o contraseña incorrectos."}
SIN_SESION = {"detalle": "Inicia sesión para continuar."}


@pytest.fixture(autouse=True)
def proveedor() -> None:
    """Registra un proveedor activo."""
    crear_usuario("1790012345001", "Alimentos del Norte", Perfil.PROVEEDOR, CONTRASENA)


def ingresar(cliente: APIClient, recordar: bool = False, contrasena: str = CONTRASENA):
    """Inicia sesión del proveedor con el cliente dado."""
    cuerpo = {"identificador": "1790012345001", "contrasena": contrasena, "recordar": recordar}
    return cliente.post(RUTA, cuerpo, format="json")


def prueba_get_sin_sesion_responde_401_y_deja_la_cookie_csrf() -> None:
    """Sin sesión responde 401 con el detalle exacto y entrega la cookie csrftoken."""
    respuesta = APIClient().get(RUTA)

    assert respuesta.status_code == 401
    assert respuesta.json() == SIN_SESION
    assert respuesta.cookies["csrftoken"].value


def prueba_post_valido_responde_200_y_get_devuelve_el_usuario() -> None:
    """Con credenciales válidas responde 200 con el usuario y la sesión queda abierta."""
    cliente = APIClient()

    respuesta = ingresar(cliente)
    consulta = cliente.get(RUTA)

    assert respuesta.status_code == 200
    assert respuesta.json() == PROVEEDOR
    assert respuesta.cookies["sessionid"]["httponly"] is True
    assert consulta.status_code == 200
    assert consulta.json() == PROVEEDOR
    assert consulta.cookies["csrftoken"].value


def prueba_recordar_mantiene_la_sesion_14_dias() -> None:
    """Con recordar verdadero la cookie de sesión dura 14 días."""
    respuesta = ingresar(APIClient(), recordar=True)

    assert respuesta.cookies["sessionid"]["max-age"] == 14 * 24 * 60 * 60


def prueba_sin_recordar_la_sesion_vence_al_cerrar_el_navegador() -> None:
    """Con recordar falso la cookie de sesión no tiene vencimiento: dura hasta cerrar el navegador."""
    cliente = APIClient()

    respuesta = ingresar(cliente, recordar=False)

    assert respuesta.cookies["sessionid"]["max-age"] == ""
    assert respuesta.cookies["sessionid"]["expires"] == ""
    assert cliente.session.get_expire_at_browser_close() is True


def prueba_credenciales_invalidas_responden_400_sin_abrir_sesion() -> None:
    """Una contraseña incorrecta o un identificador desconocido responde 400 con el detalle exacto."""
    cliente = APIClient()

    erronea = ingresar(cliente, contrasena="otra-contrasena")
    desconocido = cliente.post(RUTA, {"identificador": "nadie", "contrasena": CONTRASENA}, format="json")

    assert (erronea.status_code, erronea.json()) == (400, INCORRECTAS)
    assert (desconocido.status_code, desconocido.json()) == (400, INCORRECTAS)
    assert cliente.get(RUTA).status_code == 401


def prueba_usuario_inactivo_responde_400() -> None:
    """Un usuario desactivado no puede iniciar sesión aunque su contraseña sea correcta."""
    User.objects.filter(username="1790012345001").update(is_active=False)

    respuesta = ingresar(APIClient())

    assert (respuesta.status_code, respuesta.json()) == (400, INCORRECTAS)


def prueba_post_sin_csrf_responde_403_y_con_csrf_200() -> None:
    """Con la verificación CSRF activa, el POST sin token responde 403 y con el token de la cookie responde 200."""
    cliente = APIClient(enforce_csrf_checks=True)
    token = cliente.get(RUTA).cookies["csrftoken"].value

    sin_token = ingresar(cliente)
    con_token = cliente.post(
        RUTA, {"identificador": "1790012345001", "contrasena": CONTRASENA}, format="json", HTTP_X_CSRFTOKEN=token
    )

    assert sin_token.status_code == 403
    assert set(sin_token.json()) == {"detalle"}
    assert con_token.status_code == 200


def prueba_mas_de_10_intentos_por_minuto_responde_429() -> None:
    """Desde la misma IP, el undécimo intento en un minuto responde 429."""
    cliente = APIClient()

    codigos = [ingresar(cliente, contrasena="mala").status_code for _ in range(10)]
    bloqueado = ingresar(cliente)
    otra_ip = APIClient(REMOTE_ADDR="10.0.0.9")

    assert codigos == [400] * 10
    assert bloqueado.status_code == 429
    assert set(bloqueado.json()) == {"detalle"}
    assert ingresar(otra_ip).status_code == 200


def prueba_cambiar_x_forwarded_for_no_evade_el_limite_de_intentos() -> None:
    """La IP del límite es la del socket: un X-Forwarded-For distinto en cada intento no reinicia la cuenta."""
    cliente = APIClient()
    cuerpo = {"identificador": "1790012345001", "contrasena": "mala"}

    codigos = [
        cliente.post(RUTA, cuerpo, format="json", HTTP_X_FORWARDED_FOR=f"203.0.113.{i}").status_code for i in range(11)
    ]

    assert codigos == [400] * 10 + [429]


def prueba_iniciar_sesion_no_reutiliza_una_cookie_de_sesion_plantada() -> None:
    """Una cookie sessionid fijada antes de ingresar se reemplaza por otra y la plantada no abre sesión."""
    plantada = SessionStore()
    plantada.create()
    cliente = APIClient()
    cliente.cookies["sessionid"] = plantada.session_key

    respuesta = ingresar(cliente)
    atacante = APIClient()
    atacante.cookies["sessionid"] = plantada.session_key

    assert respuesta.status_code == 200
    assert respuesta.cookies["sessionid"].value not in ("", plantada.session_key)
    assert atacante.get(RUTA).status_code == 401


def prueba_delete_responde_204_e_invalida_la_sesion() -> None:
    """Cerrar sesión responde 204 y la cookie anterior deja de valer."""
    cliente = APIClient()
    ingresar(cliente, recordar=True)
    cookie = cliente.cookies["sessionid"].value

    respuesta = cliente.delete(RUTA)
    reutilizada = APIClient()
    reutilizada.cookies["sessionid"] = cookie

    assert respuesta.status_code == 204
    assert reutilizada.get(RUTA).status_code == 401
    assert reutilizada.get("/api/ruteo/vias/").json() == SIN_SESION


def prueba_especialista_ti_informa_su_rol() -> None:
    """El rol de la respuesta es el perfil con que se creó el usuario."""
    crear_usuario("ti@educacion.gob.ec", "Ana Pérez", Perfil.ESPECIALISTA_TI, CONTRASENA)

    respuesta = APIClient().post(RUTA, {"identificador": "ti@educacion.gob.ec", "contrasena": CONTRASENA}, format="json")

    assert respuesta.json() == {"identificador": "ti@educacion.gob.ec", "nombre": "Ana Pérez", "rol": "especialista_ti"}
