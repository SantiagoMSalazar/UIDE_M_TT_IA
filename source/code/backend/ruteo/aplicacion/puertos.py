"""Puertos que el motor de ruteo necesita de la infraestructura."""
from abc import ABC, abstractmethod
from collections.abc import Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime

from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.bodegas import Bodega
from ruteo.dominio.ciclo import Ciclo
from ruteo.dominio.configuracion import Configuracion
from ruteo.dominio.entregas import Pendiente
from ruteo.dominio.modelo import Escenario, Escuela, Instancia, Punto, Ruta
from ruteo.dominio.vehiculos import Vehiculo
from ruteo.dominio.vias import PROVINCIA_IMBABURA, Fila, Par, estado_efectivo

Coordenadas = tuple[tuple[float, float], ...]


@dataclass(frozen=True, slots=True)
class Institucion:
    escuela: Escuela
    canton: str
    parroquia: str
    sostenimiento: str
    estudiantes: int = 0


@dataclass(frozen=True, slots=True)
class Parada:
    escuela: Escuela
    fin_servicio_s: int
    kits: int | None = None
    entregados: int | None = None


@dataclass(frozen=True, slots=True)
class RutaProgramada:
    numero: int
    dia: int
    vehiculo: int
    distancia_m: float
    paradas: tuple[Parada, ...]
    carga: int | None = None
    salida_s: int | None = None


@dataclass(frozen=True, slots=True)
class Resultado:
    algoritmo: str
    semilla: int | None
    distancia_m: float
    rutas: int
    dias: int
    factible: bool
    duracion_s: float
    ventana_pct: float = 100.0
    rutas_programadas: tuple[RutaProgramada, ...] = ()


@dataclass(frozen=True, slots=True)
class Comparacion:
    clarke_wright: Resultado
    aco: tuple[Resultado, ...]
    gwo: tuple[Resultado, ...]
    ortools: Resultado
    escenario: Escenario = Escenario()
    deposito: Punto | None = None
    instituciones: int = 0
    parametros: ParametrosAco = ParametrosAco()
    id: int | None = None
    creada: datetime | None = None
    con_horario: bool = True
    con_velocidad_segura: bool = True


@dataclass(frozen=True, slots=True)
class ResumenComparacion:
    id: int
    creada: datetime
    corridas: int
    instituciones: int
    escenario: Escenario
    parametros: ParametrosAco


@dataclass(frozen=True, slots=True)
class VehiculoEjecucion:
    numero: int
    nombre: str
    tipo: str
    placa: str
    conductor: str
    capacidad_kits: int


@dataclass(frozen=True, slots=True)
class ViaEjecucion:
    id_ecu911: str
    descripcion: str
    estado: str | None


@dataclass(frozen=True, slots=True)
class Pospuesta:
    escuela: Escuela
    kits: int
    corredores: tuple[ViaEjecucion, ...]


@dataclass(frozen=True, slots=True)
class Ejecucion:
    escenario: Escenario
    parametros: ParametrosAco
    factible: bool
    distancia_total_m: float
    duracion_s: float
    incumplimientos: tuple[str, ...]
    rutas: tuple[RutaProgramada, ...]
    id: int | None = None
    vias: tuple[ViaEjecucion, ...] = ()
    version_velocidades: str = ""
    usuario_id: int | None = None
    bodega: Bodega | None = None
    pendientes: tuple[Pendiente, ...] = ()
    con_capacidad: bool = True
    flota: tuple[VehiculoEjecucion, ...] = ()
    con_horario: bool = True
    con_velocidad_segura: bool = True
    pospuestas: tuple[Pospuesta, ...] = ()
    ciclo_id: int | None = None


@dataclass(frozen=True, slots=True)
class EstadoOficialVia:
    id_ecu911: str
    descripcion: str
    estado: str
    observaciones: str


@dataclass(frozen=True, slots=True)
class CorredorVial:
    id_ecu911: str
    descripcion: str
    estado_oficial: str | None
    estado_forzado: str | None
    observaciones: str | None
    consultado_en: datetime | None
    geometria: Coordenadas
    provincia: str = PROVINCIA_IMBABURA

    @property
    def estado_efectivo(self) -> str | None:
        """Estado forzado si existe; si no, el oficial."""
        return estado_efectivo(self.estado_oficial, self.estado_forzado)


