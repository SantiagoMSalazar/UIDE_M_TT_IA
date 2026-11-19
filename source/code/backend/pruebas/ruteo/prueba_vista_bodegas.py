"""Pruebas de los endpoints /api/ruteo/bodegas/ con adaptadores falsos."""
import pytest
from django.urls import resolve
from rest_framework.test import APIClient, APIRequestFactory

from cuentas.dominio.perfiles import Perfil
from pruebas.cuentas.apoyo import autenticar
from pruebas.ruteo.prueba_bodegas import IBARRA, OTAVALO, QUITO, RedFija, con_bodegas, gestor
from ruteo.dominio.bodegas import Bodega
from ruteo.presentacion.vistas_bodegas import VistaBodega, VistaBodegaPrincipal, VistaBodegas, VistaVerificacionBodega

SIN_ACCESO = {"detalle": "Tu perfil no tiene acceso a esta sección."}
FUERA = {"detalle": "La bodega debe estar dentro de Imbabura."}
LEJOS = {"detalle": "El punto está a más de 500 m de una vía. Acércalo a una calle."}
CUERPO = {"nombre": "Bodega Ibarra", "latitud": 0.3517, "longitud": -78.1222, "hora_salida": "06:30"}
RUTAS = ("/api/ruteo/bodegas/", "/api/ruteo/bodegas/1/", "/api/ruteo/bodegas/1/principal/", "/api/ruteo/bodegas/verificacion/")


def llamar(metodo: str, ruta: str, repositorio, cuerpo=None, red=None, perfil=Perfil.PROVEEDOR, usuario_id: int = 1):
    """Invoca la vista que resuelve la ruta con el caso de uso en memoria y el usuario dado."""
    coincidencia = resolve(ruta)
    caso = gestor(repositorio, red)
    vista = coincidencia.func.view_class.as_view(fabrica_caso_uso=lambda: caso)
    fabrica = getattr(APIRequestFactory(), metodo)
    peticion = fabrica(ruta, cuerpo) if metodo == "get" else fabrica(ruta, cuerpo, format="json")
    return vista(autenticar(peticion, perfil, usuario_id), **coincidencia.kwargs)


def json_bodega(identificador: int, principal: bool, **cambios) -> dict:
    """JSON de la bodega del cuerpo base con el id, la marca de principal y los cambios dados."""
    return {"id": identificador, **CUERPO, "principal": principal, **cambios}


def prueba_las_rutas_apuntan_a_sus_vistas() -> None:
    """Las URL públicas resuelven a sus vistas con el id entero."""
    vistas = [resolve(ruta).func.view_class for ruta in RUTAS]

    assert vistas == [VistaBodegas, VistaBodega, VistaBodegaPrincipal, VistaVerificacionBodega]
    assert resolve("/api/ruteo/bodegas/7/principal/").kwargs == {"bodega_id": 7}


@pytest.mark.parametrize("ruta", RUTAS)
def prueba_sin_sesion_responde_401(ruta: str) -> None:
    """Sin sesión cada endpoint de bodegas responde 401 con el detalle exacto."""
    respuesta = APIClient().get(ruta)

    assert (respuesta.status_code, respuesta.json()) == (401, {"detalle": "Inicia sesión para continuar."})


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [("get", RUTAS[0]), ("post", RUTAS[0]), ("put", RUTAS[1]), ("delete", RUTAS[1]), ("post", RUTAS[2]), ("get", RUTAS[3])],
)
def prueba_el_especialista_ti_recibe_403_sin_cambiar_nada(metodo: str, ruta: str) -> None:
    """Las bodegas son solo del proveedor: otro perfil recibe 403 y nada cambia."""
    repositorio = con_bodegas((1, "Bodega Ibarra", IBARRA, 6 * 3600 + 1800))
    antes = dict(repositorio.bodegas)

    respuesta = llamar(metodo, ruta, repositorio, CUERPO, perfil=Perfil.ESPECIALISTA_TI)

    assert (respuesta.status_code, respuesta.data) == (403, SIN_ACCESO)
    assert repositorio.bodegas == antes


