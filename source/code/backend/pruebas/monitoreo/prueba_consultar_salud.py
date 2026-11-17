"""Pruebas del caso de uso que consulta la salud del sistema."""
from monitoreo.aplicacion.consultar_salud import ConsultarSalud
from monitoreo.aplicacion.puertos import VerificadorComponente
from monitoreo.dominio.reporte import EstadoComponente, ReporteComponente


class VerificadorFijo(VerificadorComponente):
    def __init__(self, nombre: str, reporte: ReporteComponente) -> None:
        """Guarda el reporte que devolverá sin consultar nada."""
        self.nombre = nombre
        self._reporte = reporte

    def verificar(self) -> ReporteComponente:
        """Devuelve el reporte fijo."""
        return self._reporte


class VerificadorQueFalla(VerificadorComponente):
    nombre = "osrm"

    def verificar(self) -> ReporteComponente:
        """Simula un adaptador que lanza un error inesperado."""
        raise RuntimeError("fallo inesperado")


def prueba_consolida_los_reportes_en_el_orden_de_los_verificadores() -> None:
    """El caso de uso devuelve un reporte por verificador, en orden."""
    caso_uso = ConsultarSalud(
        [
            VerificadorFijo("base_datos", ReporteComponente.disponible("base_datos")),
            VerificadorFijo("osrm", ReporteComponente.disponible("osrm")),
        ]
    )

    reporte = caso_uso.ejecutar()

    assert [componente.nombre for componente in reporte.componentes] == ["base_datos", "osrm"]
    assert reporte.esta_disponible is True


def prueba_un_verificador_con_error_inesperado_queda_no_disponible() -> None:
    """Un error de un adaptador no rompe la consulta completa."""
    caso_uso = ConsultarSalud(
        [VerificadorFijo("base_datos", ReporteComponente.disponible("base_datos")), VerificadorQueFalla()]
    )

    reporte = caso_uso.ejecutar()

    assert reporte.esta_disponible is False
    assert reporte.componentes[1].nombre == "osrm"
    assert reporte.componentes[1].estado is EstadoComponente.NO_DISPONIBLE
    assert reporte.componentes[1].detalle == "RuntimeError: fallo inesperado"
