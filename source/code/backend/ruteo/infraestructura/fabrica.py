"""Raíz de composición: conecta los casos de uso de ruteo con sus adaptadores."""
from functools import cache

import httpx
from django.conf import settings

from ruteo.aplicacion.importar_instituciones import ImportarInstituciones
from ruteo.aplicacion.puertos import FuenteMatriz, RepositorioEscuelas
from ruteo.infraestructura.cache_matriz import CacheMatrizPostgres
from ruteo.infraestructura.fuente_matriz_osrm import FuenteMatrizOsrm
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres


@cache
def cliente_osrm() -> httpx.Client:
    """Crea una única vez el cliente HTTP hacia OSRM con el tiempo de espera de las tablas."""
    return httpx.Client(base_url=settings.OSRM_URL, timeout=settings.OSRM_TIEMPO_ESPERA_TABLA_SEGUNDOS)


def construir_repositorio_escuelas() -> RepositorioEscuelas:
    """Arma el repositorio de escuelas sobre PostgreSQL."""
    return RepositorioEscuelasPostgres()


def construir_fuente_matriz() -> FuenteMatriz:
    """Arma la fuente de matrices de OSRM con caché en PostgreSQL."""
    return FuenteMatrizOsrm(cliente_osrm(), CacheMatrizPostgres(), max_puntos=settings.OSRM_MAX_PUNTOS_TABLA)


def construir_importar_instituciones() -> ImportarInstituciones:
    """Arma el caso de uso de importación con el repositorio real."""
    return ImportarInstituciones(construir_repositorio_escuelas())
