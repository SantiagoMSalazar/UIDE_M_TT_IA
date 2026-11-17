"""Adaptador que verifica la conexión con PostgreSQL."""
from django.db import DatabaseError, connections

from monitoreo.aplicacion.puertos import VerificadorComponente
from monitoreo.dominio.reporte import ReporteComponente


class VerificadorBaseDatos(VerificadorComponente):
    nombre = "base_datos"

    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a verificar."""
        self._alias = alias

    def verificar(self) -> ReporteComponente:
        """Consulta la versión del motor para confirmar que responde."""
        try:
            with connections[self._alias].cursor() as cursor:
                cursor.execute("SELECT version()")
                version = cursor.fetchone()[0]
        except DatabaseError as error:
            return ReporteComponente.no_disponible(self.nombre, f"{type(error).__name__}: {error}")
        return ReporteComponente.disponible(self.nombre, version.split(" on ")[0])
