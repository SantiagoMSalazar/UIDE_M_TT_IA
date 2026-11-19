"""Caso de uso: arma la instancia con las escuelas registradas y la matriz de OSRM, la resuelve con ACO y guarda la ejecución."""
from dataclasses import replace
from time import perf_counter

from ruteo.aplicacion.puertos import (
    Ejecucion, ErrorFuenteMatriz, EscuelasSinAcceso, FuenteMatriz, Parada, RepositorioEjecuciones, RepositorioEscuelas,
    RutaProgramada, ViaEjecucion,
)
from ruteo.aplicacion.vias import AplicarVelocidades, Velocidades
from ruteo.dominio.aco import ParametrosAco, resolver_aco
from ruteo.dominio.bodegas import Bodega
from ruteo.dominio.evaluacion import distancia_ruta_m, evaluar, fines_de_servicio_s, planificar_cronograma
from ruteo.dominio.modelo import Escenario, Instancia, Punto


class SinEscuelasRegistradas(Exception):
    pass


def armar_instancia(
    repositorio: RepositorioEscuelas, fuente: FuenteMatriz, deposito: Punto, escenario: Escenario,
    velocidades: AplicarVelocidades,
) -> tuple[Instancia, Velocidades]:
    """Arma la instancia con las escuelas registradas y la matriz desde el depósito pedida con las velocidades de las vías aplicadas."""
    escuelas = repositorio.listar()
    if not escuelas:
        raise SinEscuelasRegistradas(
            "no hay escuelas PAE registradas; impórtelas con manage.py importar_instituciones"
        )
    with velocidades.aplicadas() as aplicadas:
        try:
            distancias, tiempos = fuente.obtener([deposito, *(escuela.ubicacion for escuela in escuelas)], aplicadas.version)
        except ErrorFuenteMatriz as error:
            if not error.inaccesibles:
                raise
            raise EscuelasSinAcceso(
                tuple(escuelas[i - 1] for i in error.inaccesibles),
                tuple(c for c in aplicadas.corredores if c.estado_efectivo == "CERRADA"),
            ) from error
    return Instancia(deposito, escuelas, distancias, tiempos, escenario), aplicadas


class EjecutarRuteo:
    def __init__(
        self, repositorio: RepositorioEscuelas, fuente: FuenteMatriz, ejecuciones: RepositorioEjecuciones, deposito: Punto,
        velocidades: AplicarVelocidades,
    ) -> None:
        """Recibe los repositorios de escuelas y ejecuciones, la fuente de matrices, el depósito y la aplicación de velocidades."""
        self._repositorio = repositorio
        self._fuente = fuente
        self._ejecuciones = ejecuciones
        self._deposito = deposito
        self._velocidades = velocidades

    def ejecutar(
        self, escenario: Escenario, parametros: ParametrosAco, bodega: Bodega | None = None, usuario_id: int | None = None,
    ) -> Ejecucion:
        """Resuelve con ACO saliendo de la bodega a su hora (o del depósito), guarda la solución con su cronograma, el estado de vías, el dueño y la bodega, y la devuelve con su id."""
        inicio = perf_counter()
        deposito = self._deposito if bodega is None else bodega.ubicacion
        if bodega is not None:
            escenario = replace(escenario, hora_salida_s=bodega.hora_salida_s)
        instancia, velocidades = armar_instancia(self._repositorio, self._fuente, deposito, escenario, self._velocidades)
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
            vias=tuple(ViaEjecucion(c.id_ecu911, c.descripcion, c.estado_efectivo) for c in velocidades.corredores),
            version_velocidades=velocidades.version, usuario_id=usuario_id, bodega=bodega,
        )
        return replace(ejecucion, id=self._ejecuciones.guardar(ejecucion))
