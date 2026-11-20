"""Pruebas del endpoint /api/ruteo/configuracion/ con el repositorio de configuración en memoria."""
import pytest
from django.urls import resolve
from rest_framework.test import APIClient, APIRequestFactory

from cuentas.dominio.perfiles import Perfil
from pruebas.cuentas.apoyo import autenticar
from pruebas.ruteo.prueba_configuracion import RepositorioConfiguracionMemoria
from ruteo.aplicacion.configuracion import GestionarConfiguracion
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import Configuracion
from ruteo.presentacion.vistas_configuracion import VistaConfiguracion

RUTA = "/api/ruteo/configuracion/"
SIN_ACCESO = {"detalle": "Tu perfil no tiene acceso a esta sección."}
FUERA_DE_RANGO = {"dias_habiles": ["Los días hábiles deben estar entre 1 y 60."]}
ACO_POR_DEFECTO = {"hormigas": 20, "iteraciones": 150, "alfa": 1.0, "beta": 4.0, "rho": 0.05, "p_mejor": 0.05, "semilla": 0}
POR_DEFECTO = {
    "dias_habiles": 15, "aco": ACO_POR_DEFECTO, "comparacion": None, "hora_inicio_visita": "07:30", "hora_fin_visita": "16:00",
    "velocidad_segura_kmh": 60, "margen_contratiempos_pct": 15,
}
VELOCIDAD_INVALIDA = {"velocidad_segura_kmh": ["La velocidad segura debe ser un entero entre 10 y 120 km/h."]}
MARGEN_INVALIDO = {"margen_contratiempos_pct": ["El margen de contratiempos debe ser un entero entre 0 y 100 %."]}
FORMATO = ["Usa el formato HH:MM."]
HORARIO_INVERTIDO = {"hora_fin_visita": ["El fin del horario debe ser posterior al inicio."]}


def llamar(metodo: str, repositorio, cuerpo=None, perfil=Perfil.ESPECIALISTA_TI):
    """Invoca la vista con el caso de uso en memoria y el perfil dado."""
    vista = VistaConfiguracion.as_view(fabrica_caso_uso=lambda: GestionarConfiguracion(repositorio))
    peticion = getattr(APIRequestFactory(), metodo)(RUTA, cuerpo, format="json")
    return vista(autenticar(peticion, perfil))


def prueba_la_ruta_apunta_a_la_vista() -> None:
    """La URL pública resuelve a VistaConfiguracion."""
    assert resolve(RUTA).func.view_class is VistaConfiguracion


@pytest.mark.parametrize("metodo", ["get", "put"])
def prueba_sin_sesion_responde_401(metodo: str) -> None:
    """Sin sesión GET y PUT responden 401 con el detalle exacto."""
    respuesta = getattr(APIClient(), metodo)(RUTA, {"dias_habiles": 20}, format="json")

    assert (respuesta.status_code, respuesta.json()) == (401, {"detalle": "Inicia sesión para continuar."})


@pytest.mark.parametrize("perfil", [Perfil.PROVEEDOR, Perfil.ESPECIALISTA_TI])
def prueba_ambos_perfiles_consultan_la_vigente_por_defecto(perfil: Perfil) -> None:
    """Sin configuración guardada, GET responde 200 con 15 días, los ParametrosAco con semilla 0, comparación null, el horario 07:30–16:00, 60 km/h y 15 %."""
    respuesta = llamar("get", RepositorioConfiguracionMemoria(), perfil=perfil)

    assert (respuesta.status_code, respuesta.data) == (200, POR_DEFECTO)


def prueba_get_responde_la_configuracion_publicada() -> None:
    """GET informa los días, los seis parámetros de ACO con la semilla y la comparación de origen guardados."""
    aco = ParametrosAco(hormigas=30, iteraciones=250, alfa=1.5, beta=3.0, rho=0.1, p_mejor=0.2)
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20, aco, 7, 8 * 3600 + 5 * 60, 15 * 3600, 50, 25))

    respuesta = llamar("get", repositorio, perfil=Perfil.PROVEEDOR)

    assert (respuesta.status_code, respuesta.data) == (200, {
        "dias_habiles": 20,
        "aco": {"hormigas": 30, "iteraciones": 250, "alfa": 1.5, "beta": 3.0, "rho": 0.1, "p_mejor": 0.2, "semilla": 0},
        "comparacion": 7,
        "hora_inicio_visita": "08:05",
        "hora_fin_visita": "15:00",
        "velocidad_segura_kmh": 50,
        "margen_contratiempos_pct": 25,
    })


@pytest.mark.parametrize("dias", [1, 20, 60])
def prueba_el_especialista_fija_los_dias_habiles(dias: int) -> None:
    """PUT del especialista con días entre 1 y 60 responde 200 con la configuración y GET la devuelve igual."""
    repositorio = RepositorioConfiguracionMemoria()

    respuesta = llamar("put", repositorio, {"dias_habiles": dias})

    assert (respuesta.status_code, respuesta.data) == (200, {**POR_DEFECTO, "dias_habiles": dias})
    assert llamar("get", repositorio, perfil=Perfil.PROVEEDOR).data == respuesta.data


