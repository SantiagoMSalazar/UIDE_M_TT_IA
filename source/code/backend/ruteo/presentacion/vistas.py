"""Endpoints HTTP del motor de ruteo."""
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from ruteo.aplicacion.ejecutar_ruteo import SinEscuelasRegistradas
from ruteo.aplicacion.puertos import ErrorFuenteMatriz
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.modelo import Escenario
from ruteo.infraestructura.fabrica import construir_ejecutar_ruteo
from ruteo.presentacion.serializadores import SerializadorPeticion, serializar_resultado


class VistaEjecuciones(APIView):
    fabrica_caso_uso = staticmethod(construir_ejecutar_ruteo)

    def post(self, peticion: Request) -> Response:
        """Ejecuta ACO de forma síncrona; 400 si los parámetros son inválidos, 409 sin escuelas y 503 sin matriz."""
        serializador = SerializadorPeticion(data=peticion.data)
        if not serializador.is_valid():
            return Response(serializador.errors, status=status.HTTP_400_BAD_REQUEST)
        datos = serializador.validated_data
        escenario = Escenario(datos["vehiculos"], datos["dias_habiles"], datos["max_escuelas_por_ruta"])
        parametros = ParametrosAco(hormigas=datos["hormigas"], iteraciones=datos["iteraciones"], semilla=datos["semilla"])
        try:
            resultado = self.fabrica_caso_uso().ejecutar(escenario, parametros)
        except SinEscuelasRegistradas as error:
            return Response({"detalle": str(error)}, status=status.HTTP_409_CONFLICT)
        except ErrorFuenteMatriz as error:
            return Response({"detalle": str(error)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(serializar_resultado(resultado, dict(datos)))
