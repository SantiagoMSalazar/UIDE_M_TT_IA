"""Endpoints HTTP del ciclo de entregas del proveedor y de los kits entregados por parada."""
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from cuentas.dominio.perfiles import Perfil
from cuentas.presentacion.seguridad import con_perfil
from ruteo.aplicacion.ciclo import CicloCerrado, ParadaInexistente
from ruteo.aplicacion.trazar_geometrias import EjecucionInexistente
from ruteo.dominio.ciclo import EntregaInvalida
from ruteo.infraestructura.fabrica import construir_gestionar_ciclo
from ruteo.presentacion.serializadores import SerializadorEntrega, serializar_ciclo


class VistaCiclo(APIView):
    permission_classes = [con_perfil(Perfil.PROVEEDOR)]
    fabrica_caso_uso = staticmethod(construir_gestionar_ciclo)

    def get(self, peticion: Request) -> Response:
        """Devuelve el ciclo vigente del proveedor con lo entregado y lo que falta por escuela."""
        return Response(serializar_ciclo(self.fabrica_caso_uso().resumen(peticion.user.id)))

    def post(self, peticion: Request) -> Response:
        """Inicia un ciclo nuevo del proveedor, con toda la demanda por entregar; 201 con su resumen."""
        return Response(serializar_ciclo(self.fabrica_caso_uso().iniciar(peticion.user.id)), status=status.HTTP_201_CREATED)


class VistaEntregaParada(APIView):
    permission_classes = [con_perfil(Perfil.PROVEEDOR)]
    fabrica_caso_uso = staticmethod(construir_gestionar_ciclo)

    def put(self, peticion: Request, ejecucion_id: int, numero: int, orden: int) -> Response:
        """Fija los kits entregados en la parada, reemplazando lo anterior; 200 con los kits y el resumen del ciclo, 400 en kits si no son un entero de 0 hasta lo que falta, 404 si la ejecución no es del proveedor o la parada no existe y 409 si la ejecución es de un ciclo anterior."""
        serializador = SerializadorEntrega(data=peticion.data)
        if not serializador.is_valid():
            return Response(serializador.errors, status=status.HTTP_400_BAD_REQUEST)
        kits = serializador.validated_data["kits"]
        try:
            resumen = self.fabrica_caso_uso().registrar(peticion.user.id, ejecucion_id, numero, orden, kits)
        except (EjecucionInexistente, ParadaInexistente) as error:
            return Response({"detalle": str(error)}, status=status.HTTP_404_NOT_FOUND)
        except CicloCerrado as error:
            return Response({"detalle": str(error)}, status=status.HTTP_409_CONFLICT)
        except EntregaInvalida as error:
            return Response({error.campo: [str(error)]}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"entregados": kits, "ciclo": serializar_ciclo(resumen)})
