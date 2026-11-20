"""ACO MAX-MIN Ant System con 2-opt intra-ruta y búsqueda local entre rutas para minimizar la distancia por carretera.

Cada hormiga llena las rutas en el orden fijo de los turnos (día 1 vehículos 1..K, día 2…, en ciclo) con la capacidad del vehículo de su turno,
y la búsqueda local conserva esa capacidad por ruta; así las rutas siguen la composición de la flota mixta.
"""
from dataclasses import dataclass

import numpy as np

from ruteo.dominio.busqueda_local import mejorar_con_capacidades
from ruteo.dominio.dos_opt import dos_opt
from ruteo.dominio.modelo import Instancia, Ruta


@dataclass(frozen=True, slots=True)
class ParametrosAco:
    hormigas: int = 20
    iteraciones: int = 150
    alfa: float = 1.0
    beta: float = 4.0
    rho: float = 0.05
    p_mejor: float = 0.05
    semilla: int = 0
    busqueda_local: bool = True


def resolver_aco(instancia: Instancia, parametros: ParametrosAco = ParametrosAco()) -> tuple[Ruta, ...]:
    """Construye rutas con hormigas guiadas por feromona acotada [τmín, τmáx] y devuelve la mejor solución."""
    distancias = np.asarray(instancia.distancias_m, dtype=float)
    tiempos = np.asarray(instancia.tiempos_s, dtype=float)
    cargas = np.array((0, *instancia.kits))
    escenario, n = instancia.escenario, len(instancia.escuelas)
    holgura = escenario.hora_limite_servicio_s - escenario.tiempo_servicio_s
    servibles = (np.maximum(escenario.hora_salida_s + tiempos[0], escenario.hora_inicio_visita_s) <= holgura) & (cargas <= escenario.capacidad_camion)
    servibles[0] = False
    solas = tuple((int(nodo),) for nodo in np.flatnonzero(~servibles)[1:])
    azar = np.random.default_rng(parametros.semilla)
    heuristica = (1.0 / np.maximum(distancias, 1.0)) ** parametros.beta
    feromona = np.ones_like(distancias)
    mejor, mejores_topes, mejor_distancia = (), (), np.inf
    for _ in range(parametros.iteraciones):
        pesos = feromona ** parametros.alfa * heuristica
        soluciones = [_construir(pesos, tiempos, cargas, servibles, holgura, instancia, azar) for _ in range(parametros.hormigas)]
        rutas, topes = min(soluciones, key=lambda solucion: _distancia(distancias, solucion[0]))
        rutas = tuple(dos_opt(instancia, ruta) for ruta in rutas)
        if parametros.busqueda_local:
            rutas, topes = mejorar_con_capacidades(distancias, tiempos, cargas, escenario, rutas, topes)
        distancia = _distancia(distancias, rutas)
        if distancia < mejor_distancia:
            mejor, mejores_topes, mejor_distancia = rutas, topes, distancia
        tau_max = 1.0 / (parametros.rho * mejor_distancia)
        raiz = parametros.p_mejor ** (1.0 / max(n, 1))
        tau_min = tau_max * (1 - raiz) / (max(n / 2 - 1, 1) * raiz)
        feromona *= 1 - parametros.rho
        for ruta in rutas:
            nodos = (0, *ruta, 0)
            feromona[nodos[:-1], nodos[1:]] += 1.0 / distancia
        np.clip(feromona, tau_min, tau_max, out=feromona)
    if parametros.busqueda_local:
        mejor = tuple(dos_opt(instancia, ruta) for ruta in mejor)
        mejor = mejorar_con_capacidades(distancias, tiempos, cargas, escenario, mejor, mejores_topes)[0]
    return mejor + solas


def _construir(pesos, tiempos, cargas, servibles, holgura, instancia: Instancia, azar) -> tuple[tuple[Ruta, ...], tuple[int, ...]]:
    """Una hormiga llena cada ruta con la capacidad de su turno mientras quepan escuelas por kits y horario de visita; si ninguna cabe, pasa al turno siguiente.

    El servicio de una escuela no empieza antes del inicio de las visitas: la ruta sale más tarde para la primera y las demás se acumulan sin esperas.
    """
    escenario = instancia.escenario
    inicio, primer_fin = escenario.hora_inicio_visita_s, escenario.hora_inicio_visita_s + escenario.tiempo_servicio_s
    pendientes, rutas, topes, ruta, turno = servibles.copy(), [], [], [], 0
    actual, hora, carga = 0, float(escenario.hora_salida_s), 0
    while pendientes.any():
        candidatas = np.flatnonzero(
            pendientes & (np.maximum(hora + tiempos[actual], inicio) <= holgura) & (carga + cargas <= escenario.capacidad_turno(turno))
        )
        if not len(candidatas):
            if ruta:
                rutas.append(tuple(ruta))
                topes.append(escenario.capacidad_turno(turno))
            ruta, actual, hora, carga, turno = [], 0, float(escenario.hora_salida_s), 0, turno + 1
            continue
        acumulado = np.cumsum(pesos[actual, candidatas])
        posicion = np.searchsorted(acumulado, azar.random() * acumulado[-1], side="right")
        siguiente = int(candidatas[min(posicion, len(candidatas) - 1)])
        hora = max(hora + (tiempos[actual, siguiente] + escenario.tiempo_servicio_s), primer_fin)
        carga += cargas[siguiente]
        ruta.append(siguiente)
        pendientes[siguiente] = False
        actual = siguiente
    if ruta:
        rutas.append(tuple(ruta))
        topes.append(escenario.capacidad_turno(turno))
    return tuple(rutas), tuple(topes)


def _distancia(distancias: np.ndarray, rutas: tuple[Ruta, ...]) -> float:
    """Distancia total de un conjunto de rutas que salen y vuelven al depósito."""
    return float(sum(distancias[(0, *ruta), (*ruta, 0)].sum() for ruta in rutas))
