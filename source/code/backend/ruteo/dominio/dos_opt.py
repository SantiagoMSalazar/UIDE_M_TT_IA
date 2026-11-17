"""2-opt intra-ruta compartido por los algoritmos de ruteo."""
from ruteo.dominio.evaluacion import distancia_ruta_m, fines_de_servicio_s
from ruteo.dominio.modelo import Instancia, Ruta


def dos_opt(instancia: Instancia, ruta: Ruta) -> Ruta:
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
