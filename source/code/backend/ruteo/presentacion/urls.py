"""Rutas HTTP del motor de ruteo."""
from django.urls import path

from ruteo.presentacion.vistas import VistaEjecucion, VistaEjecuciones

urlpatterns = [
    path("ejecuciones/", VistaEjecuciones.as_view(), name="ejecuciones"),
    path("ejecuciones/<int:ejecucion_id>/", VistaEjecucion.as_view(), name="ejecucion"),
]
