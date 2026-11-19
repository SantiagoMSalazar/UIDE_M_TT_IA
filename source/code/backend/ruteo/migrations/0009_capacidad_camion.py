"""Agrega la capacidad del camión, los kits de cada parada, los pendientes por ejecución y sus funciones de guardado y lectura, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "050_alterar_ejecucion_ruteo_capacidad.sql",
    "051_alterar_parada_ruta_kits.sql",
    "052_crear_pendiente_ejecucion.sql",
    "053_fn_guardar_ejecucion_ruteo_capacidad.sql",
    "054_fn_obtener_ejecucion_ruteo_capacidad.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0008_estudiantes_institucion")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
