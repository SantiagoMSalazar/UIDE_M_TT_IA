"""Raíz de composición: conecta los casos de uso de ruteo con sus adaptadores."""
from functools import cache

import httpx
from django.conf import settings

from ruteo.aplicacion.comparar_algoritmos import CompararAlgoritmos
from ruteo.aplicacion.ejecutar_ruteo import EjecutarRuteo
from ruteo.aplicacion.importar_instituciones import ImportarInstituciones
from ruteo.aplicacion.puertos import FuenteMatriz, RepositorioEjecuciones, RepositorioEscuelas, ResolvedorReferencia
from ruteo.aplicacion.trazar_geometrias import TrazarGeometrias
from ruteo.dominio.modelo import Punto
from ruteo.infraestructura.cache_matriz import CacheMatrizPostgres
from ruteo.infraestructura.fuente_geometria_osrm import FuenteGeometriaOsrm
from ruteo.infraestructura.fuente_matriz_osrm import FuenteMatrizOsrm
from ruteo.infraestructura.repositorio_ejecuciones import RepositorioEjecucionesPostgres
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres
from ruteo.infraestructura.resolvedor_ortools import ResolvedorOrTools


@cache
def cliente_osrm() -> httpx.Client:
    """Crea una única vez el cliente HTTP hacia OSRM con el tiempo de espera de las tablas."""
    return httpx.Client(base_url=settings.OSRM_URL, timeout=settings.OSRM_TIEMPO_ESPERA_TABLA_SEGUNDOS)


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
    """Arma el caso de uso de ruteo con PostgreSQL, OSRM, el guardado de ejecuciones y el depósito configurado."""
    return EjecutarRuteo(
        construir_repositorio_escuelas(), construir_fuente_matriz(), construir_repositorio_ejecuciones(), deposito()
    )


def construir_trazar_geometrias() -> TrazarGeometrias:
    """Arma el trazado de geometrías con las ejecuciones en PostgreSQL, el servicio route de OSRM y el depósito configurado."""
    return TrazarGeometrias(construir_repositorio_ejecuciones(), FuenteGeometriaOsrm(cliente_osrm()), deposito())


def construir_comparar_algoritmos() -> CompararAlgoritmos:
    """Arma la comparación de algoritmos con PostgreSQL, OSRM con caché, OR-Tools como referencia y el depósito configurado."""
    return CompararAlgoritmos(
        construir_repositorio_escuelas(), construir_fuente_matriz(), construir_resolvedor_referencia(), deposito()
    )
