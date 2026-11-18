"""Adaptador del repositorio de bodegas sobre las funciones almacenadas de PostgreSQL."""
from collections.abc import Sequence

from django.db import connections

from ruteo.aplicacion.puertos import RepositorioBodegas
from ruteo.dominio.bodegas import Bodega
from ruteo.dominio.modelo import Punto


class RepositorioBodegasPostgres(RepositorioBodegas):
    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a usar."""
        self._alias = alias

    def _consultar(self, sql: str, parametros: Sequence = ()) -> list[tuple]:
        """Ejecuta la consulta y devuelve todas sus filas."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchall()

    def listar(self, usuario_id: int) -> tuple[Bodega, ...]:
        """Lee las bodegas del usuario con fn_listar_bodegas."""
        return tuple(
            Bodega(i, nombre, Punto(latitud, longitud), hora, principal)
            for i, nombre, latitud, longitud, hora, principal in self._consultar("SELECT * FROM fn_listar_bodegas(%s)", [usuario_id])
        )

    def crear(self, usuario_id: int, bodega: Bodega) -> int:
        """Invoca fn_crear_bodega y devuelve el id."""
        return self._consultar("SELECT fn_crear_bodega(%s, %s, %s, %s, %s, %s)", [
            usuario_id, bodega.nombre, bodega.ubicacion.latitud, bodega.ubicacion.longitud, bodega.hora_salida_s, bodega.principal,
        ])[0][0]

    def actualizar(self, usuario_id: int, bodega: Bodega) -> None:
        """Invoca fn_actualizar_bodega."""
        self._consultar("SELECT fn_actualizar_bodega(%s, %s, %s, %s, %s, %s)", [
            usuario_id, bodega.id, bodega.nombre, bodega.ubicacion.latitud, bodega.ubicacion.longitud, bodega.hora_salida_s,
        ])

    def eliminar(self, usuario_id: int, identificador: int) -> None:
        """Invoca fn_eliminar_bodega."""
        self._consultar("SELECT fn_eliminar_bodega(%s, %s)", [usuario_id, identificador])

    def marcar_principal(self, usuario_id: int, identificador: int) -> None:
        """Invoca fn_marcar_bodega_principal."""
        self._consultar("SELECT fn_marcar_bodega_principal(%s, %s)", [usuario_id, identificador])
