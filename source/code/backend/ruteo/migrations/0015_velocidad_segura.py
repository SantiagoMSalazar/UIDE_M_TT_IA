"""Agrega la velocidad segura y el margen para contratiempos a la configuración vigente, las ejecuciones y las comparaciones, y sus funciones, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "084_alterar_configuracion_ruteo_velocidad.sql",
    "085_fn_obtener_configuracion_ruteo_velocidad.sql",
    "086_fn_guardar_configuracion_ruteo_velocidad.sql",
    "087_alterar_ejecucion_ruteo_velocidad.sql",
    "088_fn_guardar_ejecucion_ruteo_velocidad.sql",
    "089_fn_obtener_ejecucion_ruteo_velocidad.sql",
    "090_alterar_comparacion_algoritmos_velocidad.sql",
    "091_fn_guardar_comparacion_algoritmos_velocidad.sql",
    "092_fn_obtener_comparacion_algoritmos_velocidad.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0014_horario_visita")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