def prueba_put_ignora_aco_y_comparacion_del_cuerpo() -> None:
    """PUT solo cambia los días: los parámetros de ACO y la comparación del cuerpo no se usan."""
    repositorio = RepositorioConfiguracionMemoria()

    respuesta = llamar("put", repositorio, {"dias_habiles": 20, "aco": {"hormigas": 1}, "comparacion": 3})

    assert (respuesta.status_code, respuesta.data) == (200, {**POR_DEFECTO, "dias_habiles": 20})


def prueba_el_proveedor_recibe_403_al_cambiar_sin_cambiar_nada() -> None:
    """Solo el especialista TI fija los días: el proveedor recibe 403 y la vigente no cambia."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20))

    respuesta = llamar("put", repositorio, {"dias_habiles": 30}, perfil=Perfil.PROVEEDOR)

    assert (respuesta.status_code, respuesta.data) == (403, SIN_ACCESO)
    assert repositorio.configuracion == Configuracion(20)


@pytest.mark.parametrize("dias", [0, 61, -5, 100000])
def prueba_dias_fuera_de_rango_responden_400_sin_cambiar_nada(dias: int) -> None:
    """Fuera de 1–60 responde 400 con el mensaje exacto en dias_habiles y la vigente no cambia."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20))

    respuesta = llamar("put", repositorio, {"dias_habiles": dias})

    assert (respuesta.status_code, respuesta.data) == (400, FUERA_DE_RANGO)
    assert repositorio.configuracion == Configuracion(20)


@pytest.mark.parametrize("cuerpo", [
    {}, {"dias_habiles": "quince"}, {"dias_habiles": 15.5}, {"dias_habiles": None}, {"aco": {"hormigas": 1}},
    {"dias_habiles": "quince", "hora_inicio_visita": "08:00"},
])
def prueba_dias_faltantes_o_no_enteros_responden_400_en_el_campo(cuerpo: dict) -> None:
    """Sin días ni horario, o con días que no son enteros, responde 400 en dias_habiles y nada se guarda."""
    repositorio = RepositorioConfiguracionMemoria()

    respuesta = llamar("put", repositorio, cuerpo)

    assert (respuesta.status_code, list(respuesta.data)) == (400, ["dias_habiles"])
    assert repositorio.configuracion is None


def prueba_sin_ningun_campo_responde_el_400_de_campo_requerido_en_dias_habiles() -> None:
    """Un cuerpo sin ninguno de los campos editables responde como antes: campo requerido en dias_habiles."""
    respuesta = llamar("put", RepositorioConfiguracionMemoria(), {})

    assert (respuesta.status_code, respuesta.data) == (400, {"dias_habiles": ["Este campo es requerido."]})


@pytest.mark.parametrize(("cuerpo", "cambios"), [
    ({"hora_inicio_visita": "08:00"}, {"hora_inicio_visita": "08:00"}),
    ({"hora_fin_visita": "15:30"}, {"hora_fin_visita": "15:30"}),
    ({"hora_inicio_visita": "00:00", "hora_fin_visita": "23:59"}, {"hora_inicio_visita": "00:00", "hora_fin_visita": "23:59"}),
    (
        {"dias_habiles": 20, "hora_inicio_visita": "06:45", "hora_fin_visita": "17:00"},
        {"dias_habiles": 20, "hora_inicio_visita": "06:45", "hora_fin_visita": "17:00"},
    ),
])
def prueba_el_especialista_cambia_cualquier_combinacion_de_dias_y_horario(cuerpo: dict, cambios: dict) -> None:
    """PUT con cualquier combinación de días, inicio y fin responde 200 con la vigente combinada; lo que falta se conserva y GET la devuelve igual."""
    repositorio = RepositorioConfiguracionMemoria()

    respuesta = llamar("put", repositorio, cuerpo)

    assert (respuesta.status_code, respuesta.data) == (200, POR_DEFECTO | cambios)
    assert llamar("get", repositorio, perfil=Perfil.PROVEEDOR).data == respuesta.data


