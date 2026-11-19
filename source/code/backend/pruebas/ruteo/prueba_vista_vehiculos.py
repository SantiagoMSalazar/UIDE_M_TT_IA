"""Pruebas de los endpoints /api/ruteo/vehiculos/ con el repositorio de vehículos en memoria."""
import pytest
from django.urls import resolve
from rest_framework.test import APIClient, APIRequestFactory

from cuentas.dominio.perfiles import Perfil
from pruebas.cuentas.apoyo import autenticar
from pruebas.ruteo.prueba_vehiculos import con_vehiculos
from ruteo.aplicacion.vehiculos import GestionarVehiculos
from ruteo.presentacion.vistas_vehiculos import VistaVehiculo, VistaVehiculos

SIN_ACCESO = {"detalle": "Tu perfil no tiene acceso a esta sección."}
CUERPO = {"nombre": "Camión 1", "tipo": "Camión", "placa": "IBA-1234", "conductor": "Juan Pérez", "capacidad_kits": 15000}
RUTAS = ("/api/ruteo/vehiculos/", "/api/ruteo/vehiculos/1/")
NOMBRE = {"nombre": ["El nombre debe tener entre 1 y 40 caracteres."]}
TIPO = {"tipo": ["El tipo debe ser Camión, Furgón o Camioneta."]}
PLACA = {"placa": ["La placa debe tener el formato ABC-1234 o ABC-123."]}
CONDUCTOR = {"conductor": ["El conductor debe tener entre 1 y 80 caracteres."]}
CAPACIDAD = {"capacidad_kits": ["La capacidad debe estar entre 500 y 50000 kits."]}
PLACA_REPETIDA = {"placa": ["Ya tienes un vehículo con esa placa."]}
NOMBRE_REPETIDO = {"nombre": ["Ya tienes un vehículo con ese nombre."]}


def llamar(metodo: str, ruta: str, repositorio, cuerpo=None, perfil=Perfil.PROVEEDOR, usuario_id: int = 1):
    """Invoca la vista que resuelve la ruta con el caso de uso en memoria y el usuario dado."""
    coincidencia = resolve(ruta)
    caso = GestionarVehiculos(repositorio)
    vista = coincidencia.func.view_class.as_view(fabrica_caso_uso=lambda: caso)
    peticion = getattr(APIRequestFactory(), metodo)(ruta, cuerpo, format="json")
    return vista(autenticar(peticion, perfil, usuario_id), **coincidencia.kwargs)


def json_vehiculo(identificador: int, **cambios) -> dict:
    """JSON del vehículo del cuerpo base, disponible, con el id y los cambios dados."""
    return {"id": identificador, **CUERPO, "disponible": True, **cambios}


def crear(cambios: dict, repositorio=None):
    """Hace POST del cuerpo base con los cambios y devuelve la respuesta y el repositorio."""
    repositorio = repositorio if repositorio is not None else con_vehiculos()
    return llamar("post", RUTAS[0], repositorio, {**CUERPO, **cambios}), repositorio


def prueba_las_rutas_apuntan_a_sus_vistas() -> None:
    """Las URL públicas resuelven a sus vistas con el id entero."""
    assert [resolve(ruta).func.view_class for ruta in RUTAS] == [VistaVehiculos, VistaVehiculo]
    assert resolve("/api/ruteo/vehiculos/7/").kwargs == {"vehiculo_id": 7}


@pytest.mark.parametrize(("metodo", "ruta"), [("get", RUTAS[0]), ("post", RUTAS[0]), ("put", RUTAS[1]), ("delete", RUTAS[1])])
def prueba_sin_sesion_responde_401(metodo: str, ruta: str) -> None:
    """Sin sesión cada endpoint de vehículos responde 401 con el detalle exacto."""
    respuesta = getattr(APIClient(), metodo)(ruta, CUERPO, format="json")

    assert (respuesta.status_code, respuesta.json()) == (401, {"detalle": "Inicia sesión para continuar."})


@pytest.mark.parametrize(("metodo", "ruta"), [("get", RUTAS[0]), ("post", RUTAS[0]), ("put", RUTAS[1]), ("delete", RUTAS[1])])
def prueba_el_especialista_ti_recibe_403_sin_cambiar_nada(metodo: str, ruta: str) -> None:
    """La flota es solo del proveedor: otro perfil recibe 403 y nada cambia."""
    repositorio = con_vehiculos((1, "Camión 1", "IBA-1234"))
    antes = dict(repositorio.vehiculos)

    respuesta = llamar(metodo, ruta, repositorio, CUERPO, perfil=Perfil.ESPECIALISTA_TI)

    assert (respuesta.status_code, respuesta.data) == (403, SIN_ACCESO)
    assert repositorio.vehiculos == antes


