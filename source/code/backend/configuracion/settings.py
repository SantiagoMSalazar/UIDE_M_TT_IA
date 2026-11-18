"""Configuración de Django leída desde variables de entorno."""
from os import environ
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

CLAVE_SOLO_DESARROLLO = "solo-para-desarrollo-local-no-usar-en-produccion"


def leer_booleano(nombre: str, por_defecto: str) -> bool:
    """Interpreta una variable de entorno como verdadero o falso."""
    return environ.get(nombre, por_defecto).strip().lower() in {"1", "true", "si", "sí"}


def leer_lista(nombre: str, por_defecto: str) -> list[str]:
    """Convierte una variable de entorno separada por comas en una lista."""
    return [valor.strip() for valor in environ.get(nombre, por_defecto).split(",") if valor.strip()]


DIRECTORIO_BASE = Path(__file__).resolve().parent.parent

DEBUG = leer_booleano("DJANGO_DEBUG", "false")
SECRET_KEY = environ.get("DJANGO_SECRET_KEY", CLAVE_SOLO_DESARROLLO)
if not DEBUG and SECRET_KEY == CLAVE_SOLO_DESARROLLO:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY es obligatoria cuando DJANGO_DEBUG es falso.")

ALLOWED_HOSTS = leer_lista("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "monitoreo",
    "ruteo",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "configuracion.urls"
WSGI_APPLICATION = "configuracion.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": environ.get("POSTGRES_DB", "pae_ruteo"),
        "USER": environ.get("POSTGRES_USER", "pae_ruteo"),
        "PASSWORD": environ.get("POSTGRES_PASSWORD", "pae_ruteo_local"),
        "HOST": environ.get("POSTGRES_HOST", "localhost"),
        "PORT": environ.get("POSTGRES_PORT", "5432"),
        "OPTIONS": {"connect_timeout": 3},
    }
}

LANGUAGE_CODE = "es-ec"
TIME_ZONE = "America/Guayaquil"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "UNAUTHENTICATED_USER": None,
}

OSRM_URL = environ.get("OSRM_URL", "http://localhost:5000")
OSRM_TIEMPO_ESPERA_SEGUNDOS = float(environ.get("OSRM_TIEMPO_ESPERA_SEGUNDOS", "3"))
OSRM_TIEMPO_ESPERA_TABLA_SEGUNDOS = float(environ.get("OSRM_TIEMPO_ESPERA_TABLA_SEGUNDOS", "60"))
OSRM_MAX_PUNTOS_TABLA = int(environ.get("OSRM_MAX_PUNTOS_TABLA", "500"))
RUTEO_DEPOSITO_LATITUD = float(environ.get("RUTEO_DEPOSITO_LATITUD", "0.3517"))
RUTEO_DEPOSITO_LONGITUD = float(environ.get("RUTEO_DEPOSITO_LONGITUD", "-78.1222"))
ORTOOLS_LIMITE_SEGUNDOS = int(environ.get("ORTOOLS_LIMITE_SEGUNDOS", "60"))
ECU911_URL = environ.get("ECU911_URL", "https://ecu911.gob.ec")
ECU911_TIEMPO_ESPERA_SEGUNDOS = float(environ.get("ECU911_TIEMPO_ESPERA_SEGUNDOS", "10"))
RUTEO_VELOCIDAD_PARCIAL_KMH = int(environ.get("RUTEO_VELOCIDAD_PARCIAL_KMH", "10"))
RUTEO_RADIO_POBLADO_KM = float(environ.get("RUTEO_RADIO_POBLADO_KM", "1.5"))
RUTEO_VELOCIDADES_DIRECTORIO = environ.get("RUTEO_VELOCIDADES_DIRECTORIO", "/velocidades")
RUTEO_VELOCIDADES_APLICADAS = environ.get("RUTEO_VELOCIDADES_APLICADAS", "/osrm/velocidades_aplicadas")
RUTEO_VELOCIDADES_ESPERA_SEGUNDOS = float(environ.get("RUTEO_VELOCIDADES_ESPERA_SEGUNDOS", "300"))

DIRECTORIO_BD = Path(environ.get("DIRECTORIO_BD", DIRECTORIO_BASE.parent.parent / "BD"))
