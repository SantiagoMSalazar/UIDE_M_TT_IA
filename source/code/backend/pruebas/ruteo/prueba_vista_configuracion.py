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
POR_DEFECTO = {"dias_habiles": 15, "aco": ACO_POR_DEFECTO, "comparacion": None}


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
    """Sin configuración guardada, GET responde 200 con 15 días, los ParametrosAco con semilla 0 y comparación null."""
    respuesta = llamar("get", RepositorioConfiguracionMemoria(), perfil=perfil)

    assert (respuesta.status_code, respuesta.data) == (200, POR_DEFECTO)


def prueba_get_responde_la_configuracion_publicada() -> None:
    """GET informa los días, los seis parámetros de ACO con la semilla y la comparación de origen guardados."""
    aco = ParametrosAco(hormigas=30, iteraciones=250, alfa=1.5, beta=3.0, rho=0.1, p_mejor=0.2)
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20, aco, 7))

    respuesta = llamar("get", repositorio, perfil=Perfil.PROVEEDOR)

    assert (respuesta.status_code, respuesta.data) == (200, {
        "dias_habiles": 20,
        "aco": {"hormigas": 30, "iteraciones": 250, "alfa": 1.5, "beta": 3.0, "rho": 0.1, "p_mejor": 0.2, "semilla": 0},
        "comparacion": 7,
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


@pytest.mark.parametrize("cuerpo", [{}, {"dias_habiles": "quince"}, {"dias_habiles": 15.5}, {"dias_habiles": None}])
def prueba_dias_faltantes_o_no_enteros_responden_400_en_el_campo(cuerpo: dict) -> None:
    """Sin días o con un valor que no es entero responde 400 en dias_habiles y nada se guarda."""
    repositorio = RepositorioConfiguracionMemoria()

    respuesta = llamar("put", repositorio, cuerpo)

    assert (respuesta.status_code, list(respuesta.data)) == (400, ["dias_habiles"])
    assert repositorio.configuracion is None
