"""Pruebas de la geometría por calles de las rutas: adaptador OSRM route, caso de uso y GET .../geometrias/."""
import httpx
import pytest
from django.urls import resolve
from rest_framework.test import APIRequestFactory

from cuentas.dominio.perfiles import Perfil
from pruebas.cuentas.apoyo import autenticar
from pruebas.ruteo.prueba_bodegas import OTAVALO
from pruebas.ruteo.prueba_ejecutar_ruteo import DEPOSITO, ESCUELAS, RepositorioEjecucionesMemoria, velocidades
from pruebas.ruteo.prueba_vias import A, B, RepositorioViasMemoria
from ruteo.aplicacion.puertos import (
    Ejecucion, ErrorFuenteMatriz, FuenteGeometria, Parada, RutaProgramada, ViaEjecucion,
)
from ruteo.aplicacion.trazar_geometrias import EjecucionInexistente, Geometria, TrazarGeometrias
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.bodegas import Bodega
from ruteo.dominio.modelo import Escenario, Punto
from ruteo.dominio.vias import version_velocidades
from ruteo.infraestructura.fuente_geometria_osrm import FuenteGeometriaOsrm
from ruteo.presentacion.vistas import VistaGeometrias

PUNTOS = (Punto(0.3517, -78.1222), Punto(0.3243, -78.2132))


def crear_fuente(manejador) -> FuenteGeometriaOsrm:
    """Crea el adaptador con un transporte HTTP simulado."""
    return FuenteGeometriaOsrm(httpx.Client(base_url="http://osrm:5000", transport=httpx.MockTransport(manejador)))


def prueba_pide_la_ruta_completa_en_geojson_y_devuelve_latitud_longitud() -> None:
    """Consulta route/v1/driving en orden longitud,latitud y voltea cada par GeoJSON a (latitud, longitud)."""
    peticiones = []

    def manejador(peticion: httpx.Request) -> httpx.Response:
        """Registra la petición y devuelve una ruta GeoJSON."""
        peticiones.append(peticion)
        geometria = {"type": "LineString", "coordinates": [[-78.1222, 0.3517], [-78.15, 0.34], [-78.2132, 0.3243]]}
        return httpx.Response(200, json={"code": "Ok", "routes": [{"geometry": geometria}]})

    coordenadas = crear_fuente(manejador).trazar(PUNTOS)

    assert coordenadas == [(0.3517, -78.1222), (0.34, -78.15), (0.3243, -78.2132)]
    assert peticiones[0].url.path == "/route/v1/driving/-78.1222,0.3517;-78.2132,0.3243"
    assert dict(peticiones[0].url.params) == {
        "overview": "full", "geometries": "geojson", "continue_straight": "false"
    }


def prueba_falla_si_osrm_no_devuelve_la_ruta() -> None:
    """Un código distinto de Ok se informa con el estado, el código y el mensaje de OSRM."""
    respuesta = httpx.Response(400, json={"code": "NoRoute", "message": "Impossible route between points"})

    with pytest.raises(
        ErrorFuenteMatriz, match=r"^OSRM no devolvió la ruta: respondió 400 con código NoRoute: Impossible route between points$"
    ):
        crear_fuente(lambda peticion: respuesta).trazar(PUNTOS)


def prueba_falla_si_osrm_no_responde() -> None:
    """Un error de conexión se traduce en un error de la fuente con mensaje en español."""

    def manejador(peticion: httpx.Request) -> httpx.Response:
        """Simula que OSRM está caído."""
        raise httpx.ConnectError("conexión rechazada")

    with pytest.raises(ErrorFuenteMatriz, match=r"^no se pudo consultar la ruta en OSRM: conexión rechazada$"):
        crear_fuente(manejador).trazar(PUNTOS)


class FuenteRecta(FuenteGeometria):
    def __init__(self) -> None:
        """Registra los puntos de cada trazado."""
        self.trazados: list[list[Punto]] = []

    def trazar(self, puntos):
        """Devuelve los mismos puntos como (latitud, longitud)."""
        self.trazados.append(list(puntos))
        return [(p.latitud, p.longitud) for p in puntos]


class FuenteRegistrada(FuenteRecta):
    def __init__(self, eventos: list) -> None:
        """Registra cada trazado en la lista de eventos dada."""
        super().__init__()
        self._eventos = eventos

    def trazar(self, puntos):
        """Anota el trazado y devuelve los mismos puntos."""
        self._eventos.append("trazar")
        return super().trazar(puntos)


