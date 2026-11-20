"""Casos de uso del estado de vías: trazado de corredores, consulta al ECU 911, forzado y velocidades para OSRM."""
from collections import defaultdict
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime

from ruteo.aplicacion.puertos import (
    AplicadorVelocidades, CorredorVial, ErrorFuenteVias, FuenteEstadoVias, FuenteTrazado, RepositorioVias,
)
from ruteo.dominio.modelo import Punto
from ruteo.dominio.vias import (
    ESTADOS, PROVINCIA_IMBABURA, Fila, coordenadas_nodos, filas_velocidades, pares_consecutivos, pares_fuera_de_poblados, version_velocidades,
)


class LugarSinUbicar(Exception):
    pass


class CorredorInexistente(Exception):
    pass


class EstadoInvalido(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Lugar:
    nombre: str
    canton: str | None = None
    parroquia: str | None = None
    punto: Punto | None = None
    poblado: bool = False


@dataclass(frozen=True, slots=True)
class CorredorCatalogo:
    id_ecu911: str
    descripcion: str
    lugares: tuple[Lugar, ...]
    provincia: str = PROVINCIA_IMBABURA


@dataclass(frozen=True, slots=True)
class ResumenTrazado:
    id_ecu911: str
    descripcion: str
    puntos: tuple[tuple[str, Punto], ...]
    distancia_m: float
    pares: int


@dataclass(frozen=True, slots=True)
class EstadoVias:
    corredores: tuple[CorredorVial, ...]
    actualizado: bool
    aviso: str | None
    antiguedad_s: int | None


@dataclass(frozen=True, slots=True)
class Velocidades:
    filas: tuple[Fila, ...]
    version: str
    corredores: tuple[CorredorVial, ...]


def ahora() -> datetime:
    """Hora actual en UTC."""
    return datetime.now(UTC)


class TrazarCorredores:
    def __init__(self, repositorio: RepositorioVias, fuente: FuenteTrazado) -> None:
        """Recibe el repositorio de vías y la fuente de trazados con nodos."""
        self._repositorio = repositorio
        self._fuente = fuente

    def ejecutar(self, catalogo: Sequence[CorredorCatalogo]) -> tuple[ResumenTrazado, ...]:
        """Traza cada corredor por sus lugares en orden y guarda geometría, pares, coordenadas de nodos de todo el catálogo, pueblos y provincia."""
        ubicados = [tuple((lugar, self._ubicar(lugar, corredor)) for lugar in corredor.lugares) for corredor in catalogo]
        trazados = [self._fuente.trazar_con_nodos([punto for _, punto in lugares]) for lugares in ubicados]
        coordenadas = coordenadas_nodos(tramo for t in trazados for tramo in zip(t.nodos, t.puntos_nodos))
        resumenes = []
        for corredor, lugares, trazado in zip(catalogo, ubicados, trazados):
            pares = pares_consecutivos(trazado.nodos)
            nodos = tuple(sorted({n: coordenadas[n] for tramo in trazado.nodos for n in tramo}.items()))
            poblados = tuple(punto for lugar, punto in lugares if lugar.poblado)
            self._repositorio.registrar(
                corredor.id_ecu911, corredor.descripcion, trazado.geometria, pares, nodos, poblados, corredor.provincia
            )
            puntos = tuple((lugar.nombre, punto) for lugar, punto in lugares)
            resumenes.append(ResumenTrazado(corredor.id_ecu911, corredor.descripcion, puntos, trazado.distancia_m, len(pares)))
        return tuple(resumenes)

    def _ubicar(self, lugar: Lugar, corredor: CorredorCatalogo) -> Punto:
        """Devuelve el punto manual del lugar o el centro de las escuelas de su parroquia."""
        punto = lugar.punto or self._repositorio.centroide_parroquia(lugar.canton, lugar.parroquia)
        if punto is None:
            raise LugarSinUbicar(
                f"no se pudo ubicar {lugar.nombre} ({lugar.canton}, {lugar.parroquia}) del corredor {corredor.descripcion}"
            )
        return punto


class ConsultarVias:
    def __init__(self, fuente: FuenteEstadoVias, repositorio: RepositorioVias, reloj: Callable[[], datetime] = ahora) -> None:
        """Recibe la fuente del ECU 911, el repositorio de vías y el reloj."""
        self._fuente = fuente
        self._repositorio = repositorio
        self._reloj = reloj

    def ejecutar(self) -> EstadoVias:
        """Consulta y guarda el estado de los corredores del catálogo; si el ECU 911 falla, usa la última consulta guardada."""
        aviso = None
        try:
            ids = {corredor.id_ecu911 for corredor in self._repositorio.listar()}
            self._repositorio.guardar_consulta([e for e in self._fuente.consultar() if e.id_ecu911 in ids])
        except ErrorFuenteVias as error:
            aviso = str(error)
        corredores = self._repositorio.listar()
        fechas = [c.consultado_en for c in corredores if c.consultado_en]
        antiguedad = int((self._reloj() - max(fechas)).total_seconds()) if fechas else None
        return EstadoVias(corredores, aviso is None, aviso, antiguedad)


class ForzarEstadoVia:
    def __init__(self, repositorio: RepositorioVias) -> None:
        """Recibe el repositorio de vías."""
        self._repositorio = repositorio

    def forzar(self, id_ecu911: str, estado: str) -> CorredorVial:
        """Fija el estado forzado del corredor tras validar que sea uno de los cuatro estados del ECU 911."""
        if estado not in ESTADOS:
            raise EstadoInvalido(f"estado inválido: {estado}; use {', '.join(ESTADOS[:-1])} o {ESTADOS[-1]}")
        return self._aplicar(id_ecu911, estado)

    def quitar(self, id_ecu911: str) -> CorredorVial:
        """Quita el estado forzado del corredor; vuelve a regir el oficial."""
        return self._aplicar(id_ecu911, None)

    def _aplicar(self, id_ecu911: str, estado: str | None) -> CorredorVial:
        """Guarda el forzado y devuelve el corredor actualizado o falla si no existe."""
        if not self._repositorio.forzar(id_ecu911, estado):
            raise CorredorInexistente(f"no existe el corredor {id_ecu911}")
        return next(c for c in self._repositorio.listar() if c.id_ecu911 == id_ecu911)


class CalcularVelocidades:
    def __init__(self, repositorio: RepositorioVias, velocidad_parcial_kmh: int, radio_poblado_km: float = 0.0) -> None:
        """Recibe el repositorio de vías, la velocidad para corredores parciales o con restricción y el radio urbano de cada pueblo."""
        self._repositorio = repositorio
        self._velocidad_parcial_kmh = velocidad_parcial_kmh
        self._radio_poblado_km = radio_poblado_km

    def ejecutar(self, estados: Mapping[str, str | None] | None = None) -> Velocidades:
        """Arma las filas del archivo de velocidades fuera de los pueblos y su versión con los estados dados por corredor o, sin ellos, el efectivo."""
        tramos, poblados = defaultdict(list), defaultdict(list)
        for id_ecu911, desde, hasta, punto_desde, punto_hasta in self._repositorio.tramos():
            tramos[id_ecu911].append(((desde, hasta), punto_desde, punto_hasta))
        for id_ecu911, punto in self._repositorio.poblados():
            poblados[id_ecu911].append(punto)
        corredores = self._repositorio.listar()
        estados = {c.id_ecu911: c.estado_efectivo for c in corredores} if estados is None else estados
        filas = filas_velocidades((
            (estado, pares_fuera_de_poblados(tramos[i], poblados[i], self._radio_poblado_km)) for i, estado in estados.items()
        ), self._velocidad_parcial_kmh)
        return Velocidades(filas, version_velocidades(filas), corredores)


class AplicarVelocidades:
    def __init__(self, calcular: CalcularVelocidades, aplicador: AplicadorVelocidades) -> None:
        """Recibe el cálculo de velocidades y el adaptador que las aplica en OSRM."""
        self._calcular = calcular
        self._aplicador = aplicador

    @contextmanager
    def aplicadas(self, estados: Mapping[str, str | None] | None = None) -> Iterator[Velocidades]:
        """Calcula las velocidades de los estados dados o del efectivo y las mantiene aplicadas en OSRM mientras dura el contexto."""
        velocidades = self._calcular.ejecutar(estados)
        with self._aplicador.aplicar(velocidades.filas, velocidades.version):
            yield velocidades
