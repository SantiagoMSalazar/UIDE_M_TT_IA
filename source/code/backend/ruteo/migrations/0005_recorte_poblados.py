"""Agrega las coordenadas de los nodos OSM y los pueblos de paso de cada corredor, con sus funciones, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "031_crear_nodo_osm.sql",
    "032_crear_poblado_corredor.sql",
    "033_fn_registrar_corredor_vial_nodos.sql",
    "034_fn_listar_tramos_corredores_coordenadas.sql",
    "035_fn_listar_poblados_corredores.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0004_vias_ejecucion")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