class FuenteCaida(FuenteGeometria):
    def trazar(self, puntos):
        """Simula que OSRM no responde."""
        raise ErrorFuenteMatriz("OSRM no responde")


def guardar_ejecucion(vias: tuple[ViaEjecucion, ...] = (), bodega: Bodega | None = None) -> RepositorioEjecucionesMemoria:
    """Guarda una ejecución del usuario 1 con dos rutas en desorden, la 2 con una escuela y la 1 con dos, y el estado de vías y la bodega dados."""
    rutas = (
        RutaProgramada(2, 1, 2, 5000.0, (Parada(ESCUELAS[2], 27000),)),
        RutaProgramada(1, 1, 1, 9000.0, (Parada(ESCUELAS[1], 27000), Parada(ESCUELAS[0], 28800))),
    )
    ejecuciones = RepositorioEjecucionesMemoria()
    ejecuciones.guardar(Ejecucion(Escenario(), ParametrosAco(), True, 14000.0, 1.0, (), rutas, vias=vias, usuario_id=1, bodega=bodega))
    return ejecuciones


def prueba_traza_cada_ruta_del_deposito_a_sus_escuelas_y_de_vuelta_en_orden_de_numero() -> None:
    """Cada ruta va depósito → paradas en orden → depósito y las geometrías salen ordenadas por número."""
    fuente = FuenteRecta()

    geometrias = TrazarGeometrias(guardar_ejecucion(), fuente, DEPOSITO, velocidades()).ejecutar(1)

    uno = [DEPOSITO, ESCUELAS[1].ubicacion, ESCUELAS[0].ubicacion, DEPOSITO]
    dos = [DEPOSITO, ESCUELAS[2].ubicacion, DEPOSITO]
    assert [g.numero for g in geometrias] == [1, 2]
    assert sorted(fuente.trazados, key=len, reverse=True) == [uno, dos]
    assert geometrias[0] == Geometria(1, [(p.latitud, p.longitud) for p in uno])


def prueba_traza_la_escuela_dividida_en_cada_ruta_que_la_atiende() -> None:
    """Una escuela con entregas en dos rutas aparece como parada en el trazado de cada una."""
    rutas = (
        RutaProgramada(1, 1, 1, 10000.0, (Parada(ESCUELAS[0], 27000, 15000),), 15000),
        RutaProgramada(2, 1, 2, 15000.0, (Parada(ESCUELAS[0], 27000, 5000), Parada(ESCUELAS[1], 28800, 4000)), 9000),
    )
    ejecuciones = RepositorioEjecucionesMemoria()
    ejecuciones.guardar(Ejecucion(Escenario(), ParametrosAco(), True, 25000.0, 1.0, (), rutas, usuario_id=1))
    fuente = FuenteRecta()

    geometrias = TrazarGeometrias(ejecuciones, fuente, DEPOSITO, velocidades()).ejecutar(1)

    assert [g.numero for g in geometrias] == [1, 2]
    assert fuente.trazados == [
        [DEPOSITO, ESCUELAS[0].ubicacion, DEPOSITO],
        [DEPOSITO, ESCUELAS[0].ubicacion, ESCUELAS[1].ubicacion, DEPOSITO],
    ]


def prueba_traza_desde_la_bodega_guardada_y_no_desde_el_deposito() -> None:
    """Una ejecución con bodega va y vuelve a la bodega guardada; sin bodega (anterior a este corte) usa el depósito configurado."""
    fuente = FuenteRecta()

    TrazarGeometrias(guardar_ejecucion(bodega=Bodega(5, "Sur", OTAVALO, 6 * 3600)), fuente, DEPOSITO, velocidades()).ejecutar(1)

    assert {(t[0], t[-1]) for t in fuente.trazados} == {(OTAVALO, OTAVALO)}


def prueba_falla_si_la_ejecucion_no_existe() -> None:
    """Un id desconocido se informa con el mensaje exacto."""
    with pytest.raises(EjecucionInexistente, match=r"^no existe la ejecución 99$"):
        TrazarGeometrias(RepositorioEjecucionesMemoria(), FuenteRecta(), DEPOSITO, velocidades()).ejecutar(99)


