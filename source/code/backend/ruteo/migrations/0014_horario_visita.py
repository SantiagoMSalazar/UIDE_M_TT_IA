"""Agrega el horario de visita a la configuración vigente, las ejecuciones y las comparaciones, la salida de cada ruta y sus funciones, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "075_alterar_configuracion_ruteo_horario.sql",
    "076_fn_obtener_configuracion_ruteo_horario.sql",
    "077_fn_guardar_configuracion_ruteo_horario.sql",
    "078_alterar_ejecucion_ruteo_horario.sql",
    "079_fn_guardar_ejecucion_ruteo_horario.sql",
    "080_fn_obtener_ejecucion_ruteo_horario.sql",
    "081_alterar_comparacion_algoritmos_horario.sql",
    "082_fn_guardar_comparacion_algoritmos_horario.sql",
    "083_fn_obtener_comparacion_algoritmos_horario.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0013_comparaciones")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
