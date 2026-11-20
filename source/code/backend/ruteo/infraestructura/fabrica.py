"""Raíz de composición: conecta los casos de uso de ruteo con sus adaptadores."""
import ssl
from functools import cache
from pathlib import Path

import certifi
import httpx
from django.conf import settings

from ruteo.aplicacion.bodegas import GestionarBodegas
from ruteo.aplicacion.ciclo import GestionarCiclo
from ruteo.aplicacion.comparaciones import ConsultarComparaciones
from ruteo.aplicacion.comparar_algoritmos import CompararAlgoritmos
from ruteo.aplicacion.configuracion import GestionarConfiguracion
from ruteo.aplicacion.demanda import ConsultarDemanda
from ruteo.aplicacion.ejecutar_ruteo import EjecutarRuteo
from ruteo.aplicacion.importar_instituciones import ImportarInstituciones
from ruteo.aplicacion.puertos import FuenteMatriz, RepositorioEjecuciones, RepositorioEscuelas, ResolvedorReferencia
from ruteo.aplicacion.trazar_geometrias import TrazarGeometrias
from ruteo.aplicacion.vehiculos import GestionarVehiculos
from ruteo.aplicacion.vias import AplicarVelocidades, CalcularVelocidades, ConsultarVias, ForzarEstadoVia, TrazarCorredores
from ruteo.dominio.bodegas import Rectangulo
from ruteo.dominio.modelo import Punto
from ruteo.infraestructura.aplicador_velocidades import AplicadorVelocidadesArchivo
from ruteo.infraestructura.cache_matriz import CacheMatrizPostgres
from ruteo.infraestructura.fuente_estado_vias_ecu911 import FuenteEstadoViasEcu911
from ruteo.infraestructura.fuente_geometria_osrm import FuenteGeometriaOsrm
from ruteo.infraestructura.fuente_matriz_osrm import FuenteMatrizOsrm
from ruteo.infraestructura.red_vial_osrm import RedVialOsrm
from ruteo.infraestructura.repositorio_bodegas import RepositorioBodegasPostgres
from ruteo.infraestructura.repositorio_ciclos import RepositorioCiclosPostgres
from ruteo.infraestructura.repositorio_comparaciones import RepositorioComparacionesPostgres
from ruteo.infraestructura.repositorio_configuracion import RepositorioConfiguracionPostgres
from ruteo.infraestructura.repositorio_ejecuciones import RepositorioEjecucionesPostgres
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres
from ruteo.infraestructura.repositorio_vehiculos import RepositorioVehiculosPostgres
from ruteo.infraestructura.repositorio_vias import RepositorioViasPostgres
from ruteo.infraestructura.resolvedor_ortools import ResolvedorOrTools


@cache
def cliente_osrm() -> httpx.Client:
    """Crea una única vez el cliente HTTP hacia OSRM con el tiempo de espera de las tablas."""
    return httpx.Client(base_url=settings.OSRM_URL, timeout=settings.OSRM_TIEMPO_ESPERA_TABLA_SEGUNDOS)


@cache
def contexto_tls_ecu911() -> ssl.SSLContext:
    """Verifica TLS con las autoridades de certifi más el intermedio de Sectigo que el servidor del ECU 911 no envía."""
    contexto = ssl.create_default_context(cafile=certifi.where())
    contexto.load_verify_locations(Path(__file__).with_name("ecu911_sectigo_dv_r36.crt"))
    return contexto


@cache
def cliente_ecu911() -> httpx.Client:
    """Crea una única vez el cliente HTTP hacia el servicio de estado de vías del ECU 911."""
    return httpx.Client(
        base_url=settings.ECU911_URL, timeout=settings.ECU911_TIEMPO_ESPERA_SEGUNDOS, verify=contexto_tls_ecu911()
    )


def construir_repositorio_escuelas() -> RepositorioEscuelas:
    """Arma el repositorio de escuelas sobre PostgreSQL."""
    return RepositorioEscuelasPostgres()


def construir_repositorio_ejecuciones() -> RepositorioEjecuciones:
    """Arma el repositorio de ejecuciones sobre PostgreSQL."""
    return RepositorioEjecucionesPostgres()


def construir_fuente_matriz() -> FuenteMatriz:
    """Arma la fuente de matrices de OSRM con caché en PostgreSQL."""
    return FuenteMatrizOsrm(cliente_osrm(), CacheMatrizPostgres(), max_puntos=settings.OSRM_MAX_PUNTOS_TABLA)


def construir_resolvedor_referencia() -> ResolvedorReferencia:
    """Arma el resolvedor de referencia OR-Tools con el límite de tiempo configurado."""
    return ResolvedorOrTools(settings.ORTOOLS_LIMITE_SEGUNDOS)


def construir_importar_instituciones() -> ImportarInstituciones:
    """Arma el caso de uso de importación con el repositorio real."""
    return ImportarInstituciones(construir_repositorio_escuelas())


def deposito() -> Punto:
    """Ubicación del depósito configurada en settings."""
    return Punto(settings.RUTEO_DEPOSITO_LATITUD, settings.RUTEO_DEPOSITO_LONGITUD)


def construir_ejecutar_ruteo() -> EjecutarRuteo:
    """Arma el caso de uso de ruteo con PostgreSQL, OSRM, el guardado de ejecuciones, el depósito configurado, los ciclos de entregas y la consulta al ECU 911 antes de cada ejecución."""
    return EjecutarRuteo(
        construir_repositorio_escuelas(), construir_fuente_matriz(), construir_repositorio_ejecuciones(), deposito(),
        construir_aplicar_velocidades(), RepositorioCiclosPostgres(), construir_consultar_vias(),
    )


