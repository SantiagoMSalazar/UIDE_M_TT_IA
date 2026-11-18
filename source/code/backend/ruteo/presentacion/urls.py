"""Rutas HTTP del motor de ruteo."""
from django.urls import path

from ruteo.presentacion.vistas import VistaEjecucion, VistaEjecuciones, VistaForzadoVia, VistaGeometrias, VistaVias

urlpatterns = [
    path("ejecuciones/", VistaEjecuciones.as_view(), name="ejecuciones"),
    path("ejecuciones/<int:ejecucion_id>/", VistaEjecucion.as_view(), name="ejecucion"),
    path("ejecuciones/<int:ejecucion_id>/geometrias/", VistaGeometrias.as_view(), name="geometrias"),
    path("vias/", VistaVias.as_view(), name="vias"),
    path("vias/<str:id_ecu911>/forzado/", VistaForzadoVia.as_view(), name="forzado_via"),
]
