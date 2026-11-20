"""Agrega la provincia del ECU 911 a cada corredor vial y las funciones que la registran y la listan, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "093_alterar_corredor_vial_provincia.sql",
    "094_fn_registrar_corredor_vial_provincia.sql",
    "095_fn_listar_corredores_viales_provincia.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0015_velocidad_segura")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
