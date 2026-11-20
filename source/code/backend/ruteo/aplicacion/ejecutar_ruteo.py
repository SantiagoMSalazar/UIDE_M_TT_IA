"""Caso de uso: arma la instancia con las escuelas registradas y la matriz de OSRM, la divide por capacidad, la resuelve con ACO, la programa y guarda la ejecución."""
from collections.abc import Sequence
from dataclasses import replace
from time import perf_counter

from ruteo.aplicacion.puertos import (
    Ejecucion, ErrorFuenteMatriz, EscuelasSinAcceso, FuenteMatriz, Parada, Pospuesta, RepositorioEjecuciones,
    RepositorioEscuelas, RutaProgramada, VehiculoEjecucion, ViaEjecucion,
)
from ruteo.aplicacion.vias import AplicarVelocidades, Velocidades
from ruteo.dominio.aco import ParametrosAco, resolver_aco
from ruteo.dominio.bodegas import Bodega
from ruteo.dominio.entregas import Programacion, dividir_entregas, programar
from ruteo.dominio.evaluacion import evaluar
from ruteo.dominio.modelo import Escenario, Instancia, Punto
from ruteo.dominio.tiempos import tiempos_seguros
from ruteo.dominio.vehiculos import Vehiculo


class SinEscuelasRegistradas(Exception):
    pass


class SinVehiculosDisponibles(Exception):
    pass


def flota_disponible(vehiculos: Sequence[Vehiculo]) -> tuple[VehiculoEjecucion, ...]:
    """Copia los vehículos disponibles en orden de id, numerados 1..K; sin ninguno lanza SinVehiculosDisponibles."""
    disponibles = sorted((v for v in vehiculos if v.disponible), key=lambda v: v.id)
    if not disponibles:
        raise SinVehiculosDisponibles("Registra al menos un vehículo disponible antes de ejecutar.")
    return tuple(
        VehiculoEjecucion(numero, v.nombre, v.tipo, v.placa, v.conductor, v.capacidad_kits)
        for numero, v in enumerate(disponibles, start=1)
    )


def escenario_de_flota(escenario: Escenario, flota: Sequence[VehiculoEjecucion]) -> Escenario:
    """Escenario con un vehículo por miembro de la flota y su capacidad, con los días, horarios, velocidad segura y margen del escenario dado."""
    return Escenario(
        len(flota), escenario.dias_habiles, tiempo_servicio_s=escenario.tiempo_servicio_s,
        hora_salida_s=escenario.hora_salida_s, hora_inicio_visita_s=escenario.hora_inicio_visita_s,
        hora_limite_servicio_s=escenario.hora_limite_servicio_s,
        capacidades=tuple(v.capacidad_kits for v in flota), velocidad_segura_kmh=escenario.velocidad_segura_kmh,
        margen_contratiempos_pct=escenario.margen_contratiempos_pct,
    )


def rutas_programadas(programacion: Programacion) -> tuple[RutaProgramada, ...]:
    """Convierte las rutas programadas en las que se guardan: número, día, vehículo, distancia, paradas con fin de servicio en segundos enteros y kits, carga y salida en segundos enteros."""
    return tuple(
        RutaProgramada(
            ruta.numero, ruta.dia, ruta.vehiculo, ruta.distancia_m,
            tuple(Parada(e.escuela, int(e.fin_servicio_s), e.kits) for e in ruta.entregas), ruta.carga, int(ruta.salida_s),
        )
        for ruta in programacion.rutas
    )


