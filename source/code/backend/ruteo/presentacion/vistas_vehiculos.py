"""Endpoints HTTP de la flota de vehículos del proveedor."""
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from cuentas.dominio.perfiles import Perfil
from cuentas.presentacion.seguridad import con_perfil
from ruteo.aplicacion.vehiculos import VehiculoInexistente
from ruteo.dominio.vehiculos import VehiculoInvalido
from ruteo.infraestructura.fabrica import construir_gestionar_vehiculos
from ruteo.presentacion.serializadores_vehiculos import leer_vehiculo, serializar_vehiculo


class VistaVehiculosBase(APIView):
    permission_classes = [con_perfil(Perfil.PROVEEDOR)]
    fabrica_caso_uso = staticmethod(construir_gestionar_vehiculos)

    def _responder(self, accion, estado: int = status.HTTP_200_OK) -> Response:
        """Aplica la acción sobre el caso de uso y traduce sus errores a 404 con detalle o 400 por campo."""
        try:
            return Response(accion(self.fabrica_caso_uso()), status=estado)
        except VehiculoInexistente as error:
            return Response({"detalle": str(error)}, status=status.HTTP_404_NOT_FOUND)
        except VehiculoInvalido as error:
            return Response({campo: [mensaje] for campo, mensaje in error.errores.items()}, status=status.HTTP_400_BAD_REQUEST)


class VistaVehiculos(VistaVehiculosBase):
    def get(self, peticion: Request) -> Response:
        """Lista los vehículos del proveedor ordenados por id."""
        return self._responder(lambda caso: [serializar_vehiculo(v) for v in caso.listar(peticion.user.id)])

    def post(self, peticion: Request) -> Response:
        """Da de alta el vehículo; 201 con él o 400 por campo si no es válido."""
        datos = leer_vehiculo(peticion.data)
        return self._responder(lambda caso: serializar_vehiculo(caso.crear(peticion.user.id, datos)), status.HTTP_201_CREATED)


class VistaVehiculo(VistaVehiculosBase):
    def put(self, peticion: Request, vehiculo_id: int) -> Response:
        """Cambia todos los datos del vehículo; 200 con él, 400 por campo si no es válido y 404 si no es del proveedor."""
        datos = leer_vehiculo(peticion.data)
        return self._responder(lambda caso: serializar_vehiculo(caso.actualizar(peticion.user.id, vehiculo_id, datos)))

    def delete(self, peticion: Request, vehiculo_id: int) -> Response:
        """Borra el vehículo; 204, o 404 si no es del proveedor."""
        return self._responder(lambda caso: caso.eliminar(peticion.user.id, vehiculo_id), status.HTTP_204_NO_CONTENT)