@dataclass(frozen=True, slots=True)
class TrazadoRuta:
    geometria: Coordenadas
    nodos: tuple[tuple[int, ...], ...]
    distancia_m: float
    puntos_nodos: tuple[tuple[Punto, ...], ...]


class ErrorFuenteMatriz(Exception):
    def __init__(self, mensaje: str, inaccesibles: tuple[int, ...] = ()) -> None:
        """Guarda el mensaje y los índices de los puntos sin ruta desde o hacia el primero, si los hay."""
        super().__init__(mensaje)
        self.inaccesibles = inaccesibles


class EscuelasSinAcceso(ErrorFuenteMatriz):
    def __init__(self, escuelas: tuple[Escuela, ...], corredores_cerrados: tuple[CorredorVial, ...]) -> None:
        """Guarda las escuelas sin acceso por carretera y los corredores cerrados vigentes."""
        super().__init__(f"las vías cerradas dejan sin acceso por carretera a {len(escuelas)} escuela(s)")
        self.escuelas = escuelas
        self.corredores_cerrados = corredores_cerrados


class ErrorFuenteVias(Exception):
    pass


class ErrorResolvedorReferencia(Exception):
    pass


class RepositorioEscuelas(ABC):
    @abstractmethod
    def registrar(self, institucion: Institucion) -> None:
        """Guarda la institución o actualiza la que tenga el mismo AMIE."""

    @abstractmethod
    def listar(self) -> tuple[Escuela, ...]:
        """Devuelve las escuelas PAE registradas, ordenadas por AMIE."""


class FuenteMatriz(ABC):
    @abstractmethod
    def obtener(self, puntos: Sequence[Punto], version: str = "") -> tuple[list[list[float]], list[list[float]]]:
        """Devuelve las matrices de distancias en metros y tiempos en segundos entre los puntos, en su orden, con esa versión de velocidades."""


class AplicadorVelocidades(ABC):
    @abstractmethod
    def aplicar(self, filas: Sequence[Fila], version: str) -> AbstractContextManager[None]:
        """Aplica las velocidades en OSRM y las mantiene sin otras aplicaciones mientras dura el contexto, o lanza ErrorFuenteMatriz."""


class FuenteGeometria(ABC):
    @abstractmethod
    def trazar(self, puntos: Sequence[Punto]) -> list[tuple[float, float]]:
        """Devuelve la polilínea por calles que recorre los puntos en orden, como pares (latitud, longitud)."""


class FuenteTrazado(ABC):
    @abstractmethod
    def trazar_con_nodos(self, puntos: Sequence[Punto]) -> TrazadoRuta:
        """Devuelve la polilínea, los nodos OSM de cada tramo entre puntos consecutivos con la coordenada de cada uno y la distancia en metros."""


class FuenteEstadoVias(ABC):
    @abstractmethod
    def consultar(self) -> tuple[EstadoOficialVia, ...]:
        """Devuelve el estado oficial vigente de las vías de la provincia o lanza ErrorFuenteVias."""


class RepositorioVias(ABC):
    @abstractmethod
    def centroide_parroquia(self, canton: str, parroquia: str) -> Punto | None:
        """Devuelve el centro de las escuelas registradas de la parroquia o None si no tiene."""

    @abstractmethod
    def registrar(
        self, id_ecu911: str, descripcion: str, geometria: Coordenadas, pares: Sequence[Par],
        nodos: Sequence[tuple[int, Punto]] = (), poblados: Sequence[Punto] = (), provincia: str = PROVINCIA_IMBABURA,
    ) -> None:
        """Guarda o actualiza el corredor con su geometría y su provincia, reemplaza sus pares y pueblos de paso y guarda la coordenada de cada nodo."""

    @abstractmethod
    def guardar_consulta(self, estados: Sequence[EstadoOficialVia]) -> None:
        """Guarda una consulta al ECU 911 con el estado oficial de cada corredor registrado."""

    @abstractmethod
    def listar(self) -> tuple[CorredorVial, ...]:
        """Devuelve los corredores con el estado de la última consulta y su forzado, ordenados por id."""

    @abstractmethod
    def forzar(self, id_ecu911: str, estado: str | None) -> bool:
        """Fija o, con None, quita el estado forzado; devuelve False si el corredor no existe."""

    @abstractmethod
    def tramos(self) -> tuple[tuple[str, int, int, Punto | None, Punto | None], ...]:
        """Devuelve los pares de nodos (id, desde, hasta) de todos los corredores, ordenados, con la coordenada de cada nodo o None."""

    @abstractmethod
    def poblados(self) -> tuple[tuple[str, Punto], ...]:
        """Devuelve los pueblos de paso (id, punto) de todos los corredores, ordenados."""


