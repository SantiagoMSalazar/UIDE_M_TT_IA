"""Conversión de los reportes de salud a JSON."""
from monitoreo.dominio.reporte import EstadoComponente, ReporteSalud


def serializar_reporte(reporte: ReporteSalud) -> dict:
    """Convierte el reporte de salud en un diccionario listo para JSON."""
    estado = EstadoComponente.DISPONIBLE if reporte.esta_disponible else EstadoComponente.NO_DISPONIBLE
    return {
        "estado": estado.value,
        "componentes": [
            {"nombre": c.nombre, "estado": c.estado.value, "detalle": c.detalle} for c in reporte.componentes
        ],
    }
