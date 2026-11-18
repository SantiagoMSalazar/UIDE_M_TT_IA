"""Rutas HTTP del motor de ruteo."""
from django.urls import path

from ruteo.presentacion.vistas import VistaEjecucion, VistaEjecuciones, VistaGeometrias

urlpatterns = [
    path("ejecuciones/", VistaEjecuciones.as_view(), name="ejecuciones"),
    path("ejecuciones/<int:ejecucion_id>/", VistaEjecucion.as_view(), name="ejecucion"),
    path("ejecuciones/<int:ejecucion_id>/geometrias/", VistaGeometrias.as_view(), name="geometrias"),
]
