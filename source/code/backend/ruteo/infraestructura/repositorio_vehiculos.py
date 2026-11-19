"""Adaptador del repositorio de vehículos sobre las funciones almacenadas de PostgreSQL."""
from collections.abc import Iterator, Sequence
from contextlib import contextmanager

from django.db import IntegrityError, connections, transaction

from ruteo.aplicacion.puertos import RepositorioVehiculos
from ruteo.dominio.vehiculos import NOMBRE_REPETIDO, PLACA_REPETIDA, Vehiculo, VehiculoInvalido

REPETIDOS = {"vehiculo_nombre_unico": ("nombre", NOMBRE_REPETIDO), "vehiculo_placa_unica": ("placa", PLACA_REPETIDA)}


class RepositorioVehiculosPostgres(RepositorioVehiculos):
    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a usar."""
        self._alias = alias

    def _consultar(self, sql: str, parametros: Sequence = ()) -> list[tuple]:
        """Ejecuta la consulta y devuelve todas sus filas."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchall()

    @contextmanager
    def en_exclusiva(self, usuario_id: int) -> Iterator[None]:
        """Abre una transacción con el cerrojo de los vehículos del usuario (fn_bloquear_vehiculos_usuario): sus cambios simultáneos esperan turno."""
        with transaction.atomic(using=self._alias):
            self._consultar("SELECT fn_bloquear_vehiculos_usuario(%s)", [usuario_id])
            yield

    def listar(self, usuario_id: int) -> tuple[Vehiculo, ...]:
        """Lee los vehículos del usuario con fn_listar_vehiculos."""
        return tuple(Vehiculo(*fila) for fila in self._consultar("SELECT * FROM fn_listar_vehiculos(%s)", [usuario_id]))

    def guardar(self, usuario_id: int, vehiculo: Vehiculo) -> int:
        """Invoca fn_guardar_vehiculo y traduce la placa o el nombre repetidos del usuario a VehiculoInvalido en ese campo."""
        try:
            return self._consultar("SELECT fn_guardar_vehiculo(%s, %s, %s, %s, %s, %s, %s, %s)", [
                usuario_id, vehiculo.id, vehiculo.nombre, vehiculo.tipo, vehiculo.placa, vehiculo.conductor,
                vehiculo.capacidad_kits, vehiculo.disponible,
            ])[0][0]
        except IntegrityError as error:
            repetido = REPETIDOS.get(getattr(getattr(error.__cause__, "diag", None), "constraint_name", None))
            if repetido is None:
                raise
            raise VehiculoInvalido(dict([repetido])) from error

    def eliminar(self, usuario_id: int, identificador: int) -> None:
        """Invoca fn_eliminar_vehiculo."""
        self._consultar("SELECT fn_eliminar_vehiculo(%s, %s)", [usuario_id, identificador])
