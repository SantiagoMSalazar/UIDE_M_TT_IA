"""Endpoints HTTP de las bodegas del proveedor."""
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from cuentas.dominio.perfiles import Perfil
from cuentas.presentacion.seguridad import con_perfil
from ruteo.aplicacion.bodegas import BodegaInexistente
from ruteo.aplicacion.puertos import ErrorFuenteMatriz
from ruteo.dominio.bodegas import BodegaInvalida
from ruteo.dominio.modelo import Punto
from ruteo.infraestructura.fabrica import construir_gestionar_bodegas
from ruteo.presentacion.serializadores import SerializadorBodega, SerializadorPunto, serializar_bodega, serializar_verificacion


def leer(serializador: type, datos) -> dict:
    """Valida los datos con el serializador; si no son válidos, DRF responde 400 por campo."""
    instancia = serializador(data=datos)
    instancia.is_valid(raise_exception=True)
    return instancia.validated_data


class VistaBodegasBase(APIView):
    permission_classes = [con_perfil(Perfil.PROVEEDOR)]
    fabrica_caso_uso = staticmethod(construir_gestionar_bodegas)

    def _responder(self, accion, estado: int = status.HTTP_200_OK) -> Response:
        """Aplica la acción sobre el caso de uso y traduce sus errores a 404, 400 por campo o con detalle, y 503."""
        try:
            return Response(accion(self.fabrica_caso_uso()), status=estado)
        except BodegaInexistente as error:
            return Response({"detalle": str(error)}, status=status.HTTP_404_NOT_FOUND)
        except BodegaInvalida as error:
            cuerpo = {"detalle": str(error)} if error.campo is None else {error.campo: [str(error)]}
            return Response(cuerpo, status=status.HTTP_400_BAD_REQUEST)
        except ErrorFuenteMatriz as error:
            return Response({"detalle": str(error)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    @staticmethod
    def _datos(peticion: Request) -> tuple[str, Punto, int]:
        """Lee nombre, ubicación y hora de salida en segundos del cuerpo."""
        d = leer(SerializadorBodega, peticion.data)
        return d["nombre"], Punto(d["latitud"], d["longitud"]), d["hora_salida"].hour * 3600 + d["hora_salida"].minute * 60


class VistaBodegas(VistaBodegasBase):
    def get(self, peticion: Request) -> Response:
        """Lista las bodegas del proveedor."""
        return self._responder(lambda caso: [serializar_bodega(b) for b in caso.listar(peticion.user.id)])

    def post(self, peticion: Request) -> Response:
        """Crea la bodega; 201 con ella, 400 si los datos o la ubicación no son válidos y 503 si OSRM falla."""
        datos = self._datos(peticion)
        return self._responder(lambda caso: serializar_bodega(caso.crear(peticion.user.id, *datos)), status.HTTP_201_CREATED)


class VistaBodega(VistaBodegasBase):
    def put(self, peticion: Request, bodega_id: int) -> Response:
        """Cambia la bodega; 200 con ella, 400 si no es válida, 404 si no es del proveedor y 503 si OSRM falla."""
        datos = self._datos(peticion)
        return self._responder(lambda caso: serializar_bodega(caso.actualizar(peticion.user.id, bodega_id, *datos)))

    def delete(self, peticion: Request, bodega_id: int) -> Response:
        """Borra la bodega; 204, o 404 si no es del proveedor."""
        return self._responder(lambda caso: caso.eliminar(peticion.user.id, bodega_id), status.HTTP_204_NO_CONTENT)


class VistaBodegaPrincipal(VistaBodegasBase):
    def post(self, peticion: Request, bodega_id: int) -> Response:
        """Marca la bodega como principal; 200 con ella o 404 si no es del proveedor."""
        return self._responder(lambda caso: serializar_bodega(caso.marcar_principal(peticion.user.id, bodega_id)))


class VistaVerificacionBodega(VistaBodegasBase):
    def get(self, peticion: Request) -> Response:
        """Verifica un punto: si está en Imbabura, su distancia a la red vial en metros y si está conectado; 503 si OSRM falla."""
        d = leer(SerializadorPunto, peticion.query_params)
        return self._responder(lambda caso: serializar_verificacion(caso.verificar(Punto(d["latitud"], d["longitud"]))))
