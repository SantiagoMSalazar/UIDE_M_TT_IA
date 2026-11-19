"""Endpoints HTTP de las comparaciones de algoritmos guardadas, solo para el especialista TI."""
import io

from django.http import HttpResponse
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from cuentas.dominio.perfiles import Perfil
from cuentas.presentacion.seguridad import con_perfil
from ruteo.aplicacion.comparaciones import ComparacionInexistente
from ruteo.aplicacion.puertos import ErrorFuenteMatriz
from ruteo.infraestructura.fabrica import construir_consultar_comparaciones
from ruteo.presentacion.serializadores import serializar_configuracion
from ruteo.presentacion.serializadores_comparaciones import (
    SerializadorAlgoritmo, escribir_csv, serializar_comparacion, serializar_resumen,
)
from ruteo.presentacion.vistas_bodegas import leer


class VistaComparacionesBase(APIView):
    permission_classes = [con_perfil(Perfil.ESPECIALISTA_TI)]
    fabrica_caso_uso = staticmethod(construir_consultar_comparaciones)

    def _responder(self, accion):
        """Aplica la acción sobre el caso de uso y traduce la comparación inexistente a 404 y la falla de OSRM a 503, con detalle."""
        try:
            return accion(self.fabrica_caso_uso())
        except ComparacionInexistente as error:
            return Response({"detalle": str(error)}, status=status.HTTP_404_NOT_FOUND)
        except ErrorFuenteMatriz as error:
            return Response({"detalle": str(error)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class VistaComparaciones(VistaComparacionesBase):
    def get(self, peticion: Request) -> Response:
        """Lista las comparaciones de la más nueva a la más vieja, marcando la publicada."""
        caso = self.fabrica_caso_uso()
        publicada = caso.publicada()
        return Response([serializar_resumen(resumen, publicada) for resumen in caso.listar()])


class VistaComparacion(VistaComparacionesBase):
    def get(self, peticion: Request, comparacion_id: int) -> Response:
        """Devuelve el detalle de la comparación con sus algoritmos, rutas y estadística; 404 si no existe."""
        return self._responder(lambda caso: Response(serializar_comparacion(caso.obtener(comparacion_id), caso.publicada())))


class VistaCsvComparacion(VistaComparacionesBase):
    def get(self, peticion: Request, comparacion_id: int) -> HttpResponse:
        """Descarga comparacion-<id>.csv con una fila por corrida; 404 si no existe."""
        return self._responder(lambda caso: self._csv(caso.obtener(comparacion_id)))

    @staticmethod
    def _csv(comparacion) -> HttpResponse:
        """Arma la respuesta text/csv adjunta con las corridas de la comparación."""
        archivo = io.StringIO()
        escribir_csv(comparacion, archivo)
        return HttpResponse(
            archivo.getvalue(), content_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="comparacion-{comparacion.id}.csv"'},
        )


class VistaGeometriasComparacion(VistaComparacionesBase):
    def get(self, peticion: Request, comparacion_id: int) -> Response:
        """Devuelve la polilínea por calles de cada ruta de la mejor corrida del algoritmo pedido; 400 si el algoritmo no es válido, 404 si no existe y 503 si OSRM falla."""
        algoritmo = leer(SerializadorAlgoritmo, peticion.query_params)["algoritmo"]
        return self._responder(lambda caso: Response([
            {"numero": g.numero, "coordenadas": [list(c) for c in g.coordenadas]} for g in caso.trazar(comparacion_id, algoritmo)
        ]))


class VistaPublicarComparacion(VistaComparacionesBase):
    def post(self, peticion: Request, comparacion_id: int) -> Response:
        """Publica el ACO de la comparación como configuración vigente y la devuelve; 404 si no existe."""
        return self._responder(lambda caso: Response(serializar_configuracion(caso.publicar(comparacion_id))))
