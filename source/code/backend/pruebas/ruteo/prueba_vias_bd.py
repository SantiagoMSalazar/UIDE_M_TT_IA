"""Pruebas de integración de las funciones almacenadas de vías y del comando trazar_corredores sobre PostgreSQL."""
import json
from io import StringIO

import httpx
import pytest
from django.core.management import call_command

from pruebas.ruteo.prueba_corredores import ruta_osrm
from ruteo.aplicacion.puertos import EstadoOficialVia, Institucion
from ruteo.aplicacion.vias import TrazarCorredores
from ruteo.dominio.modelo import Escuela, Punto
from ruteo.infraestructura.fuente_geometria_osrm import FuenteGeometriaOsrm
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres
from ruteo.infraestructura.repositorio_vias import RepositorioViasPostgres

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]


@pytest.fixture
def repositorio() -> RepositorioViasPostgres:
    """Repositorio con dos escuelas en Sagrario de Cotacachi y el corredor id-a trazado."""
    escuelas = RepositorioEscuelasPostgres()
    for amie, latitud in (("10H1", 0.29), ("10H2", 0.31)):
        escuelas.registrar(Institucion(Escuela(amie, amie, Punto(latitud, -78.26)), "COTACACHI", "SAGRARIO", "Fiscal"))
    repositorio = RepositorioViasPostgres()
    repositorio.registrar("id-a", "COTACACHI - APUELA", ((0.29, -78.26), (0.38, -78.48)), ((1, 2), (2, 1)))
    return repositorio


def prueba_centroide_de_la_parroquia(repositorio) -> None:
    """Promedia las escuelas de la parroquia y devuelve None si no tiene escuelas."""
    centro = repositorio.centroide_parroquia("COTACACHI", "SAGRARIO")

    assert (round(centro.latitud, 6), centro.longitud) == (0.3, -78.26)
    assert repositorio.centroide_parroquia("IBARRA", "ZULETA") is None


def prueba_registrar_es_idempotente_y_reemplaza_los_pares(repositorio) -> None:
    """Registrar de nuevo el mismo corredor actualiza descripción, geometría y pares sin duplicar."""
    repositorio.registrar("id-a", "COTACACHI - APUELA - GARCIA MORENO", ((0.1, -78.1), (0.2, -78.2)), ((5, 6), (6, 5)))

    corredor, = repositorio.listar()
    assert (corredor.descripcion, corredor.geometria) == ("COTACACHI - APUELA - GARCIA MORENO", ((0.1, -78.1), (0.2, -78.2)))
    assert repositorio.tramos() == (("id-a", 5, 6, None, None), ("id-a", 6, 5, None, None))
    assert repositorio.poblados() == ()


def prueba_registrar_guarda_la_provincia_o_imbabura_por_defecto(repositorio) -> None:
    """Sin provincia el corredor queda en IMBABURA; con provincia la guarda y registrar de nuevo la actualiza."""
    repositorio.registrar("id-b", "TULCAN - JULIO ANDRADE", ((0.8, -77.7),), ((7, 8),), provincia="PICHINCHA")
    repositorio.registrar("id-b", "TULCAN - JULIO ANDRADE", ((0.8, -77.7),), ((7, 8),), provincia="CARCHI")

    assert [(c.id_ecu911, c.provincia) for c in repositorio.listar()] == [("id-a", "IMBABURA"), ("id-b", "CARCHI")]


