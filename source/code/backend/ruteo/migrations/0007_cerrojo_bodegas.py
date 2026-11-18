"""Agrega el cerrojo por proveedor que serializa los cambios de sus bodegas, desde source/BD."""
from importlib import import_module

from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0006_bodegas")]
    operations = [migrations.RunSQL(leer_script("046_fn_bloquear_bodegas_usuario.sql"))]
