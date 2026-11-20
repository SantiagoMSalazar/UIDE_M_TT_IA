"""Endpoints HTTP del motor de ruteo."""
from django.urls import reverse
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from cuentas.dominio.perfiles import Perfil
from cuentas.presentacion.seguridad import con_perfil, perfil_de_peticion
from ruteo.aplicacion.bodegas import BodegaInexistente, SinBodegas
from ruteo.aplicacion.ejecutar_ruteo import CicloCompleto, SinEscuelasRegistradas, SinVehiculosDisponibles, flota_disponible
from ruteo.aplicacion.puertos import ErrorFuenteMatriz, EscuelasSinAcceso
from ruteo.aplicacion.trazar_geometrias import EjecucionInexistente, obtener_visible
from ruteo.aplicacion.vias import CorredorInexistente, EstadoInvalido
from ruteo.dominio.configuracion import escenario_vigente
from ruteo.infraestructura.fabrica import (
    construir_consultar_demanda, construir_consultar_vias, construir_ejecutar_ruteo, construir_forzar_estado_via,
    construir_gestionar_bodegas, construir_gestionar_configuracion, construir_gestionar_vehiculos, construir_repositorio_ejecuciones, construir_trazar_geometrias,
)
from ruteo.presentacion.serializadores import (
    SerializadorPeticion, serializar_corredor, serializar_ejecucion, serializar_estado_vias, serializar_sin_acceso,
)


def dueno_visible(peticion: Request) -> int | None:
    """Dueño cuyas ejecuciones puede ver quien consulta: None (todas) para el especialista TI; su propio id para los demás."""
    return None if perfil_de_peticion(peticion) == Perfil.ESPECIALISTA_TI else peticion.user.id


class VistaEjecuciones(APIView):
    permission_classes = [con_perfil(Perfil.PROVEEDOR)]
    fabrica_caso_uso = staticmethod(construir_ejecutar_ruteo)
    fabrica_bodegas = staticmethod(construir_gestionar_bodegas)
    fabrica_vehiculos = staticmethod(construir_gestionar_vehiculos)
    fabrica_configuracion = staticmethod(construir_gestionar_configuracion)

    def post(self, peticion: Request) -> Response:
        """Ejecuta ACO con los días hábiles, el horario de visita y los parámetros de la configuración vigente y los vehículos disponibles del proveedor, desde la bodega indicada o la principal, con lo que falta entregar en su ciclo, y la guarda; 201 con su id y las escuelas sin acceso pospuestas, 400 si la bodega es inválida, 409 sin bodegas, sin vehículos disponibles, sin escuelas, con todas las escuelas completas en el ciclo o si ninguna escuela tiene acceso y 503 sin matriz."""
        serializador = SerializadorPeticion(data=peticion.data)
        if not serializador.is_valid():
            return Response(serializador.errors, status=status.HTTP_400_BAD_REQUEST)
        configuracion = self.fabrica_configuracion().obtener()
        try:
            bodega = self.fabrica_bodegas().para_ejecutar(peticion.user.id, serializador.validated_data.get("bodega"))
            flota = flota_disponible(self.fabrica_vehiculos().listar(peticion.user.id))
            escenario = escenario_vigente(configuracion)
            ejecucion = self.fabrica_caso_uso().ejecutar(escenario, configuracion.aco, bodega, peticion.user.id, flota)
        except BodegaInexistente as error:
            return Response({"bodega": [str(error)]}, status=status.HTTP_400_BAD_REQUEST)
        except (SinBodegas, SinVehiculosDisponibles, SinEscuelasRegistradas, CicloCompleto) as error:
            return Response({"detalle": str(error)}, status=status.HTTP_409_CONFLICT)
        except EscuelasSinAcceso as error:
            return Response(serializar_sin_acceso(error), status=status.HTTP_409_CONFLICT)
        except ErrorFuenteMatriz as error:
            return Response({"detalle": str(error)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        ubicacion = reverse("ejecucion", args=[ejecucion.id])
        return Response(serializar_ejecucion(ejecucion), status=status.HTTP_201_CREATED, headers={"Location": ubicacion})


class VistaDemanda(APIView):
    permission_classes = [con_perfil(Perfil.PROVEEDOR, Perfil.ESPECIALISTA_TI)]
    fabrica_caso_uso = staticmethod(construir_consultar_demanda)

    def get(self, peticion: Request) -> Response:
        """Devuelve las instituciones PAE y los kits pedidos en el ciclo."""
        demanda = self.fabrica_caso_uso().ejecutar()
        return Response({"instituciones": demanda.instituciones, "kits": demanda.kits})


class VistaEjecucion(APIView):
    permission_classes = [con_perfil(Perfil.PROVEEDOR, Perfil.ESPECIALISTA_TI)]
    fabrica_repositorio = staticmethod(construir_repositorio_ejecuciones)

    def get(self, peticion: Request, ejecucion_id: int) -> Response:
        """Devuelve una ejecución guardada con el mismo JSON de su creación; 404 si no existe o es de otro proveedor."""
        try:
            ejecucion = obtener_visible(self.fabrica_repositorio(), ejecucion_id, dueno_visible(peticion))
        except EjecucionInexistente as error:
            return Response({"detalle": str(error)}, status=status.HTTP_404_NOT_FOUND)
        return Response(serializar_ejecucion(ejecucion))


class VistaGeometrias(APIView):
    permission_classes = [con_perfil(Perfil.PROVEEDOR, Perfil.ESPECIALISTA_TI)]
    fabrica_caso_uso = staticmethod(construir_trazar_geometrias)

    def get(self, peticion: Request, ejecucion_id: int) -> Response:
        """Devuelve la polilínea por calles de cada ruta en orden de número; 404 si no existe o es de otro proveedor y 503 si OSRM falla."""
        try:
            geometrias = self.fabrica_caso_uso().ejecutar(ejecucion_id, dueno_visible(peticion))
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
