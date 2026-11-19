"""Pruebas de integración del permiso por perfil que reutilizan los endpoints restringidos."""
import pytest
from django.contrib.auth.models import User
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from cuentas.dominio.perfiles import Perfil
from cuentas.infraestructura.usuarios import crear_usuario
from cuentas.presentacion.seguridad import con_perfil

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]


class VistaSoloProveedor(APIView):
    permission_classes = [con_perfil(Perfil.PROVEEDOR)]

    def get(self, peticion):
        """Responde 200 vacío."""
        return Response({})


def consultar(usuario=None):
    """Invoca la vista restringida con el usuario dado o sin sesión."""
    peticion = APIRequestFactory().get("/restringida/")
    if usuario is not None:
        force_authenticate(peticion, user=usuario)
    return VistaSoloProveedor.as_view()(peticion)


def prueba_el_perfil_permitido_accede() -> None:
    """Un proveedor accede a la vista de proveedores."""
    crear_usuario("1790012345001", "Alimentos del Norte", Perfil.PROVEEDOR, "Bodega-Ibarra-2026")

    assert consultar(User.objects.get(username="1790012345001")).status_code == 200


def prueba_otro_perfil_o_sin_perfil_responde_403() -> None:
    """Un especialista TI o un usuario sin perfil recibe 403 con el detalle exacto."""
    crear_usuario("ti@educacion.gob.ec", "Ana Pérez", Perfil.ESPECIALISTA_TI, "Bodega-Ibarra-2026")
    sin_perfil = User.objects.create_user("sinperfil", password="Bodega-Ibarra-2026")

    for usuario in (User.objects.get(username="ti@educacion.gob.ec"), sin_perfil):
        respuesta = consultar(usuario)
        assert respuesta.status_code == 403
        assert respuesta.data == {"detalle": "Tu perfil no tiene acceso a esta sección."}


def prueba_sin_sesion_responde_401() -> None:
    """Sin sesión el permiso por perfil responde 401, no 403."""
    respuesta = consultar()

    assert respuesta.status_code == 401
    assert respuesta.data == {"detalle": "Inicia sesión para continuar."}
