"""Búsqueda local entre rutas (relocate y swap) con evaluación por diferencias."""
import numpy as np

from ruteo.dominio.modelo import Escenario, Ruta


def mejorar_entre_rutas(
    distancias: np.ndarray, tiempos: np.ndarray, cargas: np.ndarray, escenario: Escenario, rutas
) -> tuple[Ruta, ...]:
    """Aplica relocates y swaps mientras acorten la distancia total sin pasar la capacidad del camión (kits por nodo) ni la hora límite."""
    return mejorar_con_capacidades(distancias, tiempos, cargas, escenario, rutas, (escenario.capacidad_camion,) * len(rutas))[0]


def mejorar_con_capacidades(
    distancias: np.ndarray, tiempos: np.ndarray, cargas: np.ndarray, escenario: Escenario, rutas, capacidades
) -> tuple[tuple[Ruta, ...], tuple[int, ...]]:
    """Como `mejorar_entre_rutas`, pero cada ruta tiene su propia capacidad; devuelve las rutas no vacías con sus capacidades."""
    viaje = np.array(tiempos, dtype=float)
    viaje[:, 0] = 0.0
    pares = [(list(ruta), capacidad) for ruta, capacidad in zip(rutas, capacidades) if ruta]
    rutas, topes = [ruta for ruta, _ in pares], np.array([capacidad for _, capacidad in pares], dtype=int)
    while _aplicar_mejores_movimientos(np.asarray(distancias, dtype=float), viaje, np.asarray(cargas), escenario, rutas, topes):
        topes = topes[[bool(ruta) for ruta in rutas]]
        rutas = [ruta for ruta in rutas if ruta]
    return tuple(tuple(ruta) for ruta in rutas), tuple(int(tope) for tope in topes)


def _aplicar_mejores_movimientos(
    d: np.ndarray, t: np.ndarray, k: np.ndarray, escenario: Escenario, rutas: list[list[int]], capacidad: np.ndarray
) -> bool:
    """Aplica, de mayor a menor ahorro, los relocates y swaps que caben en la capacidad de cada ruta y no tocan una ruta ya cambiada en esta pasada.

    El fin de una ruta suma el retraso de su salida, que depende de su primera escuela; si un movimiento cambia la primera escuela, se usa el retraso
    de la nueva.
    """
    largos = np.array([len(ruta) for ruta in rutas])
    nodos = np.array([nodo for ruta in rutas for nodo in ruta])
    ruta_de = np.repeat(np.arange(len(rutas)), largos)
    posicion = np.concatenate([np.arange(largo) for largo in largos])
    previo = np.array([nodo for ruta in rutas for nodo in [0, *ruta[:-1]]])
    siguiente = np.array([nodo for ruta in rutas for nodo in [*ruta[1:], 0]])
    origen = np.array([nodo for ruta in rutas for nodo in [0, *ruta]])
    destino = np.array([nodo for ruta in rutas for nodo in [*ruta, 0]])
    ruta_arco = np.repeat(np.arange(len(rutas)), largos + 1)
    posicion_arco = np.concatenate([np.arange(largo + 1) for largo in largos])
    servicio, limite = escenario.tiempo_servicio_s, escenario.hora_limite_servicio_s
    fin = escenario.hora_salida_s + servicio * largos + np.bincount(ruta_arco, t[origen, destino])
    retraso = np.maximum(0.0, escenario.hora_inicio_visita_s - (escenario.hora_salida_s + t[0]))
    retraso[0] = 0.0
    primera = np.array([ruta[0] for ruta in rutas])
    nueva_primera = np.where(posicion == 0, siguiente, primera[ruta_de])
    carga = np.bincount(ruta_de, k[nodos], minlength=len(rutas))
    quitar_d = d[previo, siguiente] - d[previo, nodos] - d[nodos, siguiente]
    quitar_t = t[previo, siguiente] - t[previo, nodos] - t[nodos, siguiente] - servicio
    x, u, v = nodos[:, None], origen[None, :], destino[None, :]
    poner_d = d[u, x] + d[x, v] - d[u, v]
    poner_t = t[u, x] + t[x, v] - t[u, v] + servicio
    misma = ruta_de[:, None] == ruta_arco[None, :]
    fin_sin = fin[ruta_de] + quitar_t
    al_frente = posicion_arco[None, :] == 0
    fin_misma = fin_sin[:, None] + retraso[np.where(al_frente, x, nueva_primera[:, None])] + poner_t
    fin_destino = fin[ruta_arco][None, :] + retraso[np.where(al_frente, x, primera[ruta_arco][None, :])] + poner_t
    valido_relocate = np.where(
        misma,
        (u != x) & (v != x) & (fin_misma <= limite),
        ((fin_sin + retraso[nueva_primera]) <= limite)[:, None] & (fin_destino <= limite)
        & (carga[ruta_arco][None, :] + k[nodos][:, None] <= capacidad[ruta_arco][None, :]),
    )
    ahorro_relocate = np.where(valido_relocate, quitar_d[:, None] + poner_d, np.inf)
    p, s, y = previo[:, None], siguiente[:, None], nodos[None, :]
    cambio_d = d[p, y] + d[y, s] - d[p, x] - d[x, s]
    primera_cambio = np.where((posicion == 0)[:, None], y, primera[ruta_de][:, None])
    fin_cambio = (fin[ruta_de][:, None] + retraso[primera_cambio] + t[p, y] + t[y, s] - t[p, x] - t[x, s]) <= limite
    cabe_cambio = (carga[ruta_de] - k[nodos])[:, None] + k[nodos][None, :] <= capacidad[ruta_de][:, None]
    valido_swap = (ruta_de[:, None] < ruta_de[None, :]) & fin_cambio & fin_cambio.T & cabe_cambio & cabe_cambio.T
    ahorro_swap = np.where(valido_swap, cambio_d + cambio_d.T, np.inf)
    ahorros = np.concatenate([ahorro_relocate.ravel(), ahorro_swap.ravel()])
    mejoras = np.flatnonzero(ahorros < -1e-6)
    tocadas: set[int] = set()
    for indice in mejoras[np.argsort(ahorros[mejoras], kind="stable")]:
        es_swap = indice >= ahorro_relocate.size
        i, b = divmod(int(indice - es_swap * ahorro_relocate.size), len(nodos) if es_swap else len(origen))
        afectadas = {int(ruta_de[i]), int(ruta_de[b] if es_swap else ruta_arco[b])}
        if afectadas & tocadas:
            continue
        tocadas |= afectadas
        if es_swap:
            rutas[ruta_de[i]][posicion[i]], rutas[ruta_de[b]][posicion[b]] = int(nodos[b]), int(nodos[i])
        else:
            rutas[ruta_de[i]][posicion[i]] = -1
            rutas[ruta_arco[b]].insert(posicion_arco[b], int(nodos[i]))
            rutas[ruta_de[i]].remove(-1)
    return bool(tocadas)
