"""Agrega las bodegas de cada proveedor y el dueño y la bodega de cada ejecución, con sus funciones, desde source/BD."""
from importlib import import_module

from django.conf import settings
from django.db import migrations

leer_script = import_module("ruteo.migrations.0001_esquema_inicial").leer_script

SCRIPTS = (
    "036_crear_bodega.sql",
    "037_fn_listar_bodegas.sql",
    "038_fn_crear_bodega.sql",
    "039_fn_actualizar_bodega.sql",
    "040_fn_eliminar_bodega.sql",
    "041_fn_marcar_bodega_principal.sql",
    "042_alterar_ejecucion_ruteo_usuario.sql",
    "043_crear_bodega_ejecucion.sql",
    "044_fn_guardar_ejecucion_ruteo_bodega.sql",
    "045_fn_obtener_ejecucion_ruteo_bodega.sql",
)


class Migration(migrations.Migration):
    dependencies = [("ruteo", "0005_recorte_poblados"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.RunSQL([leer_script(nombre) for nombre in SCRIPTS])]