def prueba_crud_completo_del_proveedor() -> None:
    """POST 201 disponible por defecto, GET 200 por id solo con los propios, PUT 200 y DELETE 204 que lo quita de la lista."""
    repositorio = con_vehiculos((2, "Ajeno", "AJE-123"))

    primero = llamar("post", RUTAS[0], repositorio, CUERPO)
    segundo = llamar("post", RUTAS[0], repositorio, {**CUERPO, "nombre": "Furgón", "placa": "IBA-567", "disponible": False})
    lista = llamar("get", RUTAS[0], repositorio)
    editado = llamar("put", "/api/ruteo/vehiculos/2/", repositorio, {**CUERPO, "conductor": "Ana", "capacidad_kits": 9000})
    borrado = llamar("delete", "/api/ruteo/vehiculos/3/", repositorio)
    final = llamar("get", RUTAS[0], repositorio)

    assert (primero.status_code, primero.data) == (201, json_vehiculo(2))
    assert (segundo.status_code, segundo.data) == (201, json_vehiculo(3, nombre="Furgón", placa="IBA-567", disponible=False))
    assert (lista.status_code, lista.data) == (200, [primero.data, segundo.data])
    assert (editado.status_code, editado.data) == (200, json_vehiculo(2, conductor="Ana", capacidad_kits=9000))
    assert (borrado.status_code, borrado.data) == (204, None)
    assert (final.status_code, final.data) == (200, [editado.data])


@pytest.mark.parametrize(("capacidad", "valida"), [(499, False), (500, True), (50000, True), (50001, False), (0, False)])
def prueba_la_capacidad_va_de_500_a_50000_kits(capacidad: int, valida: bool) -> None:
    """La capacidad acepta 500 y 50000 y rechaza 499 y 50001 con el mensaje exacto, sin guardar."""
    respuesta, repositorio = crear({"capacidad_kits": capacidad})

    if valida:
        assert (respuesta.status_code, respuesta.data) == (201, json_vehiculo(1, capacidad_kits=capacidad))
    else:
        assert (respuesta.status_code, respuesta.data) == (400, CAPACIDAD)
        assert repositorio.vehiculos == {}


@pytest.mark.parametrize("capacidad", ["mucho", 1500.5, None, True])
def prueba_la_capacidad_debe_ser_un_entero(capacidad) -> None:
    """Una capacidad que no es entera responde 400 en capacidad_kits sin guardar."""
    respuesta, repositorio = crear({"capacidad_kits": capacidad})

    assert (respuesta.status_code, list(respuesta.data)) == (400, ["capacidad_kits"])
    assert repositorio.vehiculos == {}


@pytest.mark.parametrize(("placa", "guardada"), [("ABC-1234", "ABC-1234"), ("ABC-123", "ABC-123"), ("abc-123", "ABC-123"), ("iBa-9876", "IBA-9876")])
def prueba_la_placa_valida_se_guarda_en_mayusculas(placa: str, guardada: str) -> None:
    """Los formatos ABC-1234 y ABC-123 se aceptan y se guardan en mayúsculas."""
    respuesta, _ = crear({"placa": placa})

    assert (respuesta.status_code, respuesta.data) == (201, json_vehiculo(1, placa=guardada))


@pytest.mark.parametrize("placa", ["", "AB-1234", "ABCD-123", "ABC-12", "ABC-12345", "ABC1234", "123-ABC", "ABC 123", "ÑBC-123"])
def prueba_la_placa_con_otro_formato_responde_400(placa: str) -> None:
    """Una placa fuera de ABC-1234 o ABC-123 responde 400 con el mensaje exacto sin guardar."""
    respuesta, repositorio = crear({"placa": placa})

    assert (respuesta.status_code, respuesta.data) == (400, PLACA)
    assert repositorio.vehiculos == {}


@pytest.mark.parametrize(
    ("cambios", "error"),
    [({"nombre": ""}, NOMBRE), ({"nombre": "x" * 41}, NOMBRE), ({"conductor": ""}, CONDUCTOR), ({"conductor": "x" * 81}, CONDUCTOR),
     ({"tipo": "Bus"}, TIPO), ({"tipo": "camión"}, TIPO), ({"tipo": ""}, TIPO)],
)
def prueba_nombre_conductor_y_tipo_invalidos_responden_400(cambios: dict, error: dict) -> None:
    """Nombre fuera de 1–40, conductor fuera de 1–80 o un tipo distinto de los tres responden 400 con el mensaje exacto."""
    respuesta, repositorio = crear(cambios)

    assert (respuesta.status_code, respuesta.data) == (400, error)
    assert repositorio.vehiculos == {}


