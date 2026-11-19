"""Clarke-Wright paralelo con ahorros para matriz asimétrica y 2-opt intra-ruta, línea base frente a ACO.

Con flota mixta una unión solo se acepta si las rutas que superan cada capacidad menor de la flota siguen cabiendo en los turnos
(días × vehículos) de los vehículos más grandes, así cada ruta grande tiene un camión que la lleve.
"""
from ruteo.dominio.dos_opt import dos_opt
from ruteo.dominio.evaluacion import fines_de_servicio_s
from ruteo.dominio.modelo import Instancia, Ruta


def resolver_clarke_wright(instancia: Instancia) -> tuple[Ruta, ...]:
    """Une el final de una ruta con el inicio de otra por ahorro descendente si cabe en el camión, la hora límite y los turnos de la flota, y aplica 2-opt."""
    d, escuelas, escenario = instancia.distancias_m, instancia.escuelas, instancia.escenario
    ruta_de = {nodo: (nodo,) for nodo in range(1, len(escuelas) + 1)}
    umbrales = sorted(set(escenario.capacidades))[:-1]
    turnos = {u: escenario.dias_habiles * sum(c > u for c in escenario.capacidades) for u in umbrales}
    grandes = {u: sum(_carga(instancia, ruta) > u for ruta in ruta_de.values()) for u in umbrales}
    servibles = [nodo for nodo in ruta_de if _cabe(instancia, (nodo,))]
    ahorros = sorted(
        (-ahorro, escuelas[i - 1].amie, escuelas[j - 1].amie, i, j)
        for i in servibles
        for j in servibles
        if i != j and (ahorro := d[0][i] + d[j][0] - d[i][j]) > 0
    )
    for *_, i, j in ahorros:
        izquierda, derecha = ruta_de[i], ruta_de[j]
        unida = izquierda + derecha
        if izquierda != derecha and izquierda[-1] == i and derecha[0] == j and _cabe(instancia, unida):
            nuevas = {u: grandes[u] + _cambio_de_grandes(instancia, u, izquierda, derecha) for u in umbrales}
            if all(nuevas[u] <= max(turnos[u], grandes[u]) for u in umbrales):
                grandes = nuevas
                ruta_de.update(dict.fromkeys(unida, unida))
    return tuple(dos_opt(instancia, ruta) for ruta in dict.fromkeys(ruta_de.values()))


def _cabe(instancia: Instancia, ruta: Ruta) -> bool:
    """Indica si los kits de la ruta caben en el camión más grande y termina el servicio de su última escuela antes de la hora límite."""
    escenario = instancia.escenario
    return (
        _carga(instancia, ruta) <= escenario.capacidad_camion
        and fines_de_servicio_s(instancia, ruta)[-1] <= escenario.hora_limite_servicio_s
    )


def _carga(instancia: Instancia, ruta: Ruta) -> int:
    """Kits que lleva la ruta."""
    return sum(instancia.kits[nodo - 1] for nodo in ruta)


def _cambio_de_grandes(instancia: Instancia, umbral: int, izquierda: Ruta, derecha: Ruta) -> int:
    """Cuántas rutas de más de `umbral` kits suma o resta unir las dos rutas."""
    a, b = _carga(instancia, izquierda), _carga(instancia, derecha)
    return (a + b > umbral) - (a > umbral) - (b > umbral)
