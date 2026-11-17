"""Raíz de composición: conecta el caso de uso de salud con sus adaptadores."""
from functools import cache

import httpx
from django.conf import settings

from monitoreo.aplicacion.consultar_salud import ConsultarSalud
from monitoreo.infraestructura.verificador_base_datos import VerificadorBaseDatos
from monitoreo.infraestructura.verificador_osrm import VerificadorOsrm


@cache
def cliente_osrm() -> httpx.Client:
    """Crea una única vez el cliente HTTP compartido hacia OSRM."""
    return httpx.Client(base_url=settings.OSRM_URL, timeout=settings.OSRM_TIEMPO_ESPERA_SEGUNDOS)


def construir_consultar_salud() -> ConsultarSalud:
    """Arma el caso de uso de salud con los adaptadores reales."""
    return ConsultarSalud([VerificadorBaseDatos(), VerificadorOsrm(cliente_osrm())])
