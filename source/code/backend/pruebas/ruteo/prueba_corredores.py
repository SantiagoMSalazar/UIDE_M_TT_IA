"""Pruebas del catálogo de corredores de Imbabura y de su trazado con el servicio route de OSRM."""
import json

import httpx
import pytest
from django.conf import settings

from pruebas.ruteo.prueba_vias import RepositorioViasMemoria
from ruteo.aplicacion.vias import CorredorCatalogo, Lugar, LugarSinUbicar, TrazarCorredores
from ruteo.dominio.modelo import Punto
from ruteo.infraestructura.fuente_geometria_osrm import ErrorRutaOsrm, FuenteGeometriaOsrm
from ruteo.management.commands.trazar_corredores import leer_catalogo

CATALOGO = settings.DIRECTORIO_BD / "datos" / "corredores_imbabura.json"


def ruta_osrm(peticion: httpx.Request) -> httpx.Response:
    """Simula route de OSRM con dos tramos que comparten la coordenada del punto de paso y un nodo por coordenada."""
    geometria = {"type": "LineString", "coordinates": [[-78.26, 0.29], [-78.4, 0.35], [-78.48, 0.38], [-78.5, 0.39]]}
    tramos = [{"annotation": {"nodes": [11, 12, 13]}}, {"annotation": {"nodes": [13, 14]}}]
    return httpx.Response(200, json={"code": "Ok", "routes": [{"distance": 25300.0, "geometry": geometria, "legs": tramos}]})


class RepositorioConParroquias(RepositorioViasMemoria):
    def centroide_parroquia(self, canton, parroquia):
        """Ubica solo la parroquia SAGRARIO de COTACACHI."""
        return Punto(0.2968, -78.2657) if (canton, parroquia) == ("COTACACHI", "SAGRARIO") else None


def fuente(peticiones: list) -> FuenteGeometriaOsrm:
    """Crea la fuente OSRM simulada que registra sus peticiones."""
    def manejador(peticion: httpx.Request) -> httpx.Response:
        """Registra la petición y responde la ruta simulada."""
        peticiones.append(peticion)
        return ruta_osrm(peticion)

    return FuenteGeometriaOsrm(httpx.Client(base_url="http://osrm:5000", transport=httpx.MockTransport(manejador)))


CORREDOR = CorredorCatalogo(
    "id-a", "COTACACHI- APUELA",
    (Lugar("Cotacachi", "COTACACHI", "SAGRARIO", poblado=True), Lugar("Apuela", punto=Punto(0.3865, -78.4874))),
)


def prueba_traza_cada_corredor_por_sus_lugares_y_guarda_los_pares() -> None:
    """Resuelve parroquias y puntos manuales, pide la ruta con nodos y guarda geometría, pares, nodos y solo los pueblos."""
    repositorio, peticiones = RepositorioConParroquias(), []

    resumen, = TrazarCorredores(repositorio, fuente(peticiones)).ejecutar([CORREDOR])

    assert peticiones[0].url.path == "/route/v1/driving/-78.2657,0.2968;-78.4874,0.3865"
    assert dict(peticiones[0].url.params) == {"overview": "full", "geometries": "geojson", "annotations": "nodes"}
    assert repositorio.registrados["id-a"] == (
        "COTACACHI- APUELA",
        ((0.29, -78.26), (0.35, -78.4), (0.38, -78.48), (0.39, -78.5)),
        ((11, 12), (12, 11), (12, 13), (13, 12), (13, 14), (14, 13)),
        ((11, Punto(0.29, -78.26)), (12, Punto(0.35, -78.4)), (13, Punto(0.38, -78.48)), (14, Punto(0.39, -78.5))),
        (Punto(0.2968, -78.2657),),
    )
    assert (resumen.id_ecu911, resumen.distancia_m, resumen.pares) == ("id-a", 25300.0, 6)
    assert resumen.puntos == (("Cotacachi", Punto(0.2968, -78.2657)), ("Apuela", Punto(0.3865, -78.4874)))


def prueba_falla_si_la_geometria_no_coincide_con_los_nodos() -> None:
    """Si OSRM no entrega una coordenada por nodo en cada tramo, el trazado se detiene."""
    def corta(peticion: httpx.Request) -> httpx.Response:
        """Responde la ruta simulada sin su última coordenada."""
        datos = ruta_osrm(peticion).json()
        datos["routes"][0]["geometry"]["coordinates"].pop()
        return httpx.Response(200, json=datos)

    osrm = FuenteGeometriaOsrm(httpx.Client(base_url="http://osrm:5000", transport=httpx.MockTransport(corta)))

    with pytest.raises(ErrorRutaOsrm, match=r"^la geometría de OSRM tiene 3 coordenadas y sus tramos esperan 4$"):
        osrm.trazar_con_nodos([Punto(0.29, -78.26), Punto(0.39, -78.5)])


def prueba_falla_si_un_lugar_no_se_puede_ubicar() -> None:
    """Una parroquia sin escuelas registradas detiene el trazado con un mensaje en español."""
    corredor = CorredorCatalogo("id-b", "X - Y", (Lugar("Zuleta", "IBARRA", "ZULETA"),))

    with pytest.raises(LugarSinUbicar, match=r"^no se pudo ubicar Zuleta \(IBARRA, ZULETA\) del corredor X - Y$"):
        TrazarCorredores(RepositorioConParroquias(), fuente([])).ejecutar([corredor])


def prueba_el_catalogo_tiene_los_16_corredores_con_lugares_ubicables() -> None:
    """Cada corredor tiene id único, descripción y al menos dos lugares con parroquia o coordenadas manuales."""
    catalogo = leer_catalogo(CATALOGO)
    datos = json.loads(CATALOGO.read_text(encoding="utf-8"))

    assert len(catalogo) == 16
    assert len({c.id_ecu911 for c in catalogo}) == 16
    assert all(c.descripcion and len(c.lugares) >= 2 for c in catalogo)
    assert all((l.canton and l.parroquia) or l.punto for c in catalogo for l in c.lugares)
    assert all(
        lugar.get("manual") is True
        for corredor in datos["corredores"] for lugar in corredor["lugares"] if "latitud" in lugar
    )


def prueba_el_catalogo_marca_los_pueblos_y_los_puntos_sobre_la_via() -> None:
    """Cada lugar dice si es pueblo; los de parroquia lo son y los puntos sobre la vía o lagunas no."""
    datos = json.loads(CATALOGO.read_text(encoding="utf-8"))
    lugares = [lugar for corredor in datos["corredores"] for lugar in corredor["lugares"]]

    assert all(isinstance(lugar["poblado"], bool) for lugar in lugares)
    assert all(lugar["poblado"] for lugar in lugares if "parroquia" in lugar)
    assert {lugar["nombre"] for lugar in lugares if not lugar["poblado"]} == {
        "Cajas", "El Juncal", "García Moreno", "Lita", "E35 Antonio Ante", "Tangalí", "Cuicocha", "Laguna de Cuicocha",
        "Pinsaquí",
    }
    assert [l.poblado for l in leer_catalogo(CATALOGO)[0].lugares] == [True, True, True]