def prueba_la_primera_bodega_es_la_principal_y_la_lista_es_del_proveedor() -> None:
    """POST responde 201 con la bodega; la primera es principal, la segunda no, y cada proveedor lista solo las suyas."""
    repositorio = con_bodegas((2, "Ajena", OTAVALO, 7 * 3600))

    primera = llamar("post", RUTAS[0], repositorio, CUERPO)
    segunda = llamar("post", RUTAS[0], repositorio, {**CUERPO, "nombre": "Bodega Otavalo"})
    lista = llamar("get", RUTAS[0], repositorio)

    assert (primera.status_code, primera.data) == (201, json_bodega(2, True))
    assert (segunda.status_code, segunda.data) == (201, json_bodega(3, False, nombre="Bodega Otavalo"))
    assert (lista.status_code, lista.data) == (200, [primera.data, segunda.data])


def prueba_nombre_repetido_del_mismo_proveedor_responde_400_y_otro_proveedor_puede_usarlo() -> None:
    """El nombre es único por proveedor: repetirlo responde 400 por campo sin guardar; otro proveedor sí puede."""
    repositorio = con_bodegas((1, "Bodega Ibarra", IBARRA, 7 * 3600))

    repetida = llamar("post", RUTAS[0], repositorio, CUERPO)
    otro = llamar("post", RUTAS[0], repositorio, CUERPO, usuario_id=2)

    assert (repetida.status_code, repetida.data) == (400, {"nombre": ["Ya tienes una bodega con ese nombre."]})
    assert otro.status_code == 201
    assert [u for u, _ in repositorio.bodegas.values()] == [1, 2]


@pytest.mark.parametrize(
    ("cambios", "campo"),
    [({"nombre": ""}, "nombre"), ({"nombre": "x" * 81}, "nombre"), ({"hora_salida": "7:00 am"}, "hora_salida"),
     ({"latitud": None}, "latitud"), ({"longitud": "oeste"}, "longitud")],
)
def prueba_datos_invalidos_responden_400_por_campo_sin_guardar(cambios: dict, campo: str) -> None:
    """Nombre vacío o de más de 80 caracteres, hora sin formato HH:MM o coordenadas inválidas responden 400 por campo."""
    repositorio = con_bodegas()

    respuesta = llamar("post", RUTAS[0], repositorio, {**CUERPO, **cambios})

    assert (respuesta.status_code, list(respuesta.data)) == (400, [campo])
    assert repositorio.bodegas == {}


@pytest.mark.parametrize("hora", ["6:0", "6:00", "06:0", "24:00", "06:00:00"])
def prueba_la_hora_de_salida_exige_dos_digitos_de_hora_y_de_minutos(hora: str) -> None:
    """Una hora que no es HH:MM estricta responde 400 en hora_salida sin guardar."""
    repositorio = con_bodegas()

    respuesta = llamar("post", RUTAS[0], repositorio, {**CUERPO, "hora_salida": hora})

    assert (respuesta.status_code, list(respuesta.data)) == (400, ["hora_salida"])
    assert repositorio.bodegas == {}


def prueba_la_hora_de_salida_06_00_se_acepta() -> None:
    """06:00 con dos dígitos se guarda tal cual."""
    repositorio = con_bodegas()

    respuesta = llamar("post", RUTAS[0], repositorio, {**CUERPO, "hora_salida": "06:00"})

    assert (respuesta.status_code, respuesta.data) == (201, json_bodega(1, True, hora_salida="06:00"))


def prueba_la_hora_de_salida_debe_ser_anterior_a_las_16() -> None:
    """16:00 responde 400 con el mensaje exacto; 15:59 y un nombre de 80 caracteres se aceptan."""
    repositorio = con_bodegas()

    tarde = llamar("post", RUTAS[0], repositorio, {**CUERPO, "hora_salida": "16:00"})
    limite = llamar("post", RUTAS[0], repositorio, {**CUERPO, "nombre": "x" * 80, "hora_salida": "15:59"})

    assert (tarde.status_code, tarde.data) == (400, {"hora_salida": ["La hora de salida debe ser anterior a las 16:00."]})
    assert (limite.status_code, limite.data["hora_salida"]) == (201, "15:59")
    assert len(repositorio.bodegas) == 1