def construir_gestionar_ciclo() -> GestionarCiclo:
    """Arma el ciclo de entregas sobre PostgreSQL, con cada cambio en una transacción exclusiva por proveedor."""
    repositorio = RepositorioCiclosPostgres()
    return GestionarCiclo(repositorio, construir_repositorio_ejecuciones(), construir_repositorio_escuelas(), repositorio.en_exclusiva)


def construir_consultar_demanda() -> ConsultarDemanda:
    """Arma la consulta de la demanda del ciclo sobre las escuelas en PostgreSQL."""
    return ConsultarDemanda(construir_repositorio_escuelas())


def construir_trazar_geometrias() -> TrazarGeometrias:
    """Arma el trazado de geometrías con las ejecuciones en PostgreSQL, el servicio route de OSRM, el depósito y las velocidades de vías."""
    return TrazarGeometrias(
        construir_repositorio_ejecuciones(), FuenteGeometriaOsrm(cliente_osrm()), deposito(), construir_aplicar_velocidades()
    )


def construir_gestionar_bodegas() -> GestionarBodegas:
    """Arma las bodegas sobre PostgreSQL, con cada cambio en una transacción exclusiva por proveedor, el servicio nearest de OSRM, el rectángulo de Imbabura y la distancia máxima configurados."""
    imbabura = Rectangulo(
        settings.RUTEO_IMBABURA_LATITUD_MIN, settings.RUTEO_IMBABURA_LATITUD_MAX,
        settings.RUTEO_IMBABURA_LONGITUD_MIN, settings.RUTEO_IMBABURA_LONGITUD_MAX,
    )
    repositorio = RepositorioBodegasPostgres()
    return GestionarBodegas(
        repositorio, RedVialOsrm(cliente_osrm()), imbabura, settings.RUTEO_BODEGA_DISTANCIA_MAXIMA_RED_M,
        repositorio.en_exclusiva,
    )


def construir_gestionar_vehiculos() -> GestionarVehiculos:
    """Arma la flota sobre PostgreSQL, con cada cambio en una transacción exclusiva por proveedor."""
    repositorio = RepositorioVehiculosPostgres()
    return GestionarVehiculos(repositorio, repositorio.en_exclusiva)


def construir_gestionar_configuracion() -> GestionarConfiguracion:
    """Arma la configuración vigente sobre PostgreSQL, con cada cambio en una transacción exclusiva."""
    repositorio = RepositorioConfiguracionPostgres()
    return GestionarConfiguracion(repositorio, repositorio.en_exclusiva)


def construir_trazar_corredores() -> TrazarCorredores:
    """Arma el trazado de corredores con PostgreSQL y el servicio route de OSRM."""
    return TrazarCorredores(RepositorioViasPostgres(), FuenteGeometriaOsrm(cliente_osrm()))


def construir_fuente_estado_vias() -> FuenteEstadoViasEcu911:
    """Arma la fuente del ECU 911 con las provincias configuradas: Imbabura y sus vecinas por defecto."""
    return FuenteEstadoViasEcu911(cliente_ecu911(), settings.RUTEO_PROVINCIAS_VIAS)


def construir_consultar_vias() -> ConsultarVias:
    """Arma la consulta del estado de vías con el servicio del ECU 911 y el historial en PostgreSQL."""
    return ConsultarVias(construir_fuente_estado_vias(), RepositorioViasPostgres())


def construir_forzar_estado_via() -> ForzarEstadoVia:
    """Arma el forzado manual de estados sobre PostgreSQL."""
    return ForzarEstadoVia(RepositorioViasPostgres())


def construir_calcular_velocidades() -> CalcularVelocidades:
    """Arma el cálculo del archivo de velocidades con la velocidad reducida y el radio urbano configurados."""
    return CalcularVelocidades(RepositorioViasPostgres(), settings.RUTEO_VELOCIDAD_PARCIAL_KMH, settings.RUTEO_RADIO_POBLADO_KM)


def construir_aplicar_velocidades() -> AplicarVelocidades:
    """Arma la aplicación de velocidades sobre el volumen compartido con OSRM y la espera configurada."""
    return AplicarVelocidades(construir_calcular_velocidades(), AplicadorVelocidadesArchivo(
        Path(settings.RUTEO_VELOCIDADES_DIRECTORIO), Path(settings.RUTEO_VELOCIDADES_APLICADAS), cliente_osrm(),
        settings.RUTEO_VELOCIDADES_ESPERA_SEGUNDOS,
    ))


def construir_comparar_algoritmos() -> CompararAlgoritmos:
    """Arma la comparación de algoritmos con PostgreSQL, OSRM con caché, OR-Tools como referencia, el depósito configurado y el guardado de comparaciones."""
    return CompararAlgoritmos(
        construir_repositorio_escuelas(), construir_fuente_matriz(), construir_resolvedor_referencia(), deposito(),
        construir_aplicar_velocidades(), RepositorioComparacionesPostgres(),
    )


def construir_consultar_comparaciones() -> ConsultarComparaciones:
    """Arma la consulta de comparaciones guardadas con PostgreSQL, la configuración vigente, el servicio route de OSRM y las velocidades de vías."""
    return ConsultarComparaciones(
        RepositorioComparacionesPostgres(), construir_gestionar_configuracion(), FuenteGeometriaOsrm(cliente_osrm()),
        construir_aplicar_velocidades(),
    )