def prueba_registrar_guarda_nodos_y_pueblos_y_los_reemplaza(repositorio) -> None:
    """Guarda la coordenada de cada nodo (compartida entre corredores) y los pueblos del corredor; registrar de nuevo los reemplaza."""
    nodos = ((1, Punto(0.29, -78.26)), (2, Punto(0.3, -78.27)))
    repositorio.registrar("id-a", "COTACACHI - APUELA", ((0.29, -78.26),), ((1, 2), (2, 1)), nodos, (Punto(0.3, -78.26),))
    repositorio.registrar("id-b", "OTAVALO - COTACACHI", ((0.3, -78.27),), ((2, 3),), ((2, Punto(0.31, -78.27)),), ())
    repositorio.registrar(
        "id-a", "COTACACHI - APUELA", ((0.29, -78.26),), ((1, 2), (2, 1)), nodos[:1], (Punto(0.38, -78.48), Punto(0.3, -78.26))
    )

    assert repositorio.tramos() == (
        ("id-a", 1, 2, Punto(0.29, -78.26), Punto(0.31, -78.27)),
        ("id-a", 2, 1, Punto(0.31, -78.27), Punto(0.29, -78.26)),
        ("id-b", 2, 3, Punto(0.31, -78.27), None),
    )
    assert repositorio.poblados() == (("id-a", Punto(0.3, -78.26)), ("id-a", Punto(0.38, -78.48)))


def prueba_consulta_forzado_y_listado(repositorio) -> None:
    """Guarda consultas ignorando ids desconocidos, lista la última y separa el forzado del oficial."""
    repositorio.guardar_consulta([EstadoOficialVia("id-a", "a", "HABILITADA", "SN")])
    repositorio.guardar_consulta([EstadoOficialVia("id-a", "a", "CERRADA", "DERRUMBE"), EstadoOficialVia("id-x", "x", "CERRADA", "")])

    assert repositorio.forzar("id-a", "PARCIALMENTE HABILITADA") is True
    assert repositorio.forzar("id-x", "CERRADA") is False
    corredor, = repositorio.listar()
    assert (corredor.estado_oficial, corredor.observaciones, corredor.estado_forzado) == ("CERRADA", "DERRUMBE", "PARCIALMENTE HABILITADA")
    assert corredor.consultado_en is not None
    assert repositorio.forzar("id-a", None) is True
    assert repositorio.listar()[0].estado_forzado is None


def prueba_comando_traza_el_catalogo_de_forma_idempotente(repositorio, tmp_path, monkeypatch) -> None:
    """El comando lee el catálogo, traza con OSRM simulado y repetirlo deja los mismos pares."""
    catalogo = tmp_path / "corredores.json"
    catalogo.write_text(json.dumps({"corredores": [{
        "id": "id-b", "descripcion": "COTACACHI - APUELA", "provincia": "SUCUMBIOS",
        "lugares": [
            {"nombre": "Cotacachi", "canton": "COTACACHI", "parroquia": "SAGRARIO", "poblado": True},
            {"nombre": "Apuela", "latitud": 0.3865, "longitud": -78.4874, "manual": True, "poblado": False},
        ],
    }]}), encoding="utf-8")
    osrm = FuenteGeometriaOsrm(httpx.Client(base_url="http://osrm:5000", transport=httpx.MockTransport(ruta_osrm)))
    monkeypatch.setattr(
        "ruteo.management.commands.trazar_corredores.construir_trazar_corredores",
        lambda: TrazarCorredores(RepositorioViasPostgres(), osrm),
    )

    for _ in range(2):
        salida = StringIO()
        call_command("trazar_corredores", str(catalogo), stdout=salida)

    assert "COTACACHI - APUELA: Cotacachi (0.30000, -78.26000) → Apuela (0.38650, -78.48740); 25.3 km; 6 pares" in salida.getvalue()
    assert [t[:3] for t in repositorio.tramos() if t[0] == "id-b"] == [
        ("id-b", 11, 12), ("id-b", 12, 11), ("id-b", 12, 13), ("id-b", 13, 12), ("id-b", 13, 14), ("id-b", 14, 13),
    ]
    assert [t[3] for t in repositorio.tramos() if t[0] == "id-b"][:3:2] == [Punto(0.29, -78.26), Punto(0.35, -78.4)]
    assert [(round(p.latitud, 6), p.longitud) for i, p in repositorio.poblados() if i == "id-b"] == [(0.3, -78.26)]
    assert [(c.id_ecu911, c.provincia) for c in repositorio.listar()] == [("id-a", "IMBABURA"), ("id-b", "SUCUMBIOS")]
