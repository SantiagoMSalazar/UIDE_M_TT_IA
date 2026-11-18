"""Endpoints HTTP del motor de ruteo."""
from django.urls import reverse
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from ruteo.aplicacion.ejecutar_ruteo import SinEscuelasRegistradas
from ruteo.aplicacion.puertos import ErrorFuenteMatriz, EscuelasSinAcceso
from ruteo.aplicacion.trazar_geometrias import EjecucionInexistente
from ruteo.aplicacion.vias import CorredorInexistente, EstadoInvalido
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.modelo import Escenario
from ruteo.infraestructura.fabrica import (
    construir_consultar_vias, construir_ejecutar_ruteo, construir_forzar_estado_via, construir_repositorio_ejecuciones,
    construir_trazar_geometrias,
)
from ruteo.presentacion.serializadores import (
    SerializadorPeticion, serializar_corredor, serializar_ejecucion, serializar_estado_vias, serializar_sin_acceso,
)


class VistaEjecuciones(APIView):
    fabrica_caso_uso = staticmethod(construir_ejecutar_ruteo)

    def post(self, peticion: Request) -> Response:
        """Ejecuta ACO de forma síncrona y la guarda; 201 con su id, 400 si los parámetros son inválidos, 409 sin escuelas o con escuelas sin acceso y 503 sin matriz."""
        serializador = SerializadorPeticion(data=peticion.data)
        if not serializador.is_valid():
            return Response(serializador.errors, status=status.HTTP_400_BAD_REQUEST)
        datos = serializador.validated_data
        escenario = Escenario(datos["vehiculos"], datos["dias_habiles"], datos["max_escuelas_por_ruta"])
        parametros = ParametrosAco(hormigas=datos["hormigas"], iteraciones=datos["iteraciones"], semilla=datos["semilla"])
        try:
            ejecucion = self.fabrica_caso_uso().ejecutar(escenario, parametros)
        except SinEscuelasRegistradas as error:
            return Response({"detalle": str(error)}, status=status.HTTP_409_CONFLICT)
        except EscuelasSinAcceso as error:
            return Response(serializar_sin_acceso(error), status=status.HTTP_409_CONFLICT)
        except ErrorFuenteMatriz as error:
            return Response({"detalle": str(error)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        ubicacion = reverse("ejecucion", args=[ejecucion.id])
        return Response(serializar_ejecucion(ejecucion), status=status.HTTP_201_CREATED, headers={"Location": ubicacion})


class VistaEjecucion(APIView):
    fabrica_repositorio = staticmethod(construir_repositorio_ejecuciones)

    def get(self, peticion: Request, ejecucion_id: int) -> Response:
        """Devuelve una ejecución guardada con el mismo JSON de su creación; 404 si no existe."""
        ejecucion = self.fabrica_repositorio().obtener(ejecucion_id)
        if ejecucion is None:
            return Response({"detalle": f"no existe la ejecución {ejecucion_id}"}, status=status.HTTP_404_NOT_FOUND)
        return Response(serializar_ejecucion(ejecucion))


class VistaGeometrias(APIView):
    fabrica_caso_uso = staticmethod(construir_trazar_geometrias)

    def get(self, peticion: Request, ejecucion_id: int) -> Response:
        """Devuelve la polilínea por calles de cada ruta en orden de número; 404 si no existe y 503 si OSRM falla."""
        try:
            geometrias = self.fabrica_caso_uso().ejecutar(ejecucion_id)
        except EjecucionInexistente as error:
            return Response({"detalle": str(error)}, status=status.HTTP_404_NOT_FOUND)
        except ErrorFuenteMatriz as error:
            return Response({"detalle": str(error)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response([{"numero": g.numero, "coordenadas": [list(c) for c in g.coordenadas]} for g in geometrias])


class VistaVias(APIView):
    fabrica_caso_uso = staticmethod(construir_consultar_vias)

    def get(self, peticion: Request) -> Response:
        """Consulta el ECU 911 y devuelve los corredores con sus estados; si falla, la última consulta con su antigüedad."""
        return Response(serializar_estado_vias(self.fabrica_caso_uso().ejecutar()))


class VistaForzadoVia(APIView):
    fabrica_caso_uso = staticmethod(construir_forzar_estado_via)

    def put(self, peticion: Request, id_ecu911: str) -> Response:
        """Fuerza el estado del corredor; 200 con el corredor, 400 si el estado es inválido y 404 si no existe."""
        return self._responder(lambda caso: caso.forzar(id_ecu911, peticion.data.get("estado")))

    def delete(self, peticion: Request, id_ecu911: str) -> Response:
        """Quita el estado forzado del corredor; 200 con el corredor y 404 si no existe."""
        return self._responder(lambda caso: caso.quitar(id_ecu911))

    def _responder(self, accion) -> Response:
        """Aplica la acción sobre el caso de uso y traduce sus errores a 400 y 404 con detalle."""
        try:
            return Response(serializar_corredor(accion(self.fabrica_caso_uso())))
        except EstadoInvalido as error:
            return Response({"detalle": str(error)}, status=status.HTTP_400_BAD_REQUEST)
        except CorredorInexistente as error:
            return Response({"detalle": str(error)}, status=status.HTTP_404_NOT_FOUND)
