"""Agrega los estudiantes de cada institución y sus funciones de registro y listado, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "047_alterar_institucion_estudiantes.sql",
    "048_fn_registrar_institucion_estudiantes.sql",
    "049_fn_listar_instituciones_estudiantes.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0007_cerrojo_bodegas")]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
