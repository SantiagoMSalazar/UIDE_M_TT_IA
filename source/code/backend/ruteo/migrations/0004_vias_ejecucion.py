"""Agrega a las ejecuciones la versión de velocidades y el estado de cada corredor usado, con sus funciones, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "027_alterar_ejecucion_ruteo_version_velocidades.sql",
    "028_crear_via_ejecucion.sql",
    "029_fn_guardar_ejecucion_ruteo_vias.sql",
    "030_fn_obtener_ejecucion_ruteo_vias.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0003_vias")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
