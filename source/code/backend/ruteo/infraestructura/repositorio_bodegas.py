"""Adaptador del repositorio de bodegas sobre las funciones almacenadas de PostgreSQL."""
from collections.abc import Iterator, Sequence
from contextlib import contextmanager

from django.db import IntegrityError, connections, transaction

from ruteo.aplicacion.puertos import RepositorioBodegas
from ruteo.dominio.bodegas import NOMBRE_REPETIDO, Bodega, BodegaInvalida
from ruteo.dominio.modelo import Punto

RESTRICCION_NOMBRE = "bodega_usuario_id_nombre_key"


class RepositorioBodegasPostgres(RepositorioBodegas):
    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a usar."""
        self._alias = alias

    def _consultar(self, sql: str, parametros: Sequence = ()) -> list[tuple]:
        """Ejecuta la consulta y devuelve todas sus filas."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchall()

    def _guardar(self, sql: str, parametros: Sequence) -> list[tuple]:
        """Ejecuta un alta o un cambio y traduce el nombre repetido del proveedor a BodegaInvalida en nombre."""
        try:
            return self._consultar(sql, parametros)
        except IntegrityError as error:
            if getattr(getattr(error.__cause__, "diag", None), "constraint_name", None) == RESTRICCION_NOMBRE:
                raise BodegaInvalida(NOMBRE_REPETIDO, "nombre") from error
            raise

    @contextmanager
    def en_exclusiva(self, usuario_id: int) -> Iterator[None]:
        """Abre una transacción con el cerrojo de las bodegas del usuario (fn_bloquear_bodegas_usuario): sus cambios simultáneos esperan turno."""
        with transaction.atomic(using=self._alias):
            self._consultar("SELECT fn_bloquear_bodegas_usuario(%s)", [usuario_id])
            yield

    def listar(self, usuario_id: int) -> tuple[Bodega, ...]:
        """Lee las bodegas del usuario con fn_listar_bodegas."""
        return tuple(
            Bodega(i, nombre, Punto(latitud, longitud), hora, principal)
            for i, nombre, latitud, longitud, hora, principal in self._consultar("SELECT * FROM fn_listar_bodegas(%s)", [usuario_id])
        )

    def crear(self, usuario_id: int, bodega: Bodega) -> int:
        """Invoca fn_crear_bodega y devuelve el id."""
        return self._guardar("SELECT fn_crear_bodega(%s, %s, %s, %s, %s, %s)", [
            usuario_id, bodega.nombre, bodega.ubicacion.latitud, bodega.ubicacion.longitud, bodega.hora_salida_s, bodega.principal,
        ])[0][0]

    def actualizar(self, usuario_id: int, bodega: Bodega) -> None:
        """Invoca fn_actualizar_bodega."""
        self._guardar("SELECT fn_actualizar_bodega(%s, %s, %s, %s, %s, %s)", [
            usuario_id, bodega.id, bodega.nombre, bodega.ubicacion.latitud, bodega.ubicacion.longitud, bodega.hora_salida_s,
        ])

    def eliminar(self, usuario_id: int, identificador: int) -> None:
        """Invoca fn_eliminar_bodega."""
        self._consultar("SELECT fn_eliminar_bodega(%s, %s)", [usuario_id, identificador])

    def marcar_principal(self, usuario_id: int, identificador: int) -> None:
        """Invoca fn_marcar_bodega_principal."""
        self._consultar("SELECT fn_marcar_bodega_principal(%s, %s)", [usuario_id, identificador])