@pytest.mark.parametrize("campo", ["hora_inicio_visita", "hora_fin_visita"])
@pytest.mark.parametrize("valor", ["7:30", "07:3", "24:00", "07:60", "0730", "16h00", "07:30:00", "", 730, None])
def prueba_una_hora_con_formato_invalido_responde_400_en_su_campo_sin_cambiar_nada(campo: str, valor) -> None:
    """Una hora que no es HH:MM válida responde 400 con el mensaje exacto en su campo y la vigente no cambia."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20))

    respuesta = llamar("put", repositorio, {"dias_habiles": 30, campo: valor})

    assert (respuesta.status_code, respuesta.data) == (400, {campo: FORMATO})
    assert repositorio.configuracion == Configuracion(20)


def prueba_ambas_horas_invalidas_responden_400_en_los_dos_campos() -> None:
    """Con inicio y fin mal escritos responde 400 con el mensaje de formato en cada uno."""
    respuesta = llamar("put", RepositorioConfiguracionMemoria(), {"hora_inicio_visita": "7", "hora_fin_visita": "x"})

    assert (respuesta.status_code, respuesta.data) == (400, {"hora_inicio_visita": FORMATO, "hora_fin_visita": FORMATO})


@pytest.mark.parametrize("cuerpo", [
    {"hora_inicio_visita": "16:00"},
    {"hora_fin_visita": "07:30"},
    {"hora_fin_visita": "07:00"},
    {"hora_inicio_visita": "10:00", "hora_fin_visita": "09:59"},
    {"dias_habiles": 30, "hora_inicio_visita": "09:00", "hora_fin_visita": "09:00"},
])
def prueba_un_inicio_igual_o_posterior_al_fin_responde_400_en_hora_fin_visita_sin_cambiar_nada(cuerpo: dict) -> None:
    """Combinado con la vigente (07:30–16:00), un inicio que no es anterior al fin responde 400 con el mensaje exacto y nada cambia."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20))

    respuesta = llamar("put", repositorio, cuerpo)

    assert (respuesta.status_code, respuesta.data) == (400, HORARIO_INVERTIDO)
    assert repositorio.configuracion == Configuracion(20)


@pytest.mark.parametrize("cuerpo", [
    {"velocidad_segura_kmh": 10},
    {"velocidad_segura_kmh": 120},
    {"margen_contratiempos_pct": 0},
    {"margen_contratiempos_pct": 100},
    {"velocidad_segura_kmh": 45, "margen_contratiempos_pct": 20},
    {"dias_habiles": 20, "hora_inicio_visita": "06:45", "hora_fin_visita": "17:00", "velocidad_segura_kmh": 50, "margen_contratiempos_pct": 5},
])
def prueba_el_especialista_cambia_la_velocidad_segura_y_el_margen_con_cualquier_combinacion(cuerpo: dict) -> None:
    """PUT con la velocidad, el margen o ambos, solos o junto a los días y el horario, responde 200 con la vigente combinada y GET la devuelve igual."""
    repositorio = RepositorioConfiguracionMemoria()

    respuesta = llamar("put", repositorio, cuerpo)

    assert (respuesta.status_code, respuesta.data) == (200, POR_DEFECTO | cuerpo)
    assert llamar("get", repositorio, perfil=Perfil.PROVEEDOR).data == respuesta.data


@pytest.mark.parametrize(("cuerpo", "esperado"), [
    ({"velocidad_segura_kmh": 9}, VELOCIDAD_INVALIDA),
    ({"velocidad_segura_kmh": 121}, VELOCIDAD_INVALIDA),
    ({"velocidad_segura_kmh": "rápido"}, VELOCIDAD_INVALIDA),
    ({"velocidad_segura_kmh": 60.5}, VELOCIDAD_INVALIDA),
    ({"velocidad_segura_kmh": None}, VELOCIDAD_INVALIDA),
    ({"margen_contratiempos_pct": -1}, MARGEN_INVALIDO),
    ({"margen_contratiempos_pct": 101}, MARGEN_INVALIDO),
    ({"margen_contratiempos_pct": "mucho"}, MARGEN_INVALIDO),
    ({"margen_contratiempos_pct": 15.5}, MARGEN_INVALIDO),
    ({"margen_contratiempos_pct": None}, MARGEN_INVALIDO),
    ({"dias_habiles": 30, "velocidad_segura_kmh": 200}, VELOCIDAD_INVALIDA),
    ({"velocidad_segura_kmh": "x", "margen_contratiempos_pct": "y"}, VELOCIDAD_INVALIDA | MARGEN_INVALIDO),
])
def prueba_velocidad_o_margen_invalidos_responden_400_en_su_campo_sin_cambiar_nada(cuerpo: dict, esperado: dict) -> None:
    """Una velocidad que no es un entero de 10 a 120 o un margen que no es un entero de 0 a 100 responden 400 con el mensaje exacto en su campo y la vigente no cambia."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20))

    respuesta = llamar("put", repositorio, cuerpo)

    assert (respuesta.status_code, respuesta.data) == (400, esperado)
    assert repositorio.configuracion == Configuracion(20)


def prueba_el_proveedor_recibe_403_al_cambiar_la_velocidad_segura() -> None:
    """Solo el especialista TI cambia la velocidad y el margen: el proveedor recibe 403 y la vigente no cambia."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20))

    respuesta = llamar("put", repositorio, {"velocidad_segura_kmh": 50, "margen_contratiempos_pct": 5}, perfil=Perfil.PROVEEDOR)

    assert (respuesta.status_code, respuesta.data) == (403, SIN_ACCESO)
    assert repositorio.configuracion == Configuracion(20)


def prueba_el_proveedor_recibe_403_al_cambiar_el_horario() -> None:
    """Solo el especialista TI cambia el horario: el proveedor recibe 403 y la vigente no cambia."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20))

    respuesta = llamar("put", repositorio, {"hora_inicio_visita": "08:00"}, perfil=Perfil.PROVEEDOR)

    assert (respuesta.status_code, respuesta.data) == (403, SIN_ACCESO)
    assert repositorio.configuracion == Configuracion(20)
