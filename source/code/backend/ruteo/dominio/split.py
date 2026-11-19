"""Split óptimo: parte permutaciones de escuelas en rutas de distancia mínima que respetan la capacidad y la hora límite."""
import numpy as np

from ruteo.dominio.modelo import Escenario, Ruta


def dividir(
    permutaciones: np.ndarray, distancias: np.ndarray, tiempos: np.ndarray, cargas: np.ndarray, escenario: Escenario
) -> list[tuple[tuple[Ruta, ...], float]]:
    """Camino mínimo sobre cada permutación, donde el tramo i..j es una ruta si sus kits caben en el camión y termina a tiempo."""
    lobos, m = permutaciones.shape
    extendidas = np.hstack([permutaciones, np.zeros((lobos, m), dtype=int)])
    previo, hora, recorrido = np.zeros_like(permutaciones), np.full((lobos, m), float(escenario.hora_salida_s)), np.zeros((lobos, m))
    carga, tramos = np.zeros((lobos, m)), []
    for largo in range(m):
        nodo = extendidas[:, largo : largo + m]
        hora = hora + (tiempos[previo, nodo] + escenario.tiempo_servicio_s)
        recorrido = recorrido + distancias[previo, nodo]
        carga = carga + cargas[nodo]
        cabe = (np.arange(m) + largo < m) & (hora <= escenario.hora_limite_servicio_s) & (carga <= escenario.capacidad_camion)
        if not cabe.any():
            break
        tramos.append(np.where(cabe, recorrido + distancias[nodo, 0], np.inf))
        previo = nodo
    tramos, q = np.array(tramos), len(tramos)
    costo, inicio, filas = np.zeros((lobos, m + 1)), np.zeros((lobos, m + 1), dtype=int), np.arange(lobos)
    for fin in range(m):
        largos = np.arange(min(q, fin + 1))
        candidatos = costo[:, fin - largos] + tramos[largos, :, fin - largos].T
        mejor = np.argmin(candidatos, axis=1)
        costo[:, fin + 1], inicio[:, fin + 1] = candidatos[filas, mejor], fin - largos[mejor]
    return [(_rutas(permutaciones[lobo], inicio[lobo]), float(costo[lobo, m])) for lobo in filas]


def _rutas(permutacion: np.ndarray, inicio: np.ndarray) -> tuple[Ruta, ...]:
    """Reconstruye las rutas siguiendo los inicios de tramo desde el final de la permutación."""
    rutas, fin = [], len(permutacion)
    while fin:
        rutas.append(tuple(int(nodo) for nodo in permutacion[inicio[fin] : fin]))
        fin = inicio[fin]
    return tuple(reversed(rutas))
