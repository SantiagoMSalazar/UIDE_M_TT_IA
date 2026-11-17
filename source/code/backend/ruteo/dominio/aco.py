"""ACO MAX-MIN Ant System con 2-opt intra-ruta y búsqueda local entre rutas para minimizar la distancia por carretera."""
from dataclasses import dataclass

import numpy as np

from ruteo.dominio.busqueda_local import mejorar_entre_rutas
from ruteo.dominio.evaluacion import distancia_ruta_m, fines_de_servicio_s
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
    escenario, n = instancia.escenario, len(instancia.escuelas)
    holgura = escenario.hora_limite_servicio_s - escenario.tiempo_servicio_s
    servibles = escenario.hora_salida_s + tiempos[0] <= holgura
    servibles[0] = False
    solas = tuple((int(nodo),) for nodo in np.flatnonzero(~servibles)[1:])
    azar = np.random.default_rng(parametros.semilla)
    heuristica = (1.0 / np.maximum(distancias, 1.0)) ** parametros.beta
    feromona = np.ones_like(distancias)
    mejor, mejor_distancia = (), np.inf
    for _ in range(parametros.iteraciones):
        pesos = feromona ** parametros.alfa * heuristica
        soluciones = [_construir(pesos, tiempos, servibles, holgura, instancia, azar) for _ in range(parametros.hormigas)]
        rutas = min(soluciones, key=lambda solucion: _distancia(distancias, solucion))
        rutas = tuple(_dos_opt(instancia, ruta) for ruta in rutas)
        if parametros.busqueda_local:
            rutas = mejorar_entre_rutas(distancias, tiempos, escenario, rutas)
        distancia = _distancia(distancias, rutas)
        if distancia < mejor_distancia:
            mejor, mejor_distancia = rutas, distancia
        tau_max = 1.0 / (parametros.rho * mejor_distancia)
        raiz = parametros.p_mejor ** (1.0 / max(n, 1))
        tau_min = tau_max * (1 - raiz) / (max(n / 2 - 1, 1) * raiz)
        feromona *= 1 - parametros.rho
        for ruta in rutas:
            nodos = (0, *ruta, 0)
            feromona[nodos[:-1], nodos[1:]] += 1.0 / distancia
        np.clip(feromona, tau_min, tau_max, out=feromona)
    if parametros.busqueda_local:
        mejor = mejorar_entre_rutas(distancias, tiempos, escenario, tuple(_dos_opt(instancia, ruta) for ruta in mejor))
    return mejor + solas


def _construir(pesos, tiempos, servibles, holgura, instancia: Instancia, azar) -> tuple[Ruta, ...]:
    """Una hormiga llena cada ruta mientras quepan escuelas por Q y hora límite; si ninguna cabe, abre otra."""
    escenario = instancia.escenario
    pendientes, rutas, ruta = servibles.copy(), [], []
    actual, hora = 0, float(escenario.hora_salida_s)
    while pendientes.any():
        candidatas = np.flatnonzero(pendientes & (hora + tiempos[actual] <= holgura))
        if len(ruta) >= escenario.max_escuelas_por_ruta or not len(candidatas):
            rutas.append(tuple(ruta))
            ruta, actual, hora = [], 0, float(escenario.hora_salida_s)
            continue
        acumulado = np.cumsum(pesos[actual, candidatas])
        posicion = np.searchsorted(acumulado, azar.random() * acumulado[-1], side="right")
        siguiente = int(candidatas[min(posicion, len(candidatas) - 1)])
        hora += tiempos[actual, siguiente] + escenario.tiempo_servicio_s
        ruta.append(siguiente)
        pendientes[siguiente] = False
        actual = siguiente
    return tuple(rutas + [tuple(ruta)] if ruta else rutas)


def _dos_opt(instancia: Instancia, ruta: Ruta) -> Ruta:
    """Invierte tramos de la ruta mientras acorten la distancia y el servicio siga dentro de la hora límite."""
    limite, mejorada = instancia.escenario.hora_limite_servicio_s, True
    mejor_distancia = distancia_ruta_m(instancia, ruta)
    while mejorada:
        mejorada = False
        for i in range(len(ruta) - 1):
            for k in range(i + 1, len(ruta)):
                candidata = ruta[:i] + ruta[i : k + 1][::-1] + ruta[k + 1 :]
                distancia = distancia_ruta_m(instancia, candidata)
                if distancia < mejor_distancia - 1e-9 and max(fines_de_servicio_s(instancia, candidata)) <= limite:
                    ruta, mejor_distancia, mejorada = candidata, distancia, True
    return ruta


def _distancia(distancias: np.ndarray, rutas: tuple[Ruta, ...]) -> float:
    """Distancia total de un conjunto de rutas que salen y vuelven al depósito."""
    return float(sum(distancias[(0, *ruta), (*ruta, 0)].sum() for ruta in rutas))
