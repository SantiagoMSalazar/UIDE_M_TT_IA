"""GWO con claves aleatorias, Split óptimo por turnos de la flota y la misma búsqueda local que ACO para minimizar la distancia por carretera."""
from dataclasses import dataclass

import numpy as np

from ruteo.dominio.busqueda_local import mejorar_con_capacidades
from ruteo.dominio.dos_opt import dos_opt
from ruteo.dominio.evaluacion import distancia_ruta_m
from ruteo.dominio.modelo import Instancia, Ruta
from ruteo.dominio.split import dividir_por_turnos


@dataclass(frozen=True, slots=True)
class ParametrosGwo:
    lobos: int = 20
    iteraciones: int = 150
    semilla: int = 0
    busqueda_local: bool = True


def resolver_gwo(instancia: Instancia, parametros: ParametrosGwo = ParametrosGwo()) -> tuple[Ruta, ...]:
    """Acerca los lobos a los líderes α, β y δ; cada lobo ordena las escuelas por sus claves y Split las parte en rutas."""
    distancias = np.asarray(instancia.distancias_m, dtype=float)
    tiempos = np.asarray(instancia.tiempos_s, dtype=float)
    escenario, cargas = instancia.escenario, np.array((0, *instancia.kits))
    primer_fin = escenario.hora_inicio_visita_s + escenario.tiempo_servicio_s
    servibles = np.maximum(escenario.hora_salida_s + (tiempos[0] + escenario.tiempo_servicio_s), primer_fin) <= escenario.hora_limite_servicio_s
    servibles &= cargas <= escenario.capacidad_camion
    servibles[0] = False
    nodos = np.flatnonzero(servibles)
    solas = tuple((int(nodo),) for nodo in np.flatnonzero(~servibles)[1:])
    azar = np.random.default_rng(parametros.semilla)
    lobos = azar.random((parametros.lobos, len(nodos)))
    lideres, aptitud_lideres = lobos[:0], np.empty(0)
    mejor, mejores_topes, mejor_distancia = (), (), np.inf
    for iteracion in range(parametros.iteraciones):
        soluciones = dividir_por_turnos(nodos[np.argsort(lobos, axis=1, kind="stable")], distancias, tiempos, cargas, escenario)
        aptitud = np.array([costo for *_, costo in soluciones])
        primero = int(np.argmin(aptitud))
        rutas, topes = _mejorar(instancia, distancias, tiempos, *soluciones[primero][:2], parametros.busqueda_local)
        distancia = sum(distancia_ruta_m(instancia, ruta) for ruta in rutas)
        lobos[primero, np.searchsorted(nodos, [nodo for ruta in rutas for nodo in ruta])] = np.linspace(0, 1, len(nodos))
        aptitud[primero] = distancia
        if distancia < mejor_distancia:
            mejor, mejores_topes, mejor_distancia = rutas, topes, distancia
        manada, aptitudes = np.vstack([lideres, lobos]), np.concatenate([aptitud_lideres, aptitud])
        elegidos = np.argsort(aptitudes, kind="stable")[:3]
        lideres, aptitud_lideres = manada[elegidos], aptitudes[elegidos]
        a = 2 - 2 * iteracion / parametros.iteraciones
        r1, r2 = azar.random((2, len(lideres), *lobos.shape))
        lobos = np.clip(np.mean(lideres[:, None] - (2 * a * r1 - a) * np.abs(2 * r2 * lideres[:, None] - lobos), axis=0), 0, 1)
    if parametros.busqueda_local:
        mejor = _mejorar(instancia, distancias, tiempos, mejor, mejores_topes, True)[0]
    return mejor + solas


def _mejorar(
    instancia: Instancia, distancias, tiempos, rutas: tuple[Ruta, ...], topes: tuple[int, ...], entre_rutas: bool
) -> tuple[tuple[Ruta, ...], tuple[int, ...]]:
    """Aplica 2-opt a cada ruta y, si se pide, relocates y swaps entre rutas con la capacidad de cada una, igual que ACO."""
    rutas = tuple(dos_opt(instancia, ruta) for ruta in rutas)
    cargas = np.array((0, *instancia.kits))
    return mejorar_con_capacidades(distancias, tiempos, cargas, instancia.escenario, rutas, topes) if entre_rutas else (rutas, topes)
