"""Crea el esquema de ruteo y sus funciones aplicando los scripts numerados de source/BD."""
from django.conf import settings
from django.db import migrations

SCRIPTS = (
    "001_crear_canton.sql",
    "002_crear_parroquia.sql",
    "003_crear_sostenimiento.sql",
    "004_crear_institucion.sql",
    "005_crear_matriz_osrm.sql",
    "006_fn_registrar_institucion.sql",
    "007_fn_listar_instituciones.sql",
    "008_fn_buscar_matriz_osrm.sql",
    "009_fn_guardar_matriz_osrm.sql",
)


def leer_script(nombre: str) -> str:
    """Lee un script SQL de source/BD."""
    return (settings.DIRECTORIO_BD / nombre).read_text(encoding="utf-8")


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
