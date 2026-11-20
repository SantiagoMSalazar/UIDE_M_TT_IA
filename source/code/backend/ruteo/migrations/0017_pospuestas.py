"""Agrega las escuelas pospuestas por vías cerradas de cada ejecución, los corredores que las aíslan y sus funciones de guardado y lectura, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "096_crear_pospuesta_ejecucion.sql",
    "097_crear_corredor_pospuesta.sql",
    "098_fn_guardar_ejecucion_ruteo_pospuestas.sql",
    "099_fn_obtener_ejecucion_ruteo_pospuestas.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0016_provincia_corredor")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
