"""Configuración usada por las pruebas automatizadas."""
from os import environ

environ.setdefault("DJANGO_SECRET_KEY", "clave-exclusiva-de-pruebas")

from configuracion.settings import *  # noqa: E402,F403
