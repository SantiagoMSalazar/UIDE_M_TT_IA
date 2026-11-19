"""Agrega los vehículos de la flota de cada proveedor, sus funciones y su cerrojo por proveedor, desde source/BD."""
from importlib import import_module

from django.conf import settings
from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "055_crear_vehiculo.sql",
    "056_fn_listar_vehiculos.sql",
    "057_fn_guardar_vehiculo.sql",
    "058_fn_eliminar_vehiculo.sql",
    "059_fn_bloquear_vehiculos_usuario.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0009_capacidad_camion"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
