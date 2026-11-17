"""Pruebas del adaptador que obtiene la matriz de distancias y tiempos de OSRM."""
import httpx
import pytest

from ruteo.dominio.modelo import Punto
from ruteo.infraestructura.fuente_matriz_osrm import ErrorMatrizOsrm, FuenteMatrizOsrm

PUNTOS = (Punto(0.3517, -78.1222), Punto(0.3243, -78.2132), Punto(0.2343, -78.2611))


class CacheEnMemoria:
    def __init__(self) -> None:
        """Guarda las matrices en un diccionario por clave."""
        self.matrices: dict[str, tuple] = {}

    def buscar(self, clave: str):
        """Devuelve la matriz guardada o None."""
        return self.matrices.get(clave)

    def guardar(self, clave: str, perfil: str, puntos, distancias_m, tiempos_s) -> None:
        """Guarda la matriz bajo su clave."""
        self.matrices[clave] = (distancias_m, tiempos_s)


def crear_fuente(manejador, cache=None, max_puntos: int = 500) -> FuenteMatrizOsrm:
    """Crea el adaptador con un transporte HTTP simulado."""
    cliente = httpx.Client(base_url="http://osrm:5000", transport=httpx.MockTransport(manejador))
    return FuenteMatrizOsrm(cliente, cache if cache is not None else CacheEnMemoria(), max_puntos=max_puntos)


def respuesta_table(distancias, tiempos, codigo: str = "Ok") -> httpx.Response:
    """Responde como el servicio table de OSRM."""
    return httpx.Response(200, json={"code": codigo, "distances": distancias, "durations": tiempos})


MATRIZ_D = [[0.0, 4100.5, 9000.0], [4200.0, 0.0, 6100.0], [9100.0, 6000.0, 0.0]]
MATRIZ_T = [[0.0, 410.0, 900.0], [420.0, 0.0, 610.0], [910.0, 600.0, 0.0]]


def prueba_pide_la_tabla_con_lon_lat_y_devuelve_las_matrices() -> None:
    """Consulta table/v1/driving en orden longitud,latitud con distancias y tiempos."""
    peticiones = []

    def manejador(peticion: httpx.Request) -> httpx.Response:
        """Registra la petición y devuelve una tabla válida."""
        peticiones.append(peticion)
        return respuesta_table(MATRIZ_D, MATRIZ_T)

    distancias, tiempos = crear_fuente(manejador).obtener(PUNTOS)

    assert (distancias, tiempos) == (MATRIZ_D, MATRIZ_T)
    assert peticiones[0].url.path == "/table/v1/driving/-78.1222,0.3517;-78.2132,0.3243;-78.2611,0.2343"
    assert peticiones[0].url.params["annotations"] == "distance,duration"


def prueba_recorta_a_cero_las_distancias_y_tiempos_negativos() -> None:
    """OSRM a veces devuelve -0.5 m entre puntos casi iguales; se toma como 0."""
    distancias = [[0.0, -0.5, 9000.0], [4200.0, 0.0, 6100.0], [9100.0, 6000.0, 0.0]]
    tiempos = [[0.0, -0.1, 900.0], [420.0, 0.0, 610.0], [910.0, 600.0, 0.0]]

    resultado = crear_fuente(lambda peticion: respuesta_table(distancias, tiempos)).obtener(PUNTOS)

    assert resultado[0][0][1] == 0.0
    assert resultado[1][0][1] == 0.0


def prueba_falla_con_mensaje_claro_si_hay_pares_sin_ruta() -> None:
    """Un valor nulo indica que OSRM no encontró ruta y no se puede seguir."""
    distancias = [[0.0, None, 9000.0], [4200.0, 0.0, None], [9100.0, 6000.0, 0.0]]
    cache = CacheEnMemoria()

    with pytest.raises(ErrorMatrizOsrm, match=r"^OSRM no encontró ruta en 2 pares de puntos; el primero es 0 -> 1$"):
        crear_fuente(lambda peticion: respuesta_table(distancias, MATRIZ_T), cache).obtener(PUNTOS)
    assert cache.matrices == {}


def prueba_falla_si_osrm_no_responde_ok() -> None:
    """Un código distinto de Ok se informa con el código y el mensaje de OSRM."""
    respuesta = httpx.Response(400, json={"code": "TooBig", "message": "Too many table coordinates"})

    with pytest.raises(ErrorMatrizOsrm, match=r"^OSRM respondió 400 con código TooBig: Too many table coordinates$"):
        crear_fuente(lambda peticion: respuesta).obtener(PUNTOS)


def prueba_rechaza_mas_puntos_que_el_limite_sin_consultar_osrm() -> None:
    """El límite --max-table-size de OSRM se valida antes de llamar al servicio."""
    peticiones = []

    with pytest.raises(ErrorMatrizOsrm, match=r"^OSRM admite como máximo 2 puntos por tabla y se pidieron 3$"):
        crear_fuente(lambda peticion: peticiones.append(peticion), max_puntos=2).obtener(PUNTOS)
    assert peticiones == []


def prueba_la_segunda_consulta_de_los_mismos_puntos_sale_del_cache() -> None:
    """Con la matriz en caché no se vuelve a consultar OSRM."""
    peticiones = []

    def manejador(peticion: httpx.Request) -> httpx.Response:
        """Cuenta las peticiones y devuelve una tabla válida."""
        peticiones.append(peticion)
        return respuesta_table(MATRIZ_D, MATRIZ_T)

    fuente = crear_fuente(manejador)

    primera = fuente.obtener(PUNTOS)
    segunda = fuente.obtener(PUNTOS)
    tercera = fuente.obtener(tuple(reversed(PUNTOS)))

    assert primera == segunda == (MATRIZ_D, MATRIZ_T)
    assert tercera == (MATRIZ_D, MATRIZ_T)
    assert len(peticiones) == 2
