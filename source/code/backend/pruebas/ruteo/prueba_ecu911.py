"""Pruebas del adaptador del servicio de estado de vías del ECU 911 y del respaldo con la última consulta."""
import ssl
from datetime import timedelta

import httpx
import pytest

from pruebas.ruteo.prueba_vias import AHORA, RepositorioViasMemoria
from ruteo.aplicacion.puertos import ErrorFuenteVias, EstadoOficialVia
from ruteo.aplicacion.vias import CalcularVelocidades, ConsultarVias
from ruteo.infraestructura import fabrica
from ruteo.infraestructura.fuente_estado_vias_ecu911 import FuenteEstadoViasEcu911

COTACACHI, QUIROGA = "651783ad-5350-42f1-8b2e-0edf1a5445a4", "b869e3df-a531-4a4b-a374-ed6698aa0d7b"
MIRA, LAGO_AGRIO = "dd8a40be-f50a-46c5-83eb-bdd57d4f0e3b", "72cd2d7c-383f-4713-a741-a7af97725a48"


def via(identificador: str, descripcion: str, provincia: str, estado: str, observaciones: str) -> dict:
    """Arma una vía con la estructura recortada de la respuesta real del ECU 911."""
    return {
        "id": identificador, "descripcion": descripcion, "codigo": None, "estado_actual_id": 593,
        "observaciones": observaciones, "modified": "2026-11-09 11:32:00", "estado": "A",
        "EstadoActual": {"id": 593, "grupo_id": 24, "nombre": estado, "estado": "A"},
        "Provincia": {"id": 11, "descripcion": provincia, "tipo": "A", "codigo": "10"},
        "Canton": {"id": 120, "descripcion": "COTACACHI", "tipo": "C"},
        "ViaAlterna": [], "DetalleViaAlterna": [],
    }


RESPUESTA = {
    "code": 200,
    "total": 3,
    "data": [
        via("ff8fc6ef", "GUARANDA VIA A AMBATO", "BOLIVAR", "CERRADA", "DERRUMBE"),
        via(COTACACHI, "COTACACHI- APUELA-GARCIA MORENO", "IMBABURA", "HABILITADA", "SN"),
        via(QUIROGA, "QUIROGA -OTAVALO", "IMBABURA", "PARCIALMENTE HABILITADA", "CERRADA POR MANIFESTACIONES"),
    ],
}


VECINAS = RESPUESTA["data"] + [
    via(MIRA, "EL ANGEL - MIRA", "CARCHI", "CERRADA", "DESLAVE"),
    via("f18b0dd3", "ESMERALDAS - CAMARONES - COLOPE", "ESMERALDAS", "HABILITADA", ""),
    via("07ef6f74", "ALOAG-SANTO DOMINGO", "PICHINCHA", "HABILITADA CON RESTRICCIÓN VEHICULAR", ""),
    via(LAGO_AGRIO, "LAGO AGRIO-EL REVENTADOR", "SUCUMBIOS ", "PARCIALMENTE HABILITADA", None),
]


def crear_fuente(manejador) -> FuenteEstadoViasEcu911:
    """Crea el adaptador con un transporte HTTP simulado."""
    return FuenteEstadoViasEcu911(httpx.Client(base_url="https://ecu911.gob.ec", transport=httpx.MockTransport(manejador)))


def prueba_consulta_las_vias_activas_y_filtra_imbabura() -> None:
    """Pide ViasWeb.php con estado=A y extrae id, descripción, EstadoActual.nombre y observaciones de Imbabura."""
    peticiones = []

    def manejador(peticion: httpx.Request) -> httpx.Response:
        """Registra la petición y devuelve la respuesta recortada."""
        peticiones.append(peticion)
        return httpx.Response(200, json=RESPUESTA)

    estados = crear_fuente(manejador).consultar()

    assert estados == (
        EstadoOficialVia(COTACACHI, "COTACACHI- APUELA-GARCIA MORENO", "HABILITADA", "SN"),
        EstadoOficialVia(QUIROGA, "QUIROGA -OTAVALO", "PARCIALMENTE HABILITADA", "CERRADA POR MANIFESTACIONES"),
    )
    assert peticiones[0].url.path == "/Services/WSVias/ViasWeb.php"
    assert dict(peticiones[0].url.params) == {"estado": "A", "limit": "1000", "start": "0"}


@pytest.mark.parametrize(
    ("manejador", "mensaje"),
    [
        (lambda p: (_ for _ in ()).throw(httpx.ConnectTimeout("tiempo agotado")), "tiempo agotado"),
        (lambda p: httpx.Response(500, text="error"), "respondió 500"),
        (lambda p: httpx.Response(200, text="<html>"), "respuesta inválida"),
        (lambda p: httpx.Response(200, json={"data": [{"id": "x"}]}), "respuesta inválida"),
    ],
)
def prueba_errores_del_servicio_se_informan_en_espanol(manejador, mensaje: str) -> None:
    """Caídas, códigos de error y respuestas con otra forma se traducen en ErrorFuenteVias."""
    with pytest.raises(ErrorFuenteVias, match=rf"^no se pudo consultar el estado de vías del ECU 911: .*{mensaje}"):
        crear_fuente(manejador).consultar()