@pytest.mark.parametrize(
    "cambios", [{"nombre": "x" * 40}, {"conductor": "x" * 80}, {"tipo": "Camión"}, {"tipo": "Furgón"}, {"tipo": "Camioneta"}],
)
def prueba_los_limites_validos_de_nombre_conductor_y_tipo_se_aceptan(cambios: dict) -> None:
    """Nombre de 40, conductor de 80 y cada uno de los tres tipos se guardan."""
    respuesta, _ = crear(cambios)

    assert (respuesta.status_code, respuesta.data) == (201, json_vehiculo(1, **cambios))


def prueba_varios_campos_invalidos_responden_cada_uno_y_faltantes_son_obligatorios() -> None:
    """Los errores salen por campo, todos a la vez; sin cuerpo se piden los cinco datos y disponible no es obligatorio."""
    varios, repositorio = crear({"nombre": "", "tipo": "Bus", "placa": "X", "conductor": "", "capacidad_kits": 1})
    vacio = llamar("post", RUTAS[0], repositorio, {})
    disponible = llamar("post", RUTAS[0], repositorio, {**CUERPO, "disponible": "quizá"})

    assert (varios.status_code, varios.data) == (400, NOMBRE | TIPO | PLACA | CONDUCTOR | CAPACIDAD)
    assert (vacio.status_code, sorted(vacio.data)) == (400, ["capacidad_kits", "conductor", "nombre", "placa", "tipo"])
    assert (disponible.status_code, list(disponible.data)) == (400, ["disponible"])
    assert repositorio.vehiculos == {}


def prueba_placa_o_nombre_repetidos_del_mismo_proveedor_responden_400_y_otro_proveedor_puede_usarlos() -> None:
    """La placa (sin importar mayúsculas) y el nombre son únicos por proveedor, con los mensajes exactos; otro proveedor sí puede repetirlos."""
    repositorio = con_vehiculos((1, "Camión 1", "IBA-1234"))

    placa, _ = crear({"nombre": "Otro", "placa": "iba-1234"}, repositorio)
    nombre, _ = crear({"placa": "IBA-999"}, repositorio)
    ambos, _ = crear({}, repositorio)
    otro = llamar("post", RUTAS[0], repositorio, CUERPO, usuario_id=2)

    assert (placa.status_code, placa.data) == (400, PLACA_REPETIDA)
    assert (nombre.status_code, nombre.data) == (400, NOMBRE_REPETIDO)
    assert (ambos.status_code, ambos.data) == (400, NOMBRE_REPETIDO | PLACA_REPETIDA)
    assert (otro.status_code, otro.data) == (201, json_vehiculo(2))
    assert [u for u, _ in repositorio.vehiculos.values()] == [1, 2]


def prueba_put_valida_igual_que_post_y_no_cambia_nada_si_falla() -> None:
    """PUT con la placa de otro vehículo propio o con capacidad fuera de rango responde 400 y deja el vehículo como estaba."""
    repositorio = con_vehiculos((1, "A", "AAA-111"), (1, "B", "BBB-222"))
    antes = dict(repositorio.vehiculos)

    repetida = llamar("put", "/api/ruteo/vehiculos/2/", repositorio, {**CUERPO, "nombre": "B", "placa": "aaa-111"})
    capacidad = llamar("put", "/api/ruteo/vehiculos/2/", repositorio, {**CUERPO, "nombre": "B", "capacidad_kits": 50001})
    propio = llamar("put", "/api/ruteo/vehiculos/2/", repositorio, {**CUERPO, "nombre": "B", "placa": "bbb-222"})

    assert [(repetida.status_code, repetida.data), (capacidad.status_code, capacidad.data)] == [(400, PLACA_REPETIDA), (400, CAPACIDAD)]
    assert (propio.status_code, propio.data) == (200, json_vehiculo(2, nombre="B", placa="BBB-222"))
    assert repositorio.vehiculos[1] == antes[1]


@pytest.mark.parametrize("metodo", ["put", "delete"])
@pytest.mark.parametrize("identificador", [1, 9])
def prueba_vehiculo_ajeno_o_inexistente_responde_404_sin_cambiar_nada(metodo: str, identificador: int) -> None:
    """El vehículo 1 es de otro proveedor y el 9 no existe: 404 con el detalle exacto y nada cambia."""
    repositorio = con_vehiculos((2, "Ajeno", "AJE-123"))
    antes = dict(repositorio.vehiculos)

    respuesta = llamar(metodo, f"/api/ruteo/vehiculos/{identificador}/", repositorio, CUERPO)

    assert (respuesta.status_code, respuesta.data) == (404, {"detalle": f"No existe el vehículo {identificador}."})
    assert repositorio.vehiculos == antes
