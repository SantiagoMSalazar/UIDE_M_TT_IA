"""Pruebas del caso de uso que ejecuta ACO sobre las escuelas registradas."""
from collections.abc import Sequence

import pytest

from ruteo.aplicacion.ejecutar_ruteo import EjecutarRuteo, SinEscuelasRegistradas
from ruteo.aplicacion.puertos import FuenteMatriz, Institucion, RepositorioEscuelas
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.modelo import Escenario, Escuela, Punto

DEPOSITO = Punto(0.3517, -78.1222)
ESCUELAS = tuple(Escuela(f"10H0000{i}", f"Escuela {i}", Punto(0.3 + i / 100, -78.1)) for i in range(1, 4))


class RepositorioFijo(RepositorioEscuelas):
    def __init__(self, escuelas: tuple[Escuela, ...]) -> None:
        """Guarda las escuelas que devolverá."""
        self._escuelas = escuelas

    def registrar(self, institucion: Institucion) -> None:
        """No se usa en estas pruebas."""
        raise NotImplementedError

    def listar(self) -> tuple[Escuela, ...]:
        """Devuelve las escuelas fijas."""
        return self._escuelas


class FuenteFija(FuenteMatriz):
    def __init__(self) -> None:
        """Registra los puntos pedidos."""
        self.puntos: list[Punto] = []

    def obtener(self, puntos: Sequence[Punto]) -> tuple[list[list[float]], list[list[float]]]:
        """Devuelve 5 km y 10 minutos entre cualquier par de puntos distintos."""
        self.puntos = list(puntos)
        n = len(puntos)
        return (
            [[0.0 if i == j else 5000.0 for j in range(n)] for i in range(n)],
            [[0.0 if i == j else 600.0 for j in range(n)] for i in range(n)],
        )


def prueba_ejecuta_aco_y_devuelve_rutas_factibles_con_cronograma() -> None:
    """Pide la matriz con el depósito primero, resuelve y evalúa la solución."""
    fuente = FuenteFija()
    caso = EjecutarRuteo(RepositorioFijo(ESCUELAS), fuente, DEPOSITO)

    resultado = caso.ejecutar(Escenario(max_escuelas_por_ruta=2), ParametrosAco(hormigas=3, iteraciones=5))

    assert fuente.puntos == [DEPOSITO, *(escuela.ubicacion for escuela in ESCUELAS)]
    assert resultado.evaluacion.factible is True
    assert sorted(nodo for ruta in resultado.evaluacion.rutas for nodo in ruta) == [1, 2, 3]
    assert len(resultado.cronograma) == len(resultado.evaluacion.rutas) == 2
    assert resultado.instancia.escuelas == ESCUELAS
    assert resultado.duracion_s >= 0


def prueba_falla_si_no_hay_escuelas_registradas() -> None:
    """Sin escuelas no hay instancia que resolver."""
    caso = EjecutarRuteo(RepositorioFijo(()), FuenteFija(), DEPOSITO)

    with pytest.raises(SinEscuelasRegistradas, match="no hay escuelas PAE registradas"):
        caso.ejecutar(Escenario(), ParametrosAco())
