"""Endpoint HTTP de la configuración vigente de la planificación."""
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from cuentas.dominio.perfiles import Perfil
from cuentas.presentacion.seguridad import con_perfil
from ruteo.dominio.configuracion import ConfiguracionInvalida
from ruteo.infraestructura.fabrica import construir_gestionar_configuracion
from ruteo.presentacion.serializadores import SerializadorConfiguracion, segundos, serializar_configuracion
from ruteo.presentacion.vistas_bodegas import leer


class VistaConfiguracion(APIView):
    fabrica_caso_uso = staticmethod(construir_gestionar_configuracion)

    def get_permissions(self) -> list:
        """Ambos perfiles consultan la configuración; solo el especialista TI la cambia."""
        if self.request.method == "PUT":
            return [con_perfil(Perfil.ESPECIALISTA_TI)()]
        return [con_perfil(Perfil.PROVEEDOR, Perfil.ESPECIALISTA_TI)()]

    def get(self, peticion: Request) -> Response:
        """Devuelve los días hábiles, los parámetros de ACO vigentes, la comparación de la que se publicaron y el horario de visita."""
        return Response(serializar_configuracion(self.fabrica_caso_uso().obtener()))

    def put(self, peticion: Request) -> Response:
        """Cambia cualquier combinación de días hábiles, inicio y fin del horario de visita; 200 con la configuración, 400 en dias_habiles si no llega ningún campo o los días no son enteros entre 1 y 60, en la hora sin formato HH:MM o en hora_fin_visita si el inicio no es anterior al fin."""
        datos = leer(SerializadorConfiguracion, peticion.data)
        try:
            configuracion = self.fabrica_caso_uso().cambiar(
                datos.get("dias_habiles"), segundos(datos.get("hora_inicio_visita")), segundos(datos.get("hora_fin_visita")),
            )
        except ConfiguracionInvalida as error:
            return Response({error.campo: [str(error)]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializar_configuracion(configuracion))
