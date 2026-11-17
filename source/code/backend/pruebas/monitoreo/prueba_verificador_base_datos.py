"""Pruebas del adaptador que verifica PostgreSQL."""
import pytest
from django.db import OperationalError, connections

from monitoreo.dominio.reporte import EstadoComponente
from monitoreo.infraestructura.verificador_base_datos import VerificadorBaseDatos


def prueba_base_datos_no_disponible_cuando_falla_la_conexion(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un error de conexión se reporta como componente no disponible."""

    def cursor_que_falla():
        """Simula que PostgreSQL rechaza la conexión."""
        raise OperationalError("servidor caído")

    monkeypatch.setattr(connections["default"], "cursor", cursor_que_falla)

    reporte = VerificadorBaseDatos().verificar()

    assert reporte.nombre == "base_datos"
    assert reporte.estado is EstadoComponente.NO_DISPONIBLE
    assert reporte.detalle == "OperationalError: servidor caído"


@pytest.mark.integracion
@pytest.mark.django_db
def prueba_base_datos_disponible_con_postgresql_real() -> None:
    """Con PostgreSQL levantado, el verificador informa su versión."""
    reporte = VerificadorBaseDatos().verificar()

    assert reporte.estado is EstadoComponente.DISPONIBLE
    assert reporte.detalle.startswith("PostgreSQL ")
