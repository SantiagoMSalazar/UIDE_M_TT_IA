"""Entregas por capacidad del camión: divide las escuelas que no caben y programa las rutas por vehículo y día con sus pendientes."""
from dataclasses import dataclass

from ruteo.dominio.evaluacion import distancia_ruta_m, fines_de_servicio_s, planificar_cronograma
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


@dataclass(frozen=True, slots=True)
class Pendiente:
    escuela: Escuela
    kits_pendientes: int


@dataclass(frozen=True, slots=True)
class Programacion:
    rutas: tuple[RutaPlanificada, ...]
    pendientes: tuple[Pendiente, ...]


def dividir_entregas(instancia: Instancia) -> Instancia:
    """Parte cada parada con más kits que el camión en camiones llenos y un resto; las partes comparten la fila de su escuela."""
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


def programar(instancia: Instancia, rutas: tuple[Ruta, ...]) -> Programacion:
    """Asigna las rutas en orden a un vehículo y un día hasta agotar vehículos × días hábiles; lo demás queda pendiente por escuela si le faltan kits."""
    cronograma = planificar_cronograma(len(rutas), instancia.escenario)
    programadas = tuple(
        RutaPlanificada(
            asignacion.ruta, asignacion.dia, asignacion.vehiculo, distancia_ruta_m(instancia, ruta),
            sum(instancia.kits[nodo - 1] for nodo in ruta),
            tuple(
                Entrega(instancia.escuelas[nodo - 1], instancia.kits[nodo - 1], fin)
                for nodo, fin in zip(ruta, fines_de_servicio_s(instancia, ruta))
            ),
        )
        for asignacion, ruta in zip(cronograma, rutas)
    )
    pendientes: dict[str, Pendiente] = {}
    for ruta in rutas[len(cronograma):]:
        for nodo in ruta:
            escuela = instancia.escuelas[nodo - 1]
            anterior = pendientes.get(escuela.amie, Pendiente(escuela, 0)).kits_pendientes
            pendientes[escuela.amie] = Pendiente(escuela, anterior + instancia.kits[nodo - 1])
    return Programacion(
        programadas, tuple(pendientes[amie] for amie in sorted(pendientes) if pendientes[amie].kits_pendientes > 0)
    )
