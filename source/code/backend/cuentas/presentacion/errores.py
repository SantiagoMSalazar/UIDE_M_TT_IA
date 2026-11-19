"""Formato {"detalle": ...} de los errores de la API."""
from rest_framework.exceptions import NotAuthenticated, Throttled
from rest_framework.views import exception_handler

from cuentas.presentacion.seguridad import DEMASIADOS_INTENTOS, SIN_SESION


def manejar_excepcion(excepcion, contexto):
    """Responde los errores de DRF como {"detalle": ...}, con mensajes propios para la falta de sesión y el exceso de intentos."""
    respuesta = exception_handler(excepcion, contexto)
    if respuesta is not None and isinstance(respuesta.data, dict) and "detail" in respuesta.data:
        propios = {NotAuthenticated: SIN_SESION, Throttled: DEMASIADOS_INTENTOS}
        respuesta.data = {"detalle": propios.get(type(excepcion), respuesta.data["detail"])}
    return respuesta
