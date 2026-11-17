"""Caso de uso: arma la instancia con las escuelas registradas y la matriz de OSRM, y la resuelve con ACO."""
from dataclasses import dataclass
from time import perf_counter

from ruteo.aplicacion.puertos import FuenteMatriz, RepositorioEscuelas
from ruteo.dominio.aco import ParametrosAco, resolver_aco
from ruteo.dominio.evaluacion import Asignacion, Evaluacion, evaluar, planificar_cronograma
from ruteo.dominio.modelo import Escenario, Instancia, Punto


class SinEscuelasRegistradas(Exception):
    pass


@dataclass(frozen=True, slots=True)
class ResultadoRuteo:
    instancia: Instancia
    parametros: ParametrosAco
    evaluacion: Evaluacion
    cronograma: tuple[Asignacion, ...]
    duracion_s: float


class EjecutarRuteo:
    def __init__(self, repositorio: RepositorioEscuelas, fuente: FuenteMatriz, deposito: Punto) -> None:
        """Recibe el repositorio de escuelas, la fuente de matrices y la ubicación del depósito."""
        self._repositorio = repositorio
        self._fuente = fuente
        self._deposito = deposito

    def ejecutar(self, escenario: Escenario, parametros: ParametrosAco) -> ResultadoRuteo:
        """Resuelve el escenario con ACO y devuelve la solución evaluada y su cronograma."""
        inicio = perf_counter()
        escuelas = self._repositorio.listar()
        if not escuelas:
            raise SinEscuelasRegistradas(
                "no hay escuelas PAE registradas; impórtelas con manage.py importar_instituciones"
            )
        distancias, tiempos = self._fuente.obtener([self._deposito, *(escuela.ubicacion for escuela in escuelas)])
        instancia = Instancia(self._deposito, escuelas, distancias, tiempos, escenario)
        evaluacion = evaluar(instancia, resolver_aco(instancia, parametros))
        cronograma = planificar_cronograma(len(evaluacion.rutas), escenario)
        return ResultadoRuteo(instancia, parametros, evaluacion, cronograma, perf_counter() - inicio)
