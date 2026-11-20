"""Agrega la configuración vigente de la planificación, sus funciones y su cerrojo, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "063_crear_configuracion_ruteo.sql",
    "064_fn_obtener_configuracion_ruteo.sql",
    "065_fn_guardar_configuracion_ruteo.sql",
    "066_fn_bloquear_configuracion_ruteo.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0011_flota_ejecucion")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
