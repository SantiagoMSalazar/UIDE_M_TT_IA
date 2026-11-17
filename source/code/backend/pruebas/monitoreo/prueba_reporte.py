"""Pruebas del dominio de monitoreo."""
from monitoreo.dominio.reporte import EstadoComponente, ReporteComponente, ReporteSalud


def prueba_reporte_disponible_cuando_todos_los_componentes_responden() -> None:
    """El sistema está disponible si cada componente lo está."""
    reporte = ReporteSalud(
        (ReporteComponente.disponible("base_datos", "PostgreSQL 17"), ReporteComponente.disponible("osrm"))
    )

    assert reporte.esta_disponible is True
    assert reporte.componentes[0].estado is EstadoComponente.DISPONIBLE
    assert reporte.componentes[0].detalle == "PostgreSQL 17"


def prueba_reporte_no_disponible_cuando_un_componente_falla() -> None:
    """Basta un componente caído para que el sistema no esté disponible."""
    reporte = ReporteSalud(
        (ReporteComponente.disponible("base_datos"), ReporteComponente.no_disponible("osrm", "sin conexión"))
    )

    assert reporte.esta_disponible is False
    assert reporte.componentes[1].estado is EstadoComponente.NO_DISPONIBLE
    assert reporte.componentes[1].detalle == "sin conexión"
