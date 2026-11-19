"""Agrega la copia de la flota usada en cada ejecución y sus funciones de guardado y lectura, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "060_crear_vehiculo_ejecucion.sql",
    "061_fn_guardar_ejecucion_ruteo_flota.sql",
    "062_fn_obtener_ejecucion_ruteo_flota.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0010_vehiculos")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
