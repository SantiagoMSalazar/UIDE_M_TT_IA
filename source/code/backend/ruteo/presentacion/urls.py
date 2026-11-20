"""Rutas HTTP del motor de ruteo."""
from django.urls import path

from ruteo.presentacion.vistas import (
    VistaDemanda, VistaEjecucion, VistaEjecuciones, VistaForzadoVia, VistaGeometrias, VistaVias,
)
from ruteo.presentacion.vistas_bodegas import VistaBodega, VistaBodegaPrincipal, VistaBodegas, VistaVerificacionBodega
from ruteo.presentacion.vistas_ciclo import VistaCiclo, VistaEntregaParada
from ruteo.presentacion.vistas_comparaciones import (
    VistaComparacion, VistaComparaciones, VistaCsvComparacion, VistaGeometriasComparacion, VistaPublicarComparacion,
)
from ruteo.presentacion.vistas_configuracion import VistaConfiguracion
from ruteo.presentacion.vistas_vehiculos import VistaVehiculo, VistaVehiculos

urlpatterns = [
    path("ejecuciones/", VistaEjecuciones.as_view(), name="ejecuciones"),
    path("ejecuciones/<int:ejecucion_id>/", VistaEjecucion.as_view(), name="ejecucion"),
    path("ejecuciones/<int:ejecucion_id>/geometrias/", VistaGeometrias.as_view(), name="geometrias"),
    path(
        "ejecuciones/<int:ejecucion_id>/rutas/<int:numero>/paradas/<int:orden>/entrega/", VistaEntregaParada.as_view(),
        name="entrega_parada",
    ),
    path("ciclo/", VistaCiclo.as_view(), name="ciclo"),
    path("demanda/", VistaDemanda.as_view(), name="demanda"),
    path("vias/", VistaVias.as_view(), name="vias"),
    path("vias/<str:id_ecu911>/forzado/", VistaForzadoVia.as_view(), name="forzado_via"),
    path("bodegas/", VistaBodegas.as_view(), name="bodegas"),
    path("bodegas/verificacion/", VistaVerificacionBodega.as_view(), name="verificacion_bodega"),
    path("bodegas/<int:bodega_id>/", VistaBodega.as_view(), name="bodega"),
    path("bodegas/<int:bodega_id>/principal/", VistaBodegaPrincipal.as_view(), name="bodega_principal"),
    path("vehiculos/", VistaVehiculos.as_view(), name="vehiculos"),
    path("vehiculos/<int:vehiculo_id>/", VistaVehiculo.as_view(), name="vehiculo"),
    path("configuracion/", VistaConfiguracion.as_view(), name="configuracion"),
    path("comparaciones/", VistaComparaciones.as_view(), name="comparaciones"),
    path("comparaciones/<int:comparacion_id>/", VistaComparacion.as_view(), name="comparacion"),
    path("comparaciones/<int:comparacion_id>/csv/", VistaCsvComparacion.as_view(), name="csv_comparacion"),
    path("comparaciones/<int:comparacion_id>/geometrias/", VistaGeometriasComparacion.as_view(), name="geometrias_comparacion"),
    path("comparaciones/<int:comparacion_id>/publicar/", VistaPublicarComparacion.as_view(), name="publicar_comparacion"),
]
