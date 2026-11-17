"""Caso de uso: arma la instancia con las escuelas registradas y la matriz de OSRM, la resuelve con ACO y guarda la ejecución."""
from dataclasses import replace
from time import perf_counter

from ruteo.aplicacion.puertos import Ejecucion, FuenteMatriz, Parada, RepositorioEjecuciones, RepositorioEscuelas, RutaProgramada
from ruteo.dominio.aco import ParametrosAco, resolver_aco
from ruteo.dominio.evaluacion import distancia_ruta_m, evaluar, fines_de_servicio_s, planificar_cronograma
from ruteo.dominio.modelo import Escenario, Instancia, Punto


class SinEscuelasRegistradas(Exception):
    pass


def armar_instancia(
    repositorio: RepositorioEscuelas, fuente: FuenteMatriz, deposito: Punto, escenario: Escenario
) -> Instancia:
    """Arma la instancia con las escuelas registradas y la matriz que empieza en el depósito."""
    escuelas = repositorio.listar()
    if not escuelas:
        raise SinEscuelasRegistradas(
            "no hay escuelas PAE registradas; impórtelas con manage.py importar_instituciones"
        )
    distancias, tiempos = fuente.obtener([deposito, *(escuela.ubicacion for escuela in escuelas)])
    return Instancia(deposito, escuelas, distancias, tiempos, escenario)


class EjecutarRuteo:
    def __init__(
        self, repositorio: RepositorioEscuelas, fuente: FuenteMatriz, ejecuciones: RepositorioEjecuciones, deposito: Punto
    ) -> None:
        """Recibe los repositorios de escuelas y ejecuciones, la fuente de matrices y la ubicación del depósito."""
        self._repositorio = repositorio
        self._fuente = fuente
        self._ejecuciones = ejecuciones
        self._deposito = deposito

    def ejecutar(self, escenario: Escenario, parametros: ParametrosAco) -> Ejecucion:
        """Resuelve el escenario con ACO, guarda la solución evaluada con su cronograma y la devuelve con su id."""
        inicio = perf_counter()
        instancia = armar_instancia(self._repositorio, self._fuente, self._deposito, escenario)
        escuelas = instancia.escuelas
        evaluacion = evaluar(instancia, resolver_aco(instancia, parametros))
        rutas = tuple(
            RutaProgramada(
                asignacion.ruta, asignacion.dia, asignacion.vehiculo, distancia_ruta_m(instancia, ruta),
                tuple(Parada(escuelas[nodo - 1], int(fin)) for nodo, fin in zip(ruta, fines_de_servicio_s(instancia, ruta))),
            )
            for asignacion, ruta in zip(planificar_cronograma(len(evaluacion.rutas), escenario), evaluacion.rutas)
        )
        ejecucion = Ejecucion(
            escenario, parametros, evaluacion.factible, evaluacion.distancia_total_m,
            perf_counter() - inicio, evaluacion.incumplimientos, rutas,
        )
        return replace(ejecucion, id=self._ejecuciones.guardar(ejecucion))
