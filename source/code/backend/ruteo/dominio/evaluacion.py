"""Evaluador de factibilidad compartido por todos los algoritmos y cronograma por días."""
from collections import Counter
from dataclasses import dataclass

from ruteo.dominio.modelo import Escenario, Instancia, Ruta


@dataclass(frozen=True, slots=True)
class Evaluacion:
    rutas: tuple[Ruta, ...]
    distancia_total_m: float
    incumplimientos: tuple[str, ...]

    @property
    def factible(self) -> bool:
        """Indica si la solución cumple todas las restricciones."""
        return not self.incumplimientos


@dataclass(frozen=True, slots=True)
class Asignacion:
    ruta: int
    dia: int
    vehiculo: int


def distancia_ruta_m(instancia: Instancia, ruta: Ruta) -> float:
    """Distancia de salir del depósito, visitar la ruta en orden y volver."""
    nodos = (0, *ruta, 0)
    return sum(instancia.distancias_m[a][b] for a, b in zip(nodos, nodos[1:]))


def fines_de_servicio_s(instancia: Instancia, ruta: Ruta) -> list[float]:
    """Hora, en segundos desde medianoche, en que termina el servicio de cada escuela de la ruta."""
    escenario = instancia.escenario
    hora, anterior, fines = float(escenario.hora_salida_s), 0, []
    for nodo in ruta:
        hora += instancia.tiempos_s[anterior][nodo] + escenario.tiempo_servicio_s
        fines.append(hora)
        anterior = nodo
    return fines


def evaluar(instancia: Instancia, rutas: tuple[Ruta, ...]) -> Evaluacion:
    """Calcula la distancia total y reporta cada restricción incumplida, sin ocultar ninguna."""
    escenario, escuelas = instancia.escenario, instancia.escuelas
    incumplimientos: list[str] = []
    for numero, ruta in enumerate(rutas, start=1):
        incumplimientos += _incumplimientos_de_ruta(instancia, numero, ruta)
    visitas = Counter(nodo for ruta in rutas for nodo in ruta)
    for nodo, escuela in enumerate(escuelas, start=1):
        if visitas[nodo] == 0:
            incumplimientos.append(f"la escuela {escuela.amie} no se visita")
        elif visitas[nodo] > 1:
            incumplimientos.append(f"la escuela {escuela.amie} se visita {visitas[nodo]} veces")
    if len(rutas) > escenario.max_rutas:
        incumplimientos.append(
            f"se usan {len(rutas)} rutas y el máximo es {escenario.max_rutas} "
            f"({escenario.vehiculos} vehículos x {escenario.dias_habiles} días)"
        )
    validas = [ruta for ruta in rutas if all(1 <= nodo <= len(escuelas) for nodo in ruta)]
    distancia = sum(distancia_ruta_m(instancia, ruta) for ruta in validas)
    return Evaluacion(tuple(rutas), distancia, tuple(incumplimientos))


def planificar_cronograma(numero_rutas: int, escenario: Escenario) -> tuple[Asignacion, ...]:
    """Reparte las rutas en orden: un vehículo por ruta y como máximo K rutas por día."""
    return tuple(
        Asignacion(indice + 1, indice // escenario.vehiculos + 1, indice % escenario.vehiculos + 1)
        for indice in range(numero_rutas)
    )


def _incumplimientos_de_ruta(instancia: Instancia, numero: int, ruta: Ruta) -> list[str]:
    """Restricciones propias de una ruta: no vacía, nodos válidos, máximo Q escuelas y hora límite."""
    escenario, escuelas = instancia.escenario, instancia.escuelas
    if not ruta:
        return [f"la ruta {numero} está vacía"]
    invalidos = [nodo for nodo in ruta if not 1 <= nodo <= len(escuelas)]
    if invalidos:
        return [f"la ruta {numero} contiene el nodo {nodo}, que no es una escuela" for nodo in invalidos]
    resultado = []
    if len(ruta) > escenario.max_escuelas_por_ruta:
        resultado.append(
            f"la ruta {numero} visita {len(ruta)} escuelas y el máximo es {escenario.max_escuelas_por_ruta}"
        )
    for nodo, fin in zip(ruta, fines_de_servicio_s(instancia, ruta)):
        if fin > escenario.hora_limite_servicio_s:
            resultado.append(
                f"la ruta {numero} termina el servicio en la escuela {escuelas[nodo - 1].amie} "
                f"a las {_reloj(fin)}, después de las {_reloj(escenario.hora_limite_servicio_s)}"
            )
            break
    return resultado


def _reloj(segundos: float) -> str:
    """Formatea segundos desde medianoche como HH:MM."""
    minutos = int(segundos) // 60
    return f"{minutos // 60:02d}:{minutos % 60:02d}"
