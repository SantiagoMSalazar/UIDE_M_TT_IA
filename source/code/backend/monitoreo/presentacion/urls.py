"""Rutas HTTP del módulo de monitoreo."""
from django.urls import path

from monitoreo.presentacion.vistas import VistaSalud

urlpatterns = [
    path("salud/", VistaSalud.as_view(), name="salud"),
]
