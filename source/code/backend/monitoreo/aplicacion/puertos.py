"""Puertos que el caso de uso de salud necesita de la infraestructura."""
from abc import ABC, abstractmethod

from monitoreo.dominio.reporte import ReporteComponente


class VerificadorComponente(ABC):
    nombre: str

    @abstractmethod
    def verificar(self) -> ReporteComponente:
        """Comprueba un componente externo y devuelve su estado."""
