"""Pruebas del adaptador nearest de OSRM y de la elección de la bodega de una ejecución, con los adaptadores falsos de bodegas."""
from dataclasses import replace

import httpx
import pytest

from ruteo.aplicacion.bodegas import BodegaInexistente, GestionarBodegas, SinBodegas
from ruteo.aplicacion.puertos import ErrorFuenteMatriz, FuenteRedVial, RepositorioBodegas
from ruteo.dominio.bodegas import Bodega, Rectangulo
from ruteo.dominio.modelo import Punto
from ruteo.infraestructura.red_vial_osrm import RedVialOsrm

IMBABURA = Rectangulo(0.05, 0.95, -79.30, -77.75)
IBARRA, OTAVALO, QUITO = Punto(0.3517, -78.1222), Punto(0.2343, -78.2611), Punto(-0.18, -78.47)


class RepositorioBodegasMemoria(RepositorioBodegas):
    def __init__(self) -> None:
        """Arranca sin bodegas; guarda cada una con el id de su dueño."""
        self.bodegas: dict[int, tuple[int, Bodega]] = {}

    def listar(self, usuario_id: int) -> tuple[Bodega, ...]:
        """Devuelve las bodegas del usuario por id."""
        return tuple(b for u, b in sorted(self.bodegas.values(), key=lambda x: x[1].id) if u == usuario_id)

    def crear(self, usuario_id: int, bodega: Bodega) -> int:
        """Guarda la bodega con el siguiente id."""
        identificador = max(self.bodegas, default=0) + 1
        self.bodegas[identificador] = (usuario_id, replace(bodega, id=identificador))
        return identificador

    def actualizar(self, usuario_id: int, bodega: Bodega) -> None:
        """Reemplaza nombre, ubicación y hora conservando la marca de principal."""
        principal = self.bodegas[bodega.id][1].principal
        self.bodegas[bodega.id] = (usuario_id, replace(bodega, principal=principal))

    def eliminar(self, usuario_id: int, identificador: int) -> None:
        """Borra la bodega."""
        del self.bodegas[identificador]

    def marcar_principal(self, usuario_id: int, identificador: int) -> None:
        """Deja como principal solo esa bodega del usuario."""
        for k, (u, b) in list(self.bodegas.items()):
            if u == usuario_id:
                self.bodegas[k] = (u, replace(b, principal=k == identificador))


class RedFija(FuenteRedVial):
    def __init__(self, distancia_m: float = 12.0, error: str | None = None) -> None:
        """Responde siempre la misma distancia a la red, o falla con el mensaje dado, y registra cada consulta."""
        self.consultas: list[Punto] = []
        self._distancia_m = distancia_m
        self._error = error

    def distancia_m(self, punto: Punto) -> float:
        """Registra el punto y devuelve la distancia fija o lanza el error."""
        self.consultas.append(punto)
        if self._error:
            raise ErrorFuenteMatriz(self._error)
        return self._distancia_m


def gestor(repositorio=None, red=None) -> GestionarBodegas:
    """Arma el caso de uso con adaptadores en memoria, el rectángulo de Imbabura y 500 m de umbral."""
    return GestionarBodegas(repositorio or RepositorioBodegasMemoria(), red or RedFija(), IMBABURA, 500)


def con_bodegas(*bodegas: tuple[int, str, Punto, int]) -> RepositorioBodegasMemoria:
    """Crea con el caso de uso las bodegas (usuario, nombre, punto, hora en segundos) en orden."""
    repositorio = RepositorioBodegasMemoria()
    for usuario_id, nombre, punto, hora in bodegas:
        gestor(repositorio).crear(usuario_id, nombre, punto, hora)
    return repositorio


def prueba_para_ejecutar_usa_la_principal_o_la_indicada() -> None:
    """Sin id devuelve la principal; con id, esa bodega del proveedor."""
    repositorio = con_bodegas((1, "Norte", IBARRA, 7 * 3600), (1, "Sur", OTAVALO, 6 * 3600))

    assert gestor(repositorio).para_ejecutar(1).nombre == "Norte"
    assert gestor(repositorio).para_ejecutar(1, 2) == Bodega(2, "Sur", OTAVALO, 6 * 3600, False)


def prueba_para_ejecutar_sin_principal_usa_la_mas_antigua() -> None:
    """Si ninguna bodega del proveedor es principal, sin id devuelve la de menor id."""
    repositorio = RepositorioBodegasMemoria()
    repositorio.bodegas = {
        5: (1, Bodega(5, "Sur", OTAVALO, 6 * 3600)), 3: (1, Bodega(3, "Norte", IBARRA, 7 * 3600)),
        1: (2, Bodega(1, "Ajena", IBARRA, 7 * 3600, True)),
    }

    assert gestor(repositorio).para_ejecutar(1) == Bodega(3, "Norte", IBARRA, 7 * 3600)


def prueba_para_ejecutar_falla_sin_bodegas_o_con_una_ajena() -> None:
    """Sin bodegas pide registrarla; una bodega ajena o inexistente no existe para el proveedor."""
    repositorio = con_bodegas((2, "Ajena", IBARRA, 7 * 3600), (1, "Propia", IBARRA, 7 * 3600))

    with pytest.raises(SinBodegas, match=r"^Registra tu bodega antes de ejecutar\.$"):
        gestor(repositorio).para_ejecutar(3)
    for identificador in (1, 9):
        with pytest.raises(BodegaInexistente, match=rf"^No existe la bodega {identificador}\.$"):
            gestor(repositorio).para_ejecutar(1, identificador)


def red_osrm(manejador) -> RedVialOsrm:
    """Crea el adaptador nearest con un transporte HTTP simulado."""
    return RedVialOsrm(httpx.Client(base_url="http://osrm:5000", transport=httpx.MockTransport(manejador)))


def prueba_nearest_pide_el_punto_en_longitud_latitud_y_devuelve_la_distancia() -> None:
    """Consulta nearest/v1/driving con un solo resultado y devuelve la distancia en metros del primer punto."""
    peticiones = []

    def manejador(peticion: httpx.Request) -> httpx.Response:
        """Registra la petición y responde como nearest."""
        peticiones.append(peticion)
        return httpx.Response(200, json={"code": "Ok", "waypoints": [{"distance": 12.4, "location": [-78.12, 0.35]}]})

    assert red_osrm(manejador).distancia_m(IBARRA) == 12.4
    assert peticiones[0].url.path == "/nearest/v1/driving/-78.1222,0.3517"
    assert dict(peticiones[0].url.params) == {"number": "1"}


def prueba_nearest_falla_si_osrm_no_responde_o_no_encuentra_via() -> None:
    """Un error de conexión o un código distinto de Ok se informan en español."""

    def caido(peticion: httpx.Request) -> httpx.Response:
        """Simula que OSRM está caído."""
        raise httpx.ConnectError("conexión rechazada")

    with pytest.raises(ErrorFuenteMatriz, match=r"^no se pudo consultar la vía más cercana en OSRM: conexión rechazada$"):
        red_osrm(caido).distancia_m(IBARRA)
    with pytest.raises(
        ErrorFuenteMatriz, match=r"^OSRM no devolvió la vía más cercana: respondió 400 con código NoSegment: sin vía$"
    ):
        red_osrm(lambda p: httpx.Response(400, json={"code": "NoSegment", "message": "sin vía"})).distancia_m(IBARRA)
