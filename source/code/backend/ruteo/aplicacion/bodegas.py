"""Caso de uso: bodegas del proveedor, su verificación en la red vial y la bodega de cada ejecución."""
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import replace

from ruteo.aplicacion.puertos import FuenteRedVial, RepositorioBodegas
from ruteo.dominio.bodegas import (
    Bodega, Rectangulo, Verificacion, nueva_principal, validar_datos, validar_ubicacion, verificar,
)
from ruteo.dominio.modelo import Punto


class BodegaInexistente(Exception):
    pass


class SinBodegas(Exception):
    pass


class GestionarBodegas:
    def __init__(
        self, repositorio: RepositorioBodegas, red_vial: FuenteRedVial, imbabura: Rectangulo, maximo_red_m: float,
        en_exclusiva: Callable[[int], AbstractContextManager] = lambda usuario_id: nullcontext(),
    ) -> None:
        """Recibe el repositorio, la red vial, el rectángulo de Imbabura, la distancia máxima a una vía y la unidad de trabajo exclusiva por proveedor que hace atómico cada cambio."""
        self._repositorio = repositorio
        self._red_vial = red_vial
        self._imbabura = imbabura
        self._maximo_red_m = maximo_red_m
        self._en_exclusiva = en_exclusiva

    def listar(self, usuario_id: int) -> tuple[Bodega, ...]:
        """Devuelve las bodegas del proveedor."""
        return self._repositorio.listar(usuario_id)

    def verificar(self, punto: Punto) -> Verificacion:
        """Indica si el punto está en Imbabura, a cuántos metros de una vía y si está conectado."""
        return verificar(punto, self._imbabura, self._red_vial.distancia_m(punto), self._maximo_red_m)

    def crear(self, usuario_id: int, nombre: str, ubicacion: Punto, hora_salida_s: int) -> Bodega:
        """Valida y guarda la bodega; la primera del proveedor es la principal."""
        with self._en_exclusiva(usuario_id):
            existentes = self.listar(usuario_id)
            bodega = self._validada(Bodega(None, nombre, ubicacion, hora_salida_s, not existentes), existentes, None)
            return replace(bodega, id=self._repositorio.crear(usuario_id, bodega))

    def actualizar(self, usuario_id: int, identificador: int, nombre: str, ubicacion: Punto, hora_salida_s: int) -> Bodega:
        """Valida y cambia la bodega; la ubicación solo se vuelve a validar si se movió."""
        with self._en_exclusiva(usuario_id):
            existentes = self.listar(usuario_id)
            actual = self._buscar(existentes, identificador)
            otras = tuple(b for b in existentes if b.id != identificador)
            bodega = self._validada(replace(actual, nombre=nombre, ubicacion=ubicacion, hora_salida_s=hora_salida_s), otras, actual.ubicacion)
            self._repositorio.actualizar(usuario_id, bodega)
            return bodega

    def eliminar(self, usuario_id: int, identificador: int) -> None:
        """Borra la bodega y, si era la principal, marca como principal la más antigua que quede."""
        with self._en_exclusiva(usuario_id):
            existentes = self.listar(usuario_id)
            self._buscar(existentes, identificador)
            self._repositorio.eliminar(usuario_id, identificador)
            heredera = nueva_principal(tuple(b for b in existentes if b.id != identificador))
            if heredera is not None:
                self._repositorio.marcar_principal(usuario_id, heredera.id)

    def marcar_principal(self, usuario_id: int, identificador: int) -> Bodega:
        """Deja la bodega como la principal del proveedor y la devuelve."""
        with self._en_exclusiva(usuario_id):
            actual = self._buscar(self.listar(usuario_id), identificador)
            self._repositorio.marcar_principal(usuario_id, identificador)
            return replace(actual, principal=True)

    def para_ejecutar(self, usuario_id: int, identificador: int | None = None) -> Bodega:
        """Devuelve la bodega indicada o, sin id, la principal (la más antigua si ninguna lo es); SinBodegas si el proveedor no tiene ninguna."""
        existentes = self.listar(usuario_id)
        if not existentes:
            raise SinBodegas("Registra tu bodega antes de ejecutar.")
        if identificador is None:
            return next((b for b in existentes if b.principal), min(existentes, key=lambda b: b.id))
        return self._buscar(existentes, identificador)

    def _validada(self, bodega: Bodega, otras: tuple[Bodega, ...], ubicacion_anterior: Punto | None) -> Bodega:
        """Valida hora y nombre y, si la ubicación cambió, que esté en Imbabura y conectada; devuelve la misma bodega."""
        validar_datos(bodega.nombre, bodega.hora_salida_s, {b.nombre for b in otras})
        if bodega.ubicacion != ubicacion_anterior:
            validar_ubicacion(self.verificar(bodega.ubicacion), self._maximo_red_m)
        return bodega

    @staticmethod
    def _buscar(bodegas: tuple[Bodega, ...], identificador: int) -> Bodega:
        """Devuelve la bodega con ese id entre las del proveedor o lanza BodegaInexistente."""
        for bodega in bodegas:
            if bodega.id == identificador:
                return bodega
        raise BodegaInexistente(f"No existe la bodega {identificador}.")