def prueba_si_el_ecu911_falla_se_usa_la_ultima_consulta() -> None:
    """Con el adaptador real: primero guarda la consulta y, si después falla, la devuelve con su antigüedad."""
    repositorio = RepositorioViasMemoria(ids=(COTACACHI, QUIROGA))
    ConsultarVias(crear_fuente(lambda p: httpx.Response(200, json=RESPUESTA)), repositorio, lambda: AHORA).ejecutar()

    estado = ConsultarVias(
        crear_fuente(lambda p: httpx.Response(503)), repositorio, lambda: AHORA + timedelta(minutes=30)
    ).ejecutar()

    assert (estado.actualizado, estado.antiguedad_s) == (False, 1800)
    assert estado.aviso.startswith("no se pudo consultar el estado de vías del ECU 911: ")
    assert [(c.id_ecu911, c.estado_oficial) for c in estado.corredores] == [
        (COTACACHI, "HABILITADA"), (QUIROGA, "PARCIALMENTE HABILITADA"),
    ]

def prueba_el_cliente_confia_en_el_intermedio_de_sectigo_que_el_servidor_omite() -> None:
    """El ECU 911 no envía su certificado intermedio; el cliente lo trae y mantiene la verificación activa."""
    from ruteo.infraestructura.fabrica import contexto_tls_ecu911

    contexto = contexto_tls_ecu911()
    emisores = {dict(campo[0] for campo in ca["subject"]).get("commonName") for ca in contexto.get_ca_certs()}

    assert "Sectigo Public Server Authentication CA DV R36" in emisores
    assert contexto.verify_mode == ssl.CERT_REQUIRED
    assert contexto.check_hostname is True


def prueba_por_defecto_conserva_imbabura_y_sus_cuatro_provincias_vecinas(monkeypatch) -> None:
    """La fuente armada con la configuración conserva Imbabura, Carchi, Esmeraldas, Pichincha y Sucumbíos y descarta Bolívar."""
    cliente = httpx.Client(
        base_url="https://ecu911.gob.ec",
        transport=httpx.MockTransport(lambda p: httpx.Response(200, json={"code": 200, "data": VECINAS})),
    )
    monkeypatch.setattr(fabrica, "cliente_ecu911", lambda: cliente)

    estados = fabrica.construir_fuente_estado_vias().consultar()

    assert [e.descripcion for e in estados] == [
        "COTACACHI- APUELA-GARCIA MORENO", "QUIROGA -OTAVALO", "EL ANGEL - MIRA", "ESMERALDAS - CAMARONES - COLOPE",
        "ALOAG-SANTO DOMINGO", "LAGO AGRIO-EL REVENTADOR",
    ]
    assert estados[-1] == EstadoOficialVia(LAGO_AGRIO, "LAGO AGRIO-EL REVENTADOR", "PARCIALMENTE HABILITADA", "")


def prueba_las_provincias_se_configuran_sin_distinguir_mayusculas_ni_espacios() -> None:
    """Con una sola provincia configurada solo quedan sus vías."""
    fuente = FuenteEstadoViasEcu911(
        httpx.Client(base_url="https://ecu911.gob.ec", transport=httpx.MockTransport(
            lambda p: httpx.Response(200, json={"code": 200, "data": VECINAS})
        )),
        (" sucumbios",),
    )

    assert [e.id_ecu911 for e in fuente.consultar()] == [LAGO_AGRIO]


def prueba_las_vias_vecinas_del_catalogo_se_guardan_y_cambian_las_velocidades_como_las_de_imbabura() -> None:
    """Una vía vecina trazada guarda su estado oficial; cerrada va a 0 km/h y parcial a la velocidad reducida."""
    repositorio = RepositorioViasMemoria(ids=(QUIROGA, MIRA, LAGO_AGRIO))
    repositorio.pares = {QUIROGA: ((1, 2),), MIRA: ((3, 4),), LAGO_AGRIO: ((5, 6),)}
    fuente = FuenteEstadoViasEcu911(
        httpx.Client(base_url="https://ecu911.gob.ec", transport=httpx.MockTransport(
            lambda p: httpx.Response(200, json={"code": 200, "data": VECINAS})
        )),
        ("IMBABURA", "CARCHI", "SUCUMBIOS"),
    )

    estado = ConsultarVias(fuente, repositorio, lambda: AHORA).ejecutar()

    assert [(c.id_ecu911, c.estado_efectivo) for c in estado.corredores] == [
        (LAGO_AGRIO, "PARCIALMENTE HABILITADA"), (QUIROGA, "PARCIALMENTE HABILITADA"), (MIRA, "CERRADA"),
    ]
    assert [e.id_ecu911 for e in repositorio.consultas[0]] == [QUIROGA, MIRA, LAGO_AGRIO]
    assert CalcularVelocidades(repositorio, 10).ejecutar().filas == ((1, 2, 10), (3, 4, 0), (5, 6, 10))
