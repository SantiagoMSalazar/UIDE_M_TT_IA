"""Entregas por capacidad de la flota: divide las escuelas que no caben y programa las rutas por vehículo y día con sus pendientes."""
from dataclasses import dataclass

from ruteo.dominio.evaluacion import distancia_ruta_m, fines_de_servicio_s, planificar_cronograma, salida_ruta_s
from ruteo.dominio.modelo import Escuela, Instancia, Ruta


@dataclass(frozen=True, slots=True)
class Entrega:
    escuela: Escuela
    kits: int
    fin_servicio_s: float


@dataclass(frozen=True, slots=True)
class RutaPlanificada:
    numero: int
    dia: int
    vehiculo: int
    distancia_m: float
    carga: int
    entregas: tuple[Entrega, ...]
    salida_s: float


@dataclass(frozen=True, slots=True)
class Pendiente:
    escuela: Escuela
    kits_pendientes: int


@dataclass(frozen=True, slots=True)
class Programacion:
    rutas: tuple[RutaPlanificada, ...]
    pendientes: tuple[Pendiente, ...]


def dividir_entregas(instancia: Instancia) -> Instancia:
    """Parte cada parada con más kits que el camión más grande de la flota en camiones llenos y un resto; las partes comparten la fila de su escuela."""
    capacidad = instancia.escenario.capacidad_camion
    origen, kits = [0], []
    for nodo, cantidad in enumerate(instancia.kits, start=1):
        llenos, resto = divmod(cantidad, capacidad)
        partes = [capacidad] * llenos + ([resto] if resto or not llenos else [])
        origen += [nodo] * len(partes)
        kits += partes
    return Instancia(
        instancia.deposito,
        tuple(instancia.escuelas[nodo - 1] for nodo in origen[1:]),
        tuple(tuple(instancia.distancias_m[a][b] for b in origen) for a in origen),
        tuple(tuple(instancia.tiempos_s[a][b] for b in origen) for a in origen),
        instancia.escenario,
        tuple(kits),
    )


def en_ventana_pct(programacion: Programacion, hora_limite_s: int) -> float:
    """Porcentaje de las paradas programadas cuyo servicio termina a lo sumo a la hora límite; sin paradas, 0."""
    fines = [entrega.fin_servicio_s for ruta in programacion.rutas for entrega in ruta.entregas]
    return 100 * sum(fin <= hora_limite_s for fin in fines) / len(fines) if fines else 0.0


def programar(instancia: Instancia, rutas: tuple[Ruta, ...]) -> Programacion:
    """Da a cada ruta un vehículo y un día con `planificar_cronograma`, su hora de salida y las numera por día y vehículo; lo que no entra queda pendiente por escuela si le faltan kits."""
    cargas = [sum(instancia.kits[nodo - 1] for nodo in ruta) for ruta in rutas]
    cronograma = planificar_cronograma(len(rutas), instancia.escenario, cargas)
    programadas = tuple(
        RutaPlanificada(
            numero, asignacion.dia, asignacion.vehiculo, distancia_ruta_m(instancia, ruta), cargas[asignacion.ruta - 1],
            tuple(
                Entrega(instancia.escuelas[nodo - 1], instancia.kits[nodo - 1], fin)
                for nodo, fin in zip(ruta, fines_de_servicio_s(instancia, ruta))
            ),
            salida_ruta_s(instancia, ruta),
        )
        for numero, asignacion in enumerate(cronograma, start=1)
        for ruta in (rutas[asignacion.ruta - 1],)
    )
    asignadas = {asignacion.ruta for asignacion in cronograma}
    pendientes: dict[str, Pendiente] = {}
    for ruta in (ruta for numero, ruta in enumerate(rutas, start=1) if numero not in asignadas):
        for nodo in ruta:
            escuela = instancia.escuelas[nodo - 1]
            anterior = pendientes.get(escuela.amie, Pendiente(escuela, 0)).kits_pendientes
            pendientes[escuela.amie] = Pendiente(escuela, anterior + instancia.kits[nodo - 1])
    return Programacion(
        programadas, tuple(pendientes[amie] for amie in sorted(pendientes) if pendientes[amie].kits_pendientes > 0)
    )
