"""Caso de uso: traza por calles cada ruta de una ejecución guardada, sin guardar el resultado."""
from dataclasses import dataclass

from ruteo.aplicacion.puertos import FuenteGeometria, RepositorioEjecuciones
from ruteo.dominio.modelo import Punto


class EjecucionInexistente(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Geometria:
    numero: int
    coordenadas: list[tuple[float, float]]


class TrazarGeometrias:
    def __init__(self, ejecuciones: RepositorioEjecuciones, fuente: FuenteGeometria, deposito: Punto) -> None:
        """Recibe el repositorio de ejecuciones, la fuente de geometrías y la ubicación del depósito."""
        self._ejecuciones = ejecuciones
        self._fuente = fuente
        self._deposito = deposito

    def ejecutar(self, identificador: int) -> tuple[Geometria, ...]:
        """Devuelve, en orden de número, la polilínea depósito → paradas en orden → depósito de cada ruta."""
        ejecucion = self._ejecuciones.obtener(identificador)
        if ejecucion is None:
            raise EjecucionInexistente(f"no existe la ejecución {identificador}")
        return tuple(
            Geometria(ruta.numero, self._fuente.trazar([self._deposito, *(p.escuela.ubicacion for p in ruta.paradas), self._deposito]))
            for ruta in sorted(ejecucion.rutas, key=lambda ruta: ruta.numero)
        )
