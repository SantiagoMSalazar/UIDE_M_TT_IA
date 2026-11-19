"""Configuración compartida de las pruebas."""
import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def limpiar_cache():
    """Vacía la caché, donde se cuentan los intentos de inicio de sesión, antes de cada prueba."""
    cache.clear()