def prueba_traza_con_las_velocidades_de_la_ejecucion_y_no_con_las_vigentes() -> None:
    """Rearma las filas con el estado de vías guardado en la ejecución, las aplica y traza todas las rutas antes de soltarlas."""
    vias, eventos = RepositorioViasMemoria(), []
    vias.forzar(B, "CERRADA")
    ejecuciones = guardar_ejecucion((ViaEjecucion(A, "corredor a", "CERRADA"), ViaEjecucion(B, "corredor b", "HABILITADA")))

    TrazarGeometrias(ejecuciones, FuenteRegistrada(eventos), DEPOSITO, velocidades(vias, eventos)).ejecutar(1)

    filas = ((1, 2, 0), (2, 1, 0))
    assert eventos == [("aplicar", filas, version_velocidades(filas)), "trazar", "trazar", "liberar"]


def prueba_una_ejecucion_sin_estado_de_vias_traza_con_las_velocidades_base() -> None:
    """Sin vías guardadas aplica la versión base vacía aunque haya corredores cerrados vigentes."""
    vias, eventos = RepositorioViasMemoria(), []
    vias.forzar(A, "CERRADA")

    TrazarGeometrias(guardar_ejecucion(), FuenteRegistrada(eventos), DEPOSITO, velocidades(vias, eventos)).ejecutar(1)

    assert eventos == [("aplicar", (), ""), "trazar", "trazar", "liberar"]


def consultar(identificador: int, ejecuciones, fuente, perfil=Perfil.PROVEEDOR, usuario_id: int = 1):
    """Invoca la vista de geometrías con adaptadores falsos y el usuario dado y devuelve la respuesta."""
    vista = VistaGeometrias.as_view(fabrica_caso_uso=lambda: TrazarGeometrias(ejecuciones, fuente, DEPOSITO, velocidades()))
    peticion = autenticar(APIRequestFactory().get(f"/api/ruteo/ejecuciones/{identificador}/geometrias/"), perfil, usuario_id)
    return vista(peticion, ejecucion_id=identificador)


def prueba_get_de_otro_proveedor_responde_404_sin_trazar_y_el_especialista_ti_la_ve() -> None:
    """Otro proveedor recibe 404 sin consultar OSRM; el especialista TI recibe las geometrías."""
    fuente = FuenteRecta()

    otro = consultar(1, guardar_ejecucion(), fuente, usuario_id=2)

    assert (otro.status_code, otro.data, fuente.trazados) == (404, {"detalle": "no existe la ejecución 1"}, [])
    assert consultar(1, guardar_ejecucion(), fuente, Perfil.ESPECIALISTA_TI, usuario_id=3).status_code == 200


def prueba_la_ruta_de_geometrias_apunta_a_su_vista() -> None:
    """La URL de geometrías resuelve a VistaGeometrias con el id entero."""
    coincidencia = resolve("/api/ruteo/ejecuciones/7/geometrias/")

    assert coincidencia.func.view_class is VistaGeometrias
    assert coincidencia.kwargs == {"ejecucion_id": 7}
    assert coincidencia.url_name == "geometrias"


def prueba_get_responde_200_con_una_geometria_por_ruta() -> None:
    """Devuelve numero y coordenadas [lat, lon] de cada ruta en orden de número."""
    respuesta = consultar(1, guardar_ejecucion(), FuenteRecta())

    assert respuesta.status_code == 200
    assert respuesta.data == [
        {"numero": 1, "coordenadas": [[p.latitud, p.longitud] for p in (DEPOSITO, ESCUELAS[1].ubicacion, ESCUELAS[0].ubicacion, DEPOSITO)]},
        {"numero": 2, "coordenadas": [[p.latitud, p.longitud] for p in (DEPOSITO, ESCUELAS[2].ubicacion, DEPOSITO)]},
    ]


def prueba_get_responde_404_si_la_ejecucion_no_existe() -> None:
    """Un id desconocido responde 404 con el detalle exacto."""
    respuesta = consultar(99, RepositorioEjecucionesMemoria(), FuenteRecta())

    assert respuesta.status_code == 404
    assert respuesta.data == {"detalle": "no existe la ejecución 99"}


def prueba_get_responde_503_si_osrm_falla() -> None:
    """Un fallo de OSRM al trazar se informa como servicio no disponible."""
    respuesta = consultar(1, guardar_ejecucion(), FuenteCaida())

    assert respuesta.status_code == 503
    assert respuesta.data == {"detalle": "OSRM no responde"}
