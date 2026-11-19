"""Autenticación por sesión, permisos por perfil y límite de intentos de la API."""
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import BasePermission
from rest_framework.throttling import SimpleRateThrottle

from cuentas.dominio.perfiles import Perfil
from cuentas.infraestructura.usuarios import perfil_de

SIN_SESION = "Inicia sesión para continuar."
SIN_ACCESO = "Tu perfil no tiene acceso a esta sección."
DEMASIADOS_INTENTOS = "Demasiados intentos. Espera un minuto e inténtalo de nuevo."


class AutenticacionSesion(SessionAuthentication):
    def authenticate_header(self, peticion) -> str:
        """Anuncia el esquema de sesión para que DRF responda 401, y no 403, a quien no tiene sesión."""
        return "Session"


class LimiteInicioSesion(SimpleRateThrottle):
    scope = "inicio_sesion"

    def get_cache_key(self, peticion, vista) -> str:
        """Cuenta los intentos por dirección IP, haya o no sesión: la del socket, o la que anota el último de NUM_PROXIES proxies de confianza."""
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(peticion)}


def perfil_de_peticion(peticion) -> Perfil | None:
    """Devuelve el perfil del usuario de la petición y lo guarda en el usuario para consultarlo una sola vez."""
    usuario = peticion.user
    if not hasattr(usuario, "perfil"):
        usuario.perfil = perfil_de(usuario)
    return usuario.perfil


def con_perfil(*perfiles: Perfil) -> type[BasePermission]:
    """Crea un permiso que exige uno de los perfiles dados: sin sesión responde 401 y con otro perfil 403."""

    class PermisoPerfil(BasePermission):
        message = SIN_ACCESO

        def has_permission(self, peticion, vista) -> bool:
            """Permite el acceso solo a los usuarios con uno de los perfiles indicados."""
            return perfil_de_peticion(peticion) in perfiles

    return PermisoPerfil
