"""Caso de uso: la flota de vehículos del proveedor."""
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import replace

from ruteo.aplicacion.puertos import RepositorioVehiculos
from ruteo.dominio.vehiculos import Vehiculo, validar


class VehiculoInexistente(Exception):
    pass


class GestionarVehiculos:
    def __init__(
        self, repositorio: RepositorioVehiculos,
        en_exclusiva: Callable[[int], AbstractContextManager] = lambda usuario_id: nullcontext(),
    ) -> None:
        """Recibe el repositorio y la unidad de trabajo exclusiva por proveedor que hace atómico cada cambio."""
        self._repositorio = repositorio
        self._en_exclusiva = en_exclusiva

    def listar(self, usuario_id: int) -> tuple[Vehiculo, ...]:
        """Devuelve los vehículos del proveedor ordenados por id."""
        return self._repositorio.listar(usuario_id)

    def crear(self, usuario_id: int, datos: Vehiculo) -> Vehiculo:
        """Valida y da de alta el vehículo (se ignora el id de los datos); lo devuelve con su id y la placa en mayúsculas."""
        with self._en_exclusiva(usuario_id):
            vehiculo = validar(replace(datos, id=None), self.listar(usuario_id))
            return replace(vehiculo, id=self._repositorio.guardar(usuario_id, vehiculo))

    def actualizar(self, usuario_id: int, identificador: int, datos: Vehiculo) -> Vehiculo:
        """Valida y reemplaza todos los datos del vehículo del proveedor; lo devuelve como quedó."""
        with self._en_exclusiva(usuario_id):
            existentes = self.listar(usuario_id)
            self._buscar(existentes, identificador)
            otros = tuple(v for v in existentes if v.id != identificador)
            vehiculo = validar(replace(datos, id=identificador), otros)
            self._repositorio.guardar(usuario_id, vehiculo)
            return vehiculo

    def eliminar(self, usuario_id: int, identificador: int) -> None:
        """Borra el vehículo del proveedor."""
        with self._en_exclusiva(usuario_id):
            self._buscar(self.listar(usuario_id), identificador)
            self._repositorio.eliminar(usuario_id, identificador)

    @staticmethod
    def _buscar(vehiculos: tuple[Vehiculo, ...], identificador: int) -> Vehiculo:
        """Devuelve el vehículo con ese id entre los del proveedor o lanza VehiculoInexistente."""
        for vehiculo in vehiculos:
            if vehiculo.id == identificador:
                return vehiculo
        raise VehiculoInexistente(f"No existe el vehículo {identificador}.")
