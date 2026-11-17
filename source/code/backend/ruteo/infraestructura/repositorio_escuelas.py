"""Adaptador del repositorio de escuelas sobre las funciones almacenadas de PostgreSQL."""
from django.db import connections

from ruteo.aplicacion.puertos import Institucion, RepositorioEscuelas
from ruteo.dominio.modelo import Escuela, Punto


class RepositorioEscuelasPostgres(RepositorioEscuelas):
    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a usar."""
        self._alias = alias

    def registrar(self, institucion: Institucion) -> None:
        """Invoca fn_registrar_institucion con los datos de la institución."""
        escuela = institucion.escuela
        with connections[self._alias].cursor() as cursor:
            cursor.execute(
                "SELECT fn_registrar_institucion(%s, %s, %s, %s, %s, %s, %s)",
                [
                    escuela.amie, escuela.nombre, institucion.canton, institucion.parroquia,
                    institucion.sostenimiento, escuela.ubicacion.latitud, escuela.ubicacion.longitud,
                ],
            )

    def listar(self) -> tuple[Escuela, ...]:
        """Lee las escuelas con fn_listar_instituciones."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute("SELECT amie, nombre, latitud, longitud FROM fn_listar_instituciones()")
            return tuple(Escuela(amie, nombre, Punto(lat, lon)) for amie, nombre, lat, lon in cursor.fetchall())
