"""Endpoints HTTP del módulo de monitoreo."""
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from monitoreo.infraestructura.fabrica import construir_consultar_salud
from monitoreo.presentacion.serializadores import serializar_reporte


class VistaSalud(APIView):
    permission_classes = [AllowAny]
    fabrica_caso_uso = staticmethod(construir_consultar_salud)

    def get(self, peticion: Request) -> Response:
        """Devuelve el estado de cada componente; 503 si alguno falla."""
        reporte = self.fabrica_caso_uso().ejecutar()
        codigo = status.HTTP_200_OK if reporte.esta_disponible else status.HTTP_503_SERVICE_UNAVAILABLE
        return Response(serializar_reporte(reporte), status=codigo)
