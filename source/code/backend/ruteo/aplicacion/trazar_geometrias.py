"""Caso de uso: traza por calles cada ruta de una ejecución guardada con sus velocidades de vías, sin guardar el resultado."""
from dataclasses import dataclass

from collections.abc import Sequence

from ruteo.aplicacion.puertos import Ejecucion, FuenteGeometria, RepositorioEjecuciones, RutaProgramada
from ruteo.aplicacion.vias import AplicarVelocidades
from ruteo.dominio.modelo import Punto


class EjecucionInexistente(Exception):
    pass


def obtener_visible(ejecuciones: RepositorioEjecuciones, identificador: int, dueno: int | None) -> Ejecucion:
    """Devuelve la ejecución si existe y es del dueño dado (con None, de cualquiera) o lanza EjecucionInexistente."""
    ejecucion = ejecuciones.obtener(identificador)
    if ejecucion is None or dueno is not None and ejecucion.usuario_id != dueno:
        raise EjecucionInexistente(f"no existe la ejecución {identificador}")
    return ejecucion


@dataclass(frozen=True, slots=True)
class Geometria:
    numero: int
    coordenadas: list[tuple[float, float]]


def trazar_rutas(fuente: FuenteGeometria, deposito: Punto, rutas: Sequence[RutaProgramada]) -> tuple[Geometria, ...]:
    """Traza en orden de número la polilínea depósito → paradas → depósito de cada ruta."""
    return tuple(
        Geometria(ruta.numero, fuente.trazar([deposito, *(p.escuela.ubicacion for p in ruta.paradas), deposito]))
        for ruta in sorted(rutas, key=lambda ruta: ruta.numero)
    )


class TrazarGeometrias:
    def __init__(
        self, ejecuciones: RepositorioEjecuciones, fuente: FuenteGeometria, deposito: Punto, velocidades: AplicarVelocidades,
    ) -> None:
        """Recibe el repositorio de ejecuciones, la fuente de geometrías, la ubicación del depósito y la aplicación de velocidades."""
        self._ejecuciones = ejecuciones
        self._fuente = fuente
        self._deposito = deposito
        self._velocidades = velocidades

    def ejecutar(self, identificador: int, dueno: int | None = None) -> tuple[Geometria, ...]:
        """Con las velocidades del estado de vías de la ejecución del dueño aplicadas, devuelve en orden de número la polilínea bodega guardada (o depósito) → paradas → bodega de cada ruta."""
        ejecucion = obtener_visible(self._ejecuciones, identificador, dueno)
        deposito = self._deposito if ejecucion.bodega is None else ejecucion.bodega.ubicacion
        with self._velocidades.aplicadas({via.id_ecu911: via.estado for via in ejecucion.vias}):
            return trazar_rutas(self._fuente, deposito, ejecucion.rutas)