def prueba_fuera_de_imbabura_o_lejos_de_una_via_responde_400_sin_guardar() -> None:
    """Fuera del rectángulo de Imbabura o a más de 500 m de la red responde 400 con el detalle exacto; a 500 m se acepta."""
    repositorio = con_bodegas()

    fuera = llamar("post", RUTAS[0], repositorio, {**CUERPO, "latitud": QUITO.latitud, "longitud": QUITO.longitud})
    lejos = llamar("post", RUTAS[0], repositorio, CUERPO, RedFija(500.1))

    assert (fuera.status_code, fuera.data) == (400, FUERA)
    assert (lejos.status_code, lejos.data) == (400, LEJOS)
    assert repositorio.bodegas == {}
    assert llamar("post", RUTAS[0], repositorio, CUERPO, RedFija(500.0)).status_code == 201


def prueba_si_osrm_falla_al_validar_responde_503_sin_guardar() -> None:
    """Sin respuesta de OSRM no se puede validar la ubicación: 503 con el detalle."""
    repositorio = con_bodegas()

    respuesta = llamar("post", RUTAS[0], repositorio, CUERPO, RedFija(error="OSRM no responde"))

    assert (respuesta.status_code, respuesta.data) == (503, {"detalle": "OSRM no responde"})
    assert repositorio.bodegas == {}


def prueba_put_actualiza_y_solo_revalida_la_ubicacion_si_se_mueve() -> None:
    """PUT responde 200 con la bodega; sin mover el punto no consulta OSRM y conserva la marca de principal."""
    repositorio, red = con_bodegas((1, "Bodega Ibarra", IBARRA, 7 * 3600)), RedFija(9999)

    respuesta = llamar("put", RUTAS[1], repositorio, {**CUERPO, "nombre": "Matriz", "hora_salida": "05:45"}, red)

    assert (respuesta.status_code, respuesta.data) == (200, json_bodega(1, True, nombre="Matriz", hora_salida="05:45"))
    assert red.consultas == []
    assert repositorio.bodegas[1] == (1, Bodega(1, "Matriz", IBARRA, 5 * 3600 + 45 * 60, True))


def prueba_put_que_mueve_el_punto_lo_revalida_y_no_cambia_nada_si_falla() -> None:
    """Mover la bodega fuera de Imbabura o lejos de una vía responde 400 y la deja como estaba."""
    repositorio = con_bodegas((1, "Bodega Ibarra", IBARRA, 7 * 3600))
    antes = dict(repositorio.bodegas)
    movida = {**CUERPO, "latitud": OTAVALO.latitud, "longitud": OTAVALO.longitud}

    fuera = llamar("put", RUTAS[1], repositorio, {**CUERPO, "latitud": QUITO.latitud, "longitud": QUITO.longitud})
    lejos = llamar("put", RUTAS[1], repositorio, movida, RedFija(800))

    assert [(fuera.status_code, fuera.data), (lejos.status_code, lejos.data)] == [(400, FUERA), (400, LEJOS)]
    assert repositorio.bodegas == antes
    cerca = llamar("put", RUTAS[1], repositorio, movida, RedFija(30))
    assert (cerca.status_code, cerca.data["latitud"]) == (200, OTAVALO.latitud)


def prueba_put_con_el_nombre_de_otra_bodega_propia_responde_400() -> None:
    """Renombrar a una bodega propia existente responde 400 por campo; conservar el propio nombre se acepta."""
    repositorio = con_bodegas((1, "Norte", IBARRA, 7 * 3600), (1, "Sur", OTAVALO, 7 * 3600))

    repetido = llamar("put", "/api/ruteo/bodegas/2/", repositorio, {**CUERPO, "nombre": "Norte"})
    propio = llamar("put", "/api/ruteo/bodegas/2/", repositorio, {**CUERPO, "nombre": "Sur"})

    assert (repetido.status_code, repetido.data) == (400, {"nombre": ["Ya tienes una bodega con ese nombre."]})
    assert propio.status_code == 200


