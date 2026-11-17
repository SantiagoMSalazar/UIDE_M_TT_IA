"""Rutas HTTP del motor de ruteo."""
from django.urls import path

from ruteo.presentacion.vistas import VistaEjecuciones

urlpatterns = [
    path("ejecuciones/", VistaEjecuciones.as_view(), name="ejecuciones"),
]
