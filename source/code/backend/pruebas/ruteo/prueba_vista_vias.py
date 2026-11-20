"""Pruebas de los endpoints /api/ruteo/vias/ y /api/ruteo/vias/<id>/forzado/."""
from dataclasses import replace

from django.urls import resolve
from rest_framework.test import APIRequestFactory

from pruebas.cuentas.apoyo import autenticar
from pruebas.ruteo.prueba_vias import AHORA, A, B, ESTADOS, FuenteFija, RepositorioViasMemoria
from ruteo.aplicacion.vias import ConsultarVias, ForzarEstadoVia
from ruteo.presentacion.vistas import VistaForzadoVia, VistaVias


def listar_vias(repositorio, fuente):
    """Invoca GET /api/ruteo/vias/ con adaptadores falsos."""
    caso = ConsultarVias(fuente, repositorio, lambda: AHORA)
    return VistaVias.as_view(fabrica_caso_uso=lambda: caso)(autenticar(APIRequestFactory().get("/api/ruteo/vias/")))


def forzado(metodo: str, identificador: str, repositorio, cuerpo=None):
    """Invoca PUT o DELETE /api/ruteo/vias/<id>/forzado/ con el repositorio dado."""
    vista = VistaForzadoVia.as_view(fabrica_caso_uso=lambda: ForzarEstadoVia(repositorio))
    peticion = autenticar(
        getattr(APIRequestFactory(), metodo)(f"/api/ruteo/vias/{identificador}/forzado/", cuerpo, format="json")
    )
    return vista(peticion, id_ecu911=identificador)


def prueba_las_rutas_apuntan_a_sus_vistas() -> None:
    """Las URL públicas resuelven a las vistas de vías con el id como texto."""
    assert resolve("/api/ruteo/vias/").func.view_class is VistaVias
    coincidencia = resolve("/api/ruteo/vias/651783ad-5350/forzado/")
    assert coincidencia.func.view_class is VistaForzadoVia
    assert coincidencia.kwargs == {"id_ecu911": "651783ad-5350"}


def prueba_get_vias_responde_200_con_cada_corredor() -> None:
    """Devuelve el estado de la consulta y cada corredor con sus estados, observaciones, fecha y geometría."""
    respuesta = listar_vias(RepositorioViasMemoria(), FuenteFija(ESTADOS))

    assert respuesta.status_code == 200
    assert respuesta.data == {
        "actualizado": True,
        "aviso": None,
        "antiguedad_s": 0,
        "corredores": [
            {
                "id": A, "descripcion": "corredor id-a", "provincia": "IMBABURA", "estado_oficial": "CERRADA", "estado_forzado": None,
                "estado_efectivo": "CERRADA", "observaciones": "DERRUMBE", "consultado_en": "2026-11-17T12:00:00+00:00",
                "geometria": [[0.1, -78.1], [0.2, -78.2]],
            },
            {
                "id": B, "descripcion": "corredor id-b", "provincia": "IMBABURA", "estado_oficial": None, "estado_forzado": None,
                "estado_efectivo": None, "observaciones": None, "consultado_en": None,
                "geometria": [[0.1, -78.1], [0.2, -78.2]],
            },
        ],
    }


def prueba_get_vias_y_el_forzado_devuelven_la_provincia_de_cada_corredor() -> None:
    """Cada corredor sale con su provincia, también el que devuelven el forzado y su retiro."""
    repositorio = RepositorioViasMemoria()
    repositorio.corredores[B] = replace(repositorio.corredores[B], provincia="CARCHI")

    respuesta = listar_vias(repositorio, FuenteFija(ESTADOS))
    forzada = forzado("put", B, repositorio, {"estado": "CERRADA"})
    quitada = forzado("delete", B, repositorio)

    assert [(c["id"], c["provincia"]) for c in respuesta.data["corredores"]] == [(A, "IMBABURA"), (B, "CARCHI")]
    assert (forzada.status_code, forzada.data["provincia"], forzada.data["estado_efectivo"]) == (200, "CARCHI", "CERRADA")
    assert (quitada.status_code, quitada.data["provincia"], quitada.data["estado_forzado"]) == (200, "CARCHI", None)


def prueba_get_vias_informa_el_respaldo_si_el_ecu911_falla() -> None:
    """Con el servicio caído responde 200 con actualizado falso y el aviso."""
    respuesta = listar_vias(RepositorioViasMemoria(), FuenteFija(error="no se pudo consultar el ECU 911: caído"))

    assert respuesta.status_code == 200
    assert (respuesta.data["actualizado"], respuesta.data["aviso"]) == (False, "no se pudo consultar el ECU 911: caído")


def prueba_put_forzado_responde_200_con_el_corredor() -> None:
    """Forzar un estado válido devuelve el corredor con el forzado y el efectivo."""
    repositorio = RepositorioViasMemoria()

    respuesta = forzado("put", A, repositorio, {"estado": "HABILITADA CON RESTRICCIÓN VEHICULAR"})

    assert respuesta.status_code == 200
    assert (respuesta.data["id"], respuesta.data["estado_forzado"], respuesta.data["estado_efectivo"]) == (
        A, "HABILITADA CON RESTRICCIÓN VEHICULAR", "HABILITADA CON RESTRICCIÓN VEHICULAR",
    )


def prueba_put_forzado_responde_400_con_estado_invalido_o_ausente() -> None:
    """Un estado inválido o ausente responde 400 con el detalle y no fuerza nada."""
    repositorio = RepositorioViasMemoria()

    invalido = forzado("put", A, repositorio, {"estado": "ABIERTA"})
    ausente = forzado("put", A, repositorio, {})

    detalle = "estado inválido: {}; use CERRADA, PARCIALMENTE HABILITADA, HABILITADA CON RESTRICCIÓN VEHICULAR o HABILITADA"
    assert (invalido.status_code, invalido.data) == (400, {"detalle": detalle.format("ABIERTA")})
    assert (ausente.status_code, ausente.data) == (400, {"detalle": detalle.format("None")})
    assert repositorio.corredores[A].estado_forzado is None


def prueba_put_y_delete_forzado_responden_404_si_no_existe() -> None:
    """Un id desconocido responde 404 con el detalle exacto."""
    repositorio = RepositorioViasMemoria()

    for respuesta in (forzado("put", "id-x", repositorio, {"estado": "CERRADA"}), forzado("delete", "id-x", repositorio)):
        assert (respuesta.status_code, respuesta.data) == (404, {"detalle": "no existe el corredor id-x"})


def prueba_delete_forzado_quita_el_estado() -> None:
    """Quitar el forzado responde 200 con el corredor sin estado forzado."""
    repositorio = RepositorioViasMemoria()
    forzado("put", A, repositorio, {"estado": "CERRADA"})

    respuesta = forzado("delete", A, repositorio)

    assert (respuesta.status_code, respuesta.data["estado_forzado"]) == (200, None)
