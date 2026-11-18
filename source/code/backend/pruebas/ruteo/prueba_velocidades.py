"""Pruebas de la aplicación de velocidades en OSRM: versión base, archivo compartido, espera, clave del caché y puntos sin ruta."""
import hashlib
from contextlib import contextmanager

import httpx
import pytest

from pruebas.ruteo.prueba_osrm import MATRIZ_D, MATRIZ_T, PUNTOS, CacheEnMemoria, crear_fuente, respuesta_table
from ruteo.aplicacion.puertos import ErrorFuenteMatriz
from ruteo.dominio.vias import version_velocidades
from ruteo.infraestructura.aplicador_velocidades import AplicadorVelocidadesArchivo

FILAS = ((1, 2, 0), (2, 1, 0))
VERSION = version_velocidades(FILAS)


def crear_aplicador(directorio, eventos: list, dormir, responde: bool = True, espera_s: float = 1.0):
    """Crea el adaptador sobre un directorio temporal, con OSRM simulado y un cerrojo que registra su uso."""
    def manejador(peticion: httpx.Request) -> httpx.Response:
        """Registra la consulta de disponibilidad y responde como osrm-routed o rechaza la conexión."""
        eventos.append("osrm")
        if not responde:
            raise httpx.ConnectError("conexión rechazada")
        return httpx.Response(400, json={"code": "InvalidUrl"})

    @contextmanager
    def cerrojo():
        """Registra cuándo se toma y se suelta el cerrojo."""
        eventos.append("bloquear")
        try:
            yield
        finally:
            eventos.append("liberar")

    cliente = httpx.Client(base_url="http://osrm:5000", transport=httpx.MockTransport(manejador))
    return AplicadorVelocidadesArchivo(
        directorio, directorio / "aplicada", cliente, espera_s, cerrojo, intervalo_s=0.01, dormir=dormir
    )


def prueba_sin_filas_la_version_es_la_base_vacia() -> None:
    """Sin corredores restringidos la versión es vacía, la misma de las velocidades base."""
    assert version_velocidades(()) == ""


def prueba_escribe_csv_y_version_y_espera_a_que_osrm_las_aplique(tmp_path) -> None:
    """Con el cerrojo tomado deja el CSV y la versión sin temporales y cede cuando OSRM marca la versión y responde."""
    eventos = []

    def osrm_aplica(segundos: float) -> None:
        """Simula al servicio osrm: marca como aplicada la versión pedida."""
        eventos.append("dormir")
        (tmp_path / "aplicada").write_text((tmp_path / "version").read_text())

    with crear_aplicador(tmp_path, eventos, osrm_aplica).aplicar(FILAS, VERSION):
        eventos.append("matriz")

    assert (tmp_path / "velocidades.csv").read_bytes() == b"1,2,0\n2,1,0\n"
    assert (tmp_path / "version").read_text() == VERSION
    assert sorted(p.name for p in tmp_path.iterdir()) == ["aplicada", "velocidades.csv", "version"]
    assert eventos == ["bloquear", "dormir", "osrm", "matriz", "liberar"]


def prueba_las_velocidades_base_sin_version_aplicada_no_esperan(tmp_path) -> None:
    """Sin archivo de versión aplicada rige la base: con filas vacías basta con que OSRM responda."""
    eventos = []

    with crear_aplicador(tmp_path, eventos, lambda segundos: eventos.append("dormir")).aplicar((), ""):
        eventos.append("matriz")

    assert (tmp_path / "velocidades.csv").read_bytes() == b""
    assert (tmp_path / "version").read_text() == ""
    assert eventos == ["bloquear", "osrm", "matriz", "liberar"]


@pytest.mark.parametrize("aplicada, responde", [("", True), (VERSION, False)])
def prueba_falla_si_osrm_no_aplica_o_no_responde_a_tiempo(tmp_path, aplicada: str, responde: bool) -> None:
    """Agotada la espera lanza un error de la fuente de matrices en español y suelta el cerrojo."""
    (tmp_path / "aplicada").write_text(aplicada)
    eventos = []
    aplicador = crear_aplicador(tmp_path, eventos, lambda segundos: None, responde=responde, espera_s=0.05)

    with pytest.raises(
        ErrorFuenteMatriz, match=r"^OSRM no aplicó las velocidades de las vías en 0.05 s; revise el servicio osrm$"
    ):
        with aplicador.aplicar(FILAS, VERSION):
            eventos.append("matriz")

    assert (eventos[0], eventos[-1]) == ("bloquear", "liberar")
    assert "matriz" not in eventos


def prueba_la_clave_del_cache_incluye_la_version_y_la_base_conserva_la_anterior() -> None:
    """La versión vacía usa la clave de siempre; otra versión guarda y consulta una matriz distinta."""
    cache, peticiones = CacheEnMemoria(), []
    fuente = crear_fuente(lambda peticion: peticiones.append(peticion) or respuesta_table(MATRIZ_D, MATRIZ_T), cache)

    fuente.obtener(PUNTOS)
    fuente.obtener(PUNTOS, "")
    fuente.obtener(PUNTOS, VERSION)

    ruta = "driving/-78.1222,0.3517;-78.2132,0.3243;-78.2611,0.2343"
    assert set(cache.matrices) == {
        hashlib.sha256(ruta.encode()).hexdigest(), hashlib.sha256(f"{ruta}/{VERSION}".encode()).hexdigest(),
    }
    assert len(peticiones) == 2


def prueba_informa_los_puntos_sin_ruta_desde_o_hacia_el_primero() -> None:
    """Las filas o columnas nulas frente al depósito se informan como puntos inaccesibles, sin guardar en caché."""
    distancias = [[0.0, 4100.5, None], [4200.0, 0.0, None], [9100.0, None, 0.0]]
    cache = CacheEnMemoria()

    with pytest.raises(ErrorFuenteMatriz) as error:
        crear_fuente(lambda peticion: respuesta_table(distancias, MATRIZ_T), cache).obtener(PUNTOS, VERSION)

    assert error.value.inaccesibles == (2,)
    assert cache.matrices == {}
