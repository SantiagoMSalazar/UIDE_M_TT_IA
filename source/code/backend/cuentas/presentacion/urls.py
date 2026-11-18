"""Rutas HTTP del módulo de cuentas."""
from django.urls import path

from cuentas.presentacion.vistas import VistaSesion

urlpatterns = [
    path("sesion/", VistaSesion.as_view(), name="sesion"),
]
