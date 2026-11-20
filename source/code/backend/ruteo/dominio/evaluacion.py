"""Evaluador de factibilidad compartido por todos los algoritmos y cronograma por días."""
from bisect import bisect_left
from collections import Counter
from collections.abc import Sequence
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


def salida_ruta_s(instancia: Instancia, ruta: Ruta) -> float:
    """Hora de salida de la ruta desde el depósito: la de la bodega o, si así llegaría a la primera escuela antes del inicio de las visitas, la justa para llegar al inicio."""
    escenario = instancia.escenario
    viaje = instancia.tiempos_s[0][ruta[0]] if ruta else 0.0
    return float(max(escenario.hora_salida_s, escenario.hora_inicio_visita_s - viaje))


def fines_de_servicio_s(instancia: Instancia, ruta: Ruta) -> list[float]:
    """Hora, en segundos desde medianoche, en que termina el servicio de cada escuela si la ruta sale a `salida_ruta_s`: ningún servicio empieza antes del inicio de las visitas y entre escuelas no hay esperas."""
    escenario = instancia.escenario
    primer_fin = float(escenario.hora_inicio_visita_s + escenario.tiempo_servicio_s)
    hora, anterior, fines = float(escenario.hora_salida_s), 0, []
    for nodo in ruta:
        hora = max(hora + (instancia.tiempos_s[anterior][nodo] + escenario.tiempo_servicio_s), primer_fin)
        fines.append(hora)
        anterior = nodo
    return fines


def evaluar(instancia: Instancia, rutas: tuple[Ruta, ...]) -> Evaluacion:
    """Calcula la distancia total y reporta cada restricción incumplida, sin ocultar ninguna; la carga se compara con el vehículo asignado o, si no tiene, con el mayor."""
    escuelas, escenario = instancia.escuelas, instancia.escenario
    cargas = [sum(instancia.kits[nodo - 1] for nodo in ruta if 1 <= nodo <= len(escuelas)) for ruta in rutas]
    capacidad = {a.ruta: escenario.capacidades[a.vehiculo - 1] for a in planificar_cronograma(len(rutas), escenario, cargas)}
    incumplimientos: list[str] = []
    for numero, ruta in enumerate(rutas, start=1):
        incumplimientos += _incumplimientos_de_ruta(instancia, numero, ruta, capacidad.get(numero, escenario.capacidad_camion))
    visitas = Counter(nodo for ruta in rutas for nodo in ruta)
    for nodo, escuela in enumerate(escuelas, start=1):
        if visitas[nodo] == 0:
            incumplimientos.append(f"la escuela {escuela.amie} no se visita")
        elif visitas[nodo] > 1:
            incumplimientos.append(f"la escuela {escuela.amie} se visita {visitas[nodo]} veces")
    validas = [ruta for ruta in rutas if all(1 <= nodo <= len(escuelas) for nodo in ruta)]
    distancia = sum(distancia_ruta_m(instancia, ruta) for ruta in validas)
    return Evaluacion(tuple(rutas), distancia, tuple(incumplimientos))


def planificar_cronograma(numero_rutas: int, escenario: Escenario, cargas: Sequence[int] = ()) -> tuple[Asignacion, ...]:
    """Da a las rutas un día (1..D) y un vehículo, uno por día, que las lleve; las que no entran no se asignan. Sale ordenado por día y vehículo.

    La clase de una ruta es la menor capacidad de la flota que la lleva; la que supera al más grande cuenta como si lo llenara, para que `evaluar`
    la reporte. Primero se eligen las rutas de mayor a menor carga (a igual carga, en orden) mientras todas sigan cabiendo en los turnos de su
    clase o mayores, así los turnos escasos llevan la mayor cantidad de kits; después se ubican de la clase mayor a la menor y de mayor a menor
    carga, cada una en el primer día con un vehículo libre que la lleve, el más chico. Sin cargas, o con cargas iguales y flota homogénea, las
    primeras K × D rutas van en orden día 1 vehículos 1..K, día 2…
    """
    clases = sorted(set(escenario.capacidades))
    turnos = [escenario.dias_habiles * sum(capacidad >= clase for capacidad in escenario.capacidades) for clase in clases]
    carga = [cargas[indice] if cargas else 0 for indice in range(numero_rutas)]
    ocupados, elegidas = [0] * len(clases), []
    for indice in sorted(range(numero_rutas), key=lambda indice: -carga[indice]):
        clase = bisect_left(clases, min(carga[indice], escenario.capacidad_camion))
        if all(ocupados[menor] < turnos[menor] for menor in range(clase + 1)):
            ocupados[: clase + 1] = [ocupado + 1 for ocupado in ocupados[: clase + 1]]
            elegidas.append((-clase, -carga[indice], indice))
    libres = [sorted((capacidad, vehiculo) for vehiculo, capacidad in enumerate(escenario.capacidades, start=1)) for _ in range(escenario.dias_habiles)]
    asignaciones = []
    for menos_clase, _, indice in sorted(elegidas):
        capacidad = clases[-menos_clase]
        dia = next(dia for dia, vehiculos in enumerate(libres) if vehiculos and vehiculos[-1][0] >= capacidad)
        _, vehiculo = libres[dia].pop(bisect_left(libres[dia], (capacidad,)))
        asignaciones.append(Asignacion(indice + 1, dia + 1, vehiculo))
    return tuple(sorted(asignaciones, key=lambda asignacion: (asignacion.dia, asignacion.vehiculo)))


def _incumplimientos_de_ruta(instancia: Instancia, numero: int, ruta: Ruta, capacidad: int) -> list[str]:
    """Restricciones propias de una ruta: no vacía, nodos válidos, carga dentro de la capacidad de su vehículo y fin del servicio a la hora límite o antes (el inicio de las visitas lo garantiza `fines_de_servicio_s`)."""
    escenario, escuelas = instancia.escenario, instancia.escuelas
    if not ruta:
        return [f"la ruta {numero} está vacía"]
    invalidos = [nodo for nodo in ruta if not 1 <= nodo <= len(escuelas)]
    if invalidos:
        return [f"la ruta {numero} contiene el nodo {nodo}, que no es una escuela" for nodo in invalidos]
    resultado = []
    carga = sum(instancia.kits[nodo - 1] for nodo in ruta)
    if carga > capacidad:
        resultado.append(f"la ruta {numero} lleva {carga} kits y la capacidad es {capacidad}")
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