@pytest.mark.parametrize(("metodo", "ruta"), [("put", RUTAS[1]), ("delete", RUTAS[1]), ("post", RUTAS[2])])
@pytest.mark.parametrize("identificador", [1, 9])
def prueba_bodega_ajena_o_inexistente_responde_404_sin_cambiar_nada(metodo: str, ruta: str, identificador: int) -> None:
    """La bodega 1 es de otro proveedor y la 9 no existe: 404 con el detalle exacto y nada cambia."""
    repositorio = con_bodegas((2, "Ajena", IBARRA, 7 * 3600))
    antes = dict(repositorio.bodegas)

    respuesta = llamar(metodo, ruta.replace("/1/", f"/{identificador}/"), repositorio, CUERPO)

    assert (respuesta.status_code, respuesta.data) == (404, {"detalle": f"No existe la bodega {identificador}."})
    assert repositorio.bodegas == antes


def prueba_delete_de_la_principal_promueve_la_mas_antigua_que_queda() -> None:
    """DELETE responde 204; si era la principal, pasa a serlo la más antigua; si no, la principal sigue."""
    repositorio = con_bodegas(*((1, n, IBARRA, 7 * 3600) for n in ("A", "B", "C", "D")))
    llamar("post", "/api/ruteo/bodegas/3/principal/", repositorio)

    respuesta = llamar("delete", "/api/ruteo/bodegas/3/", repositorio)
    no_principal = llamar("delete", "/api/ruteo/bodegas/2/", repositorio)

    assert (respuesta.status_code, respuesta.data) == (204, None)
    assert no_principal.status_code == 204
    assert [(b.id, b.principal) for b in repositorio.listar(1)] == [(1, True), (4, False)]
    assert llamar("delete", "/api/ruteo/bodegas/1/", repositorio).status_code == 204
    assert [(b.id, b.principal) for b in repositorio.listar(1)] == [(4, True)]


def prueba_marcar_principal_responde_200_con_la_bodega_y_desmarca_la_anterior() -> None:
    """POST .../principal/ deja una sola principal por proveedor y no toca las de otros."""
    repositorio = con_bodegas((1, "A", IBARRA, 7 * 3600), (1, "B", IBARRA, 6 * 3600), (2, "C", IBARRA, 7 * 3600))

    respuesta = llamar("post", "/api/ruteo/bodegas/2/principal/", repositorio)

    assert (respuesta.status_code, respuesta.data) == (
        200, {"id": 2, "nombre": "B", "latitud": IBARRA.latitud, "longitud": IBARRA.longitud, "hora_salida": "06:00", "principal": True},
    )
    assert [(b.id, b.principal) for b in (*repositorio.listar(1), *repositorio.listar(2))] == [(1, False), (2, True), (3, True)]


def prueba_verificacion_informa_imbabura_distancia_y_conexion() -> None:
    """GET verificacion responde 200 con el rectángulo de Imbabura, la distancia de OSRM y si está a 500 m o menos."""
    ruta = RUTAS[3]

    conectada = llamar("get", ruta, None, {"latitud": "0.3517", "longitud": "-78.1222"}, RedFija(12.34))
    fuera = llamar("get", ruta, None, {"latitud": "-0.18", "longitud": "-78.47"}, RedFija(800))

    assert (conectada.status_code, conectada.data) == (200, {"dentro_imbabura": True, "distancia_red_m": 12.3, "conectada": True})
    assert (fuera.status_code, fuera.data) == (200, {"dentro_imbabura": False, "distancia_red_m": 800.0, "conectada": False})


def prueba_verificacion_sin_coordenadas_responde_400_y_sin_osrm_503() -> None:
    """Coordenadas ausentes o inválidas responden 400 por campo; un fallo de OSRM, 503."""
    invalida = llamar("get", RUTAS[3], None, {"latitud": "norte"})
    caida = llamar("get", RUTAS[3], None, {"latitud": "0.35", "longitud": "-78.12"}, RedFija(error="OSRM no responde"))

    assert (invalida.status_code, sorted(invalida.data)) == (400, ["latitud", "longitud"])
    assert (caida.status_code, caida.data) == (503, {"detalle": "OSRM no responde"})
