"""Clarke-Wright paralelo con ahorros para matriz asimétrica y 2-opt intra-ruta, línea base frente a ACO."""
from ruteo.dominio.dos_opt import dos_opt
from ruteo.dominio.evaluacion import fines_de_servicio_s
from ruteo.dominio.modelo import Instancia, Ruta


def resolver_clarke_wright(instancia: Instancia) -> tuple[Ruta, ...]:
    """Une el final de una ruta con el inicio de otra por ahorro descendente si cabe en el camión y la hora límite, y aplica 2-opt."""
    d, escuelas = instancia.distancias_m, instancia.escuelas
    ruta_de = {nodo: (nodo,) for nodo in range(1, len(escuelas) + 1)}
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
            ruta_de.update(dict.fromkeys(unida, unida))
    return tuple(dos_opt(instancia, ruta) for ruta in dict.fromkeys(ruta_de.values()))


def _cabe(instancia: Instancia, ruta: Ruta) -> bool:
    """Indica si los kits de la ruta caben en el camión y termina el servicio de su última escuela antes de la hora límite."""
    escenario = instancia.escenario
    return (
        sum(instancia.kits[nodo - 1] for nodo in ruta) <= escenario.capacidad_camion
        and fines_de_servicio_s(instancia, ruta)[-1] <= escenario.hora_limite_servicio_s
    )
