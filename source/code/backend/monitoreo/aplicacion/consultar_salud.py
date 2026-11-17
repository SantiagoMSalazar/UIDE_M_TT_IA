"""Caso de uso que consulta la salud de la plataforma."""
from collections.abc import Sequence

from monitoreo.aplicacion.puertos import VerificadorComponente
from monitoreo.dominio.reporte import ReporteComponente, ReporteSalud


class ConsultarSalud:
    def __init__(self, verificadores: Sequence[VerificadorComponente]) -> None:
        """Recibe los verificadores de cada componente a revisar."""
        self._verificadores = tuple(verificadores)

    def ejecutar(self) -> ReporteSalud:
        """Consulta cada componente y consolida su estado en un reporte."""
        return ReporteSalud(tuple(self._verificar_sin_propagar(v) for v in self._verificadores))

    @staticmethod
    def _verificar_sin_propagar(verificador: VerificadorComponente) -> ReporteComponente:
        """Convierte cualquier error del adaptador en un componente no disponible."""
        try:
            return verificador.verificar()
        except Exception as error:
            return ReporteComponente.no_disponible(verificador.nombre, f"{type(error).__name__}: {error}")
