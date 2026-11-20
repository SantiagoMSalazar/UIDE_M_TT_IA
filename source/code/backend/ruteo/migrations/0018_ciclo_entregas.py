"""Agrega los ciclos de entregas de cada proveedor, el ciclo de cada ejecución, los kits entregados por parada y sus funciones, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "100_crear_ciclo_entrega.sql",
    "101_alterar_ejecucion_ruteo_ciclo.sql",
    "102_crear_entrega_parada.sql",
    "103_fn_bloquear_ciclo_usuario.sql",
    "104_fn_obtener_ciclo_vigente.sql",
    "105_fn_iniciar_ciclo_entrega.sql",
    "106_fn_listar_entregas_ciclo.sql",
    "107_fn_registrar_entrega_parada.sql",
    "108_fn_guardar_ejecucion_ruteo_ciclo.sql",
    "109_fn_obtener_ejecucion_ruteo_ciclo.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0017_pospuestas")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
