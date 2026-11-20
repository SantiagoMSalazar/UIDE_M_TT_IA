"""Split óptimo: parte permutaciones de escuelas en rutas de distancia mínima que respetan la capacidad y la hora límite.

Con flota mixta las rutas siguen el ciclo fijo de los turnos (día 1 vehículos 1..K, día 2…) y cada una cabe en la capacidad de su turno.
Cada turno usado, con ruta o saltado sin ella, cuesta más que cualquier distancia: primero se usan los menos turnos, para que las rutas entren en
los días hábiles, y después la menor distancia. Con flota homogénea no hay turnos que contar y se minimiza solo la distancia, como siempre.
"""
import numpy as np

from ruteo.dominio.modelo import Escenario, Ruta


def dividir(
    permutaciones: np.ndarray, distancias: np.ndarray, tiempos: np.ndarray, cargas: np.ndarray, escenario: Escenario
) -> list[tuple[tuple[Ruta, ...], float]]:
    """Camino mínimo sobre cada permutación, donde el tramo i..j es una ruta si sus kits caben en el camión y termina a tiempo."""
    partidas = _partir(permutaciones, distancias, tiempos, cargas, escenario, (escenario.capacidad_camion,))
    return [(rutas, costo) for rutas, _, costo in partidas]


def dividir_por_turnos(
    permutaciones: np.ndarray, distancias: np.ndarray, tiempos: np.ndarray, cargas: np.ndarray, escenario: Escenario
) -> list[tuple[tuple[Ruta, ...], tuple[int, ...], float]]:
    """Como `dividir`, pero cada ruta cabe en la capacidad de su turno; devuelve las rutas, sus capacidades y la distancia."""
    capacidades = escenario.capacidades if len(set(escenario.capacidades)) > 1 else (escenario.capacidad_camion,)
    return _partir(permutaciones, distancias, tiempos, cargas, escenario, capacidades)


def _partir(
    permutaciones: np.ndarray, distancias: np.ndarray, tiempos: np.ndarray, cargas: np.ndarray, escenario: Escenario,
    patron: tuple[int, ...],
) -> list[tuple[tuple[Ruta, ...], tuple[int, ...], float]]:
    """Camino mínimo por permutación con un estado por turno del ciclo `patron`; con más de un turno, cada turno usado cuesta más que cualquier distancia.

    Cada tramo sale más tarde si llegaría a su primera escuela antes del inicio de las visitas; las demás se acumulan sin esperas.
    """
    lobos, m = permutaciones.shape
    p, castigo = len(patron), 2 * (m + 1) * float(np.max(distancias, initial=0.0)) + 1
    por_ruta = castigo if p > 1 else 0.0
    extendidas = np.hstack([permutaciones, np.zeros((lobos, m), dtype=int)])
    previo, hora, recorrido = np.zeros_like(permutaciones), np.full((lobos, m), float(escenario.hora_salida_s)), np.zeros((lobos, m))
    carga, tramos = np.zeros((lobos, m)), []
    primer_fin = escenario.hora_inicio_visita_s + escenario.tiempo_servicio_s
    for largo in range(m):
        nodo = extendidas[:, largo : largo + m]
        hora = np.maximum(hora + (tiempos[previo, nodo] + escenario.tiempo_servicio_s), primer_fin)
        recorrido = recorrido + distancias[previo, nodo]
        carga = carga + cargas[nodo]
        a_tiempo = (np.arange(m) + largo < m) & (hora <= escenario.hora_limite_servicio_s)
        if not (a_tiempo & (carga <= max(patron))).any():
            break
        tramos.append([np.where(a_tiempo & (carga <= tope), recorrido + distancias[nodo, 0], np.inf) for tope in patron])
        previo = nodo
    q = len(tramos)
    tramos = np.array(tramos, dtype=float).reshape(q, p, lobos, m).transpose(1, 0, 2, 3)
    costo, filas = np.full((lobos, m + 1, p), np.inf), np.arange(lobos)
    inicio, salto = np.zeros((lobos, m + 1, p), dtype=int), np.zeros((lobos, m + 1, p), dtype=bool)
    costo[:, 0, 0] = 0.0
    _saltar(costo, salto, 0, castigo)
    for fin in range(m):
        largos = np.arange(min(q, fin + 1))
        for turno in range(p):
            candidatos = costo[:, fin - largos, turno] + tramos[turno, largos, :, fin - largos].T + por_ruta
            mejor = np.argmin(candidatos, axis=1)
            costo[:, fin + 1, (turno + 1) % p], inicio[:, fin + 1, (turno + 1) % p] = candidatos[filas, mejor], fin - largos[mejor]
        _saltar(costo, salto, fin + 1, castigo)
    return [_rutas(permutaciones[lobo], inicio[lobo], salto[lobo], costo[lobo, m], tramos[:, :, lobo], patron) for lobo in filas]


def _saltar(costo: np.ndarray, salto: np.ndarray, columna: int, castigo: float) -> None:
    """Deja pasar al turno siguiente sin ruta, con su castigo, donde eso abarata el estado de la columna."""
    p = costo.shape[2]
    for _ in range(p - 1):
        for turno in range(p):
            candidato = costo[:, columna, turno - 1] + castigo
            mejora = candidato < costo[:, columna, turno]
            costo[mejora, columna, turno], salto[mejora, columna, turno] = candidato[mejora], True


def _rutas(
    permutacion: np.ndarray, inicio: np.ndarray, salto: np.ndarray, costo_final: np.ndarray, tramos: np.ndarray, patron: tuple[int, ...]
) -> tuple[tuple[Ruta, ...], tuple[int, ...], float]:
    """Reconstruye rutas, capacidades y distancia desde el final de la permutación, siguiendo los inicios de tramo y los saltos de turno."""
    p, fin, turno, partes = len(patron), len(permutacion), int(np.argmin(costo_final)), []
    while fin:
        if salto[fin, turno]:
            turno = (turno - 1) % p
            continue
        origen, desde = (turno - 1) % p, int(inicio[fin, turno])
        partes.append((tuple(int(nodo) for nodo in permutacion[desde:fin]), patron[origen], tramos[origen, fin - desde - 1, desde]))
        fin, turno = desde, origen
    distancia = 0.0
    for _, _, tramo in reversed(partes):
        distancia += float(tramo)
    return tuple(ruta for ruta, _, _ in reversed(partes)), tuple(tope for _, tope, _ in reversed(partes)), distancia
