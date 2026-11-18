"""Crea las tablas y funciones de los corredores viales, las consultas al ECU 911 y el estado forzado desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "016_crear_estado_via.sql",
    "017_crear_corredor_vial.sql",
    "018_crear_tramo_corredor.sql",
    "019_crear_consulta_vias.sql",
    "020_crear_estado_corredor_consulta.sql",
    "021_fn_centroide_parroquia.sql",
    "022_fn_registrar_corredor_vial.sql",
    "023_fn_guardar_consulta_vias.sql",
    "024_fn_listar_corredores_viales.sql",
    "025_fn_forzar_estado_corredor.sql",
    "026_fn_listar_tramos_corredores.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0002_ejecuciones")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
