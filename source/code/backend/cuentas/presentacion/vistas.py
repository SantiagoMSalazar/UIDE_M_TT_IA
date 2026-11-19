"""Endpoint HTTP de la sesión del usuario."""
from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from rest_framework import serializers, status
from rest_framework.exceptions import NotAuthenticated
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from cuentas.infraestructura.usuarios import perfil_de
from cuentas.presentacion.seguridad import AutenticacionSesion, LimiteInicioSesion

CREDENCIALES_INCORRECTAS = "Correo, RUC o contraseña incorrectos."


class SerializadorInicioSesion(serializers.Serializer):
    identificador = serializers.CharField()
    contrasena = serializers.CharField(trim_whitespace=False)
    recordar = serializers.BooleanField(default=False)


def serializar_usuario(usuario) -> dict:
    """Convierte el usuario de la sesión en su identificador, nombre y rol."""
    return {"identificador": usuario.get_username(), "nombre": usuario.first_name, "rol": perfil_de(usuario)}


class VistaSesion(APIView):
    permission_classes = [AllowAny]

    def get_throttles(self) -> list:
        """Limita solo los intentos de inicio de sesión."""
        return [LimiteInicioSesion()] if self.request.method == "POST" else []

    def get(self, peticion: Request) -> Response:
        """Devuelve el usuario de la sesión o 401; en ambos casos deja la cookie csrftoken."""
        get_token(peticion)
        if not peticion.user.is_authenticated:
            raise NotAuthenticated()
        return Response(serializar_usuario(peticion.user))

    def post(self, peticion: Request) -> Response:
        """Inicia sesión por 14 días o hasta cerrar el navegador; 400 por campo o con credenciales inválidas y 403 sin CSRF."""
        AutenticacionSesion().enforce_csrf(peticion)
        serializador = SerializadorInicioSesion(data=peticion.data)
        if not serializador.is_valid():
            return Response(serializador.errors, status=status.HTTP_400_BAD_REQUEST)
        datos = serializador.validated_data
        usuario = authenticate(peticion, username=datos["identificador"], password=datos["contrasena"])
        if usuario is None:
            return Response({"detalle": CREDENCIALES_INCORRECTAS}, status=status.HTTP_400_BAD_REQUEST)
        login(peticion, usuario)
        peticion.session.set_expiry(None if datos["recordar"] else 0)
        return Response(serializar_usuario(usuario))

    def delete(self, peticion: Request) -> Response:
        """Cierra la sesión y la borra del servidor; 204 aunque no hubiera sesión y 403 sin CSRF."""
        AutenticacionSesion().enforce_csrf(peticion)
        logout(peticion)
        return Response(status=status.HTTP_204_NO_CONTENT)
