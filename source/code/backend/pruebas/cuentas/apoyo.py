"""Utilidades compartidas por las pruebas que necesitan una sesión iniciada."""
from django.contrib.auth.models import User
from rest_framework.test import force_authenticate


def autenticar(peticion):
    """Marca la petición de APIRequestFactory como hecha por un usuario con sesión, sin tocar la base de datos."""
    force_authenticate(peticion, user=User(username="prueba@educacion.gob.ec"))
    return peticion
