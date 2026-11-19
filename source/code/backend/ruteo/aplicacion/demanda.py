"""Caso de uso: la demanda del ciclo, para compararla con la capacidad de la flota."""
from dataclasses import dataclass

from ruteo.aplicacion.puertos import RepositorioEscuelas


@dataclass(frozen=True, slots=True)
class Demanda:
    instituciones: int
    kits: int


class ConsultarDemanda:
    def __init__(self, repositorio: RepositorioEscuelas) -> None:
        """Recibe el repositorio de escuelas."""
        self._repositorio = repositorio

    def ejecutar(self) -> Demanda:
        """Cuenta las instituciones PAE registradas y suma sus kits pedidos, uno por estudiante."""
        escuelas = self._repositorio.listar()
        return Demanda(len(escuelas), sum(escuela.demanda for escuela in escuelas))
