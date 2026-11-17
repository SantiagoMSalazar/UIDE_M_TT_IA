"""Pruebas de integración del caché de matrices de OSRM en PostgreSQL."""
import httpx
import pytest

from ruteo.dominio.modelo import Punto
from ruteo.infraestructura.cache_matriz import CacheMatrizPostgres
from ruteo.infraestructura.fuente_matriz_osrm import FuenteMatrizOsrm

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]

PUNTOS = (Punto(0.3517, -78.1222), Punto(0.3243, -78.2132))
DISTANCIAS = [[0.0, 4100.5], [4200.0, 0.0]]
TIEMPOS = [[0.0, 410.0], [420.0, 0.0]]


def prueba_guarda_y_busca_una_matriz_por_clave() -> None:
    """Lo guardado se recupera por su clave; una clave desconocida devuelve None."""
    cache = CacheMatrizPostgres()

    cache.guardar("clave-1", "driving", PUNTOS, DISTANCIAS, TIEMPOS)

    assert cache.buscar("clave-1") == (DISTANCIAS, TIEMPOS)
    assert cache.buscar("otra") is None


def prueba_la_matriz_guardada_en_postgresql_evita_consultar_osrm() -> None:
    """Una segunda fuente con el mismo caché no llama a OSRM."""
    peticiones = []

    def manejador(peticion: httpx.Request) -> httpx.Response:
        """Cuenta las peticiones y responde como OSRM."""
        peticiones.append(peticion)
        return httpx.Response(200, json={"code": "Ok", "distances": DISTANCIAS, "durations": TIEMPOS})

    def nueva_fuente() -> FuenteMatrizOsrm:
        """Crea una fuente nueva sobre el caché de PostgreSQL."""
        cliente = httpx.Client(base_url="http://osrm:5000", transport=httpx.MockTransport(manejador))
        return FuenteMatrizOsrm(cliente, CacheMatrizPostgres())

    assert nueva_fuente().obtener(PUNTOS) == (DISTANCIAS, TIEMPOS)
    assert nueva_fuente().obtener(PUNTOS) == (DISTANCIAS, TIEMPOS)
    assert len(peticiones) == 1