class ResolvedorReferencia(ABC):
    @abstractmethod
    def resolver(self, instancia: Instancia) -> tuple[Ruta, ...]:
        """Devuelve las rutas no vacías de la solución de referencia como tuplas de nodos de escuela."""


class RepositorioEjecuciones(ABC):
    @abstractmethod
    def guardar(self, ejecucion: Ejecucion) -> int:
        """Guarda la ejecución completa y devuelve su id."""

    @abstractmethod
    def obtener(self, identificador: int) -> Ejecucion | None:
        """Devuelve la ejecución con ese id o None si no existe."""


class RepositorioCiclos(ABC):
    @abstractmethod
    def vigente(self, usuario_id: int) -> Ciclo:
        """Devuelve el último ciclo de entregas del usuario; si no tiene ninguno, crea el primero."""

    @abstractmethod
    def iniciar(self, usuario_id: int) -> Ciclo:
        """Crea y devuelve el ciclo siguiente del usuario; los anteriores y sus entregas se conservan."""

    @abstractmethod
    def entregadas(self, ciclo_id: int) -> dict[str, int]:
        """Suma por AMIE los kits registrados en las paradas de las ejecuciones del ciclo; solo las escuelas con algún registro."""

    @abstractmethod
    def registrar(self, ejecucion_id: int, numero: int, orden: int, kits: int) -> None:
        """Fija los kits entregados en la parada de ese orden de la ruta de la ejecución, reemplazando el registro anterior."""


class RepositorioComparaciones(ABC):
    @abstractmethod
    def guardar(self, comparacion: Comparacion) -> int:
        """Guarda la comparación con cada corrida y las rutas que traiga, y devuelve su id."""

    @abstractmethod
    def listar(self) -> tuple[ResumenComparacion, ...]:
        """Resume las comparaciones guardadas de la más nueva a la más vieja."""

    @abstractmethod
    def obtener(self, identificador: int) -> Comparacion | None:
        """Devuelve la comparación con sus corridas y rutas guardadas, o None si no existe."""


class RepositorioBodegas(ABC):
    @abstractmethod
    def listar(self, usuario_id: int) -> tuple[Bodega, ...]:
        """Devuelve las bodegas del usuario ordenadas por id (de la más antigua a la más nueva)."""

    @abstractmethod
    def crear(self, usuario_id: int, bodega: Bodega) -> int:
        """Guarda la bodega del usuario con su marca de principal y devuelve su id."""

    @abstractmethod
    def actualizar(self, usuario_id: int, bodega: Bodega) -> None:
        """Cambia nombre, ubicación y hora de la bodega del usuario sin tocar su marca de principal."""

    @abstractmethod
    def eliminar(self, usuario_id: int, identificador: int) -> None:
        """Borra la bodega del usuario."""

    @abstractmethod
    def marcar_principal(self, usuario_id: int, identificador: int) -> None:
        """Deja esa bodega como la única principal del usuario."""


class RepositorioVehiculos(ABC):
    @abstractmethod
    def listar(self, usuario_id: int) -> tuple[Vehiculo, ...]:
        """Devuelve los vehículos del usuario ordenados por id."""

    @abstractmethod
    def guardar(self, usuario_id: int, vehiculo: Vehiculo) -> int:
        """Da de alta el vehículo del usuario si no tiene id o reemplaza sus datos si lo tiene; devuelve su id."""

    @abstractmethod
    def eliminar(self, usuario_id: int, identificador: int) -> None:
        """Borra el vehículo del usuario."""


class RepositorioConfiguracion(ABC):
    @abstractmethod
    def obtener(self) -> Configuracion | None:
        """Devuelve la configuración vigente guardada o None si nunca se guardó."""

    @abstractmethod
    def guardar(self, configuracion: Configuracion) -> None:
        """Reemplaza la configuración vigente con todos sus campos."""


class FuenteRedVial(ABC):
    @abstractmethod
    def distancia_m(self, punto: Punto) -> float:
        """Devuelve los metros del punto a la vía más cercana o lanza ErrorFuenteMatriz."""