def armar_instancia(
    repositorio: RepositorioEscuelas, fuente: FuenteMatriz, deposito: Punto, escenario: Escenario,
    velocidades: AplicarVelocidades, posponer: bool = False,
) -> tuple[Instancia, Velocidades, tuple[Pospuesta, ...]]:
    """Arma la instancia con las escuelas registradas y la matriz desde el depósito pedida con las velocidades de las vías aplicadas; los tiempos van a la velocidad segura y con el margen del escenario. Si las vías dejan escuelas sin ruta con el depósito lanza EscuelasSinAcceso; con posponer, las aparta como pospuestas (su demanda y los corredores cerrados) y arma la instancia con las alcanzables, salvo que no quede ninguna."""
    escuelas = repositorio.listar()
    if not escuelas:
        raise SinEscuelasRegistradas(
            "no hay escuelas PAE registradas; impórtelas con manage.py importar_instituciones"
        )
    pospuestas: tuple[Pospuesta, ...] = ()
    with velocidades.aplicadas() as aplicadas:
        try:
            distancias, tiempos = fuente.obtener([deposito, *(escuela.ubicacion for escuela in escuelas)], aplicadas.version)
        except ErrorFuenteMatriz as error:
            if not error.inaccesibles:
                raise
            cerrados = tuple(c for c in aplicadas.corredores if c.estado_efectivo == "CERRADA")
            aisladas = tuple(escuelas[i - 1] for i in error.inaccesibles)
            if not posponer or len(aisladas) == len(escuelas):
                raise EscuelasSinAcceso(aisladas, cerrados) from error
            corredores = tuple(ViaEjecucion(c.id_ecu911, c.descripcion, c.estado_efectivo) for c in cerrados)
            pospuestas = tuple(Pospuesta(escuela, escuela.demanda, corredores) for escuela in aisladas)
            escuelas = tuple(e for i, e in enumerate(escuelas, start=1) if i not in error.inaccesibles)
            distancias, tiempos = fuente.obtener([deposito, *(escuela.ubicacion for escuela in escuelas)], aplicadas.version)
    tiempos = tiempos_seguros(distancias, tiempos, escenario.velocidad_segura_kmh, escenario.margen_contratiempos_pct)
    return Instancia(deposito, escuelas, distancias, tiempos, escenario), aplicadas, pospuestas


class EjecutarRuteo:
    def __init__(
        self, repositorio: RepositorioEscuelas, fuente: FuenteMatriz, ejecuciones: RepositorioEjecuciones, deposito: Punto,
        velocidades: AplicarVelocidades,
    ) -> None:
        """Recibe los repositorios de escuelas y ejecuciones, la fuente de matrices, el depósito y la aplicación de velocidades."""
        self._repositorio = repositorio
        self._fuente = fuente
        self._ejecuciones = ejecuciones
        self._deposito = deposito
        self._velocidades = velocidades

    def ejecutar(
        self, escenario: Escenario, parametros: ParametrosAco, bodega: Bodega | None = None, usuario_id: int | None = None,
        flota: tuple[VehiculoEjecucion, ...] = (),
    ) -> Ejecucion:
        """Con flota, usa un vehículo por miembro con su capacidad en lugar de los del escenario; pospone las escuelas sin ruta por las vías cerradas, divide las que no caben, resuelve con ACO saliendo de la bodega a su hora (o del depósito), programa las rutas por vehículo y día y guarda la ejecución con sus kits, pendientes, pospuestas, estado de vías, dueño, bodega y flota; la devuelve con su id."""
        inicio = perf_counter()
        if flota:
            escenario = escenario_de_flota(escenario, flota)
        deposito = self._deposito if bodega is None else bodega.ubicacion
        if bodega is not None:
            escenario = replace(escenario, hora_salida_s=bodega.hora_salida_s)
        instancia, velocidades, pospuestas = armar_instancia(
            self._repositorio, self._fuente, deposito, escenario, self._velocidades, posponer=True,
        )
        instancia = dividir_entregas(instancia)
        evaluacion = evaluar(instancia, resolver_aco(instancia, parametros))
        programacion = programar(instancia, evaluacion.rutas)
        rutas = rutas_programadas(programacion)
        ejecucion = Ejecucion(
            escenario, parametros, evaluacion.factible, sum(ruta.distancia_m for ruta in rutas),
            perf_counter() - inicio, evaluacion.incumplimientos, rutas,
            vias=tuple(ViaEjecucion(c.id_ecu911, c.descripcion, c.estado_efectivo) for c in velocidades.corredores),
            version_velocidades=velocidades.version, usuario_id=usuario_id, bodega=bodega,
            pendientes=programacion.pendientes, flota=tuple(flota), pospuestas=pospuestas,
        )
        return replace(ejecucion, id=self._ejecuciones.guardar(ejecucion))
