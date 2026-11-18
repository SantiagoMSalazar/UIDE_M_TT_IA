"""Rutas raíz del backend."""
from django.urls import include, path

urlpatterns = [
    path("api/", include("monitoreo.presentacion.urls")),
    path("api/cuentas/", include("cuentas.presentacion.urls")),
    path("api/ruteo/", include("ruteo.presentacion.urls")),
]
