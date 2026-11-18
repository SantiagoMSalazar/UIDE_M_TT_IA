"""Caso de uso: traza por calles cada ruta de una ejecución guardada con sus velocidades de vías, sin guardar el resultado."""
from dataclasses import dataclass

from ruteo.aplicacion.puertos import FuenteGeometria, RepositorioEjecuciones
from ruteo.aplicacion.vias import AplicarVelocidades
from ruteo.dominio.modelo import Punto


class EjecucionInexistente(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Geometria:
    numero: int
    coordenadas: list[tuple[float, float]]


class TrazarGeometrias:
    def __init__(
        self, ejecuciones: RepositorioEjecuciones, fuente: FuenteGeometria, deposito: Punto, velocidades: AplicarVelocidades,
    ) -> None:
        """Recibe el repositorio de ejecuciones, la fuente de geometrías, la ubicación del depósito y la aplicación de velocidades."""
        self._ejecuciones = ejecuciones
        self._fuente = fuente
        self._deposito = deposito
        self._velocidades = velocidades

    def ejecutar(self, identificador: int) -> tuple[Geometria, ...]:
        """Con las velocidades del estado de vías de la ejecución aplicadas, devuelve en orden de número la polilínea depósito → paradas → depósito de cada ruta."""
        ejecucion = self._ejecuciones.obtener(identificador)
        if ejecucion is None:
            raise EjecucionInexistente(f"no existe la ejecución {identificador}")
        with self._velocidades.aplicadas({via.id_ecu911: via.estado for via in ejecucion.vias}):
            return tuple(
                Geometria(ruta.numero, self._fuente.trazar([self._deposito, *(p.escuela.ubicacion for p in ruta.paradas), self._deposito]))
                for ruta in sorted(ejecucion.rutas, key=lambda ruta: ruta.numero)
            )
