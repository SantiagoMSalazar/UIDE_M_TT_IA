"""Agrega las comparaciones de algoritmos guardadas, sus corridas y rutas, la clave foránea de la configuración vigente y sus funciones, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "067_crear_comparacion_algoritmos.sql",
    "068_crear_corrida_comparacion.sql",
    "069_crear_ruta_corrida.sql",
    "070_crear_parada_corrida.sql",
    "071_alterar_configuracion_ruteo_comparacion.sql",
    "072_fn_guardar_comparacion_algoritmos.sql",
    "073_fn_listar_comparaciones_algoritmos.sql",
    "074_fn_obtener_comparacion_algoritmos.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0012_configuracion")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
