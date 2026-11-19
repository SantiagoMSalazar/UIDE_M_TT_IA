"""Utilidades compartidas por las pruebas que necesitan una sesión iniciada."""
from django.contrib.auth.models import User
from rest_framework.test import force_authenticate

from cuentas.dominio.perfiles import Perfil


def autenticar(peticion, perfil: Perfil | None = Perfil.PROVEEDOR, usuario_id: int = 1):
    """Marca la petición de APIRequestFactory como hecha por el usuario dado con sesión y perfil, sin tocar la base de datos."""
    usuario = User(id=usuario_id, username=f"usuario{usuario_id}@educacion.gob.ec")
    usuario.perfil = perfil
    force_authenticate(peticion, user=usuario)
    return peticion
