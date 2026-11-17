"""Crea las tablas y funciones que guardan y leen las ejecuciones de ruteo desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "010_crear_ejecucion_ruteo.sql",
    "011_crear_ruta_ejecucion.sql",
    "012_crear_parada_ruta.sql",
    "013_crear_incumplimiento_ejecucion.sql",
    "014_fn_guardar_ejecucion_ruteo.sql",
    "015_fn_obtener_ejecucion_ruteo.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0001_esquema_inicial")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
