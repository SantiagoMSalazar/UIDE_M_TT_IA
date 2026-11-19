"""Pruebas de la demanda del ciclo y de GET /api/ruteo/demanda/."""
from dataclasses import replace

import pytest
from django.urls import resolve
from rest_framework.test import APIClient, APIRequestFactory

from cuentas.dominio.perfiles import Perfil
from pruebas.cuentas.apoyo import autenticar
from pruebas.ruteo.prueba_ejecutar_ruteo import ESCUELAS, RepositorioFijo
from ruteo.aplicacion.demanda import ConsultarDemanda, Demanda
from ruteo.aplicacion.puertos import Institucion
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres
from ruteo.presentacion.vistas import VistaDemanda

ESCUELAS_CON_DEMANDA = tuple(replace(e, demanda=d) for e, d in zip(ESCUELAS, (1077, 35, 0)))


def consultar(perfil: Perfil, escuelas=ESCUELAS_CON_DEMANDA):
    """Invoca la vista de la demanda con las escuelas fijas dadas y el perfil indicado."""
    vista = VistaDemanda.as_view(fabrica_caso_uso=lambda: ConsultarDemanda(RepositorioFijo(escuelas)))
    return vista(autenticar(APIRequestFactory().get("/api/ruteo/demanda/"), perfil))


def prueba_la_demanda_cuenta_las_instituciones_pae_y_suma_sus_estudiantes() -> None:
    """La demanda del ciclo son las instituciones PAE registradas y la suma de sus kits (1 por estudiante); sin escuelas es 0 y 0."""
    assert ConsultarDemanda(RepositorioFijo(ESCUELAS_CON_DEMANDA)).ejecutar() == Demanda(3, 1112)
    assert ConsultarDemanda(RepositorioFijo(())).ejecutar() == Demanda(0, 0)


def prueba_la_ruta_apunta_a_la_vista() -> None:
    """La URL pública resuelve a VistaDemanda."""
    assert resolve("/api/ruteo/demanda/").func.view_class is VistaDemanda


@pytest.mark.parametrize("perfil", [Perfil.PROVEEDOR, Perfil.ESPECIALISTA_TI])
def prueba_el_proveedor_y_el_especialista_ti_leen_la_demanda(perfil: Perfil) -> None:
    """Ambos perfiles reciben 200 con las instituciones y los kits."""
    respuesta = consultar(perfil)

    assert (respuesta.status_code, respuesta.data) == (200, {"instituciones": 3, "kits": 1112})


def prueba_sin_sesion_responde_401() -> None:
    """Sin sesión responde 401 con el detalle exacto."""
    respuesta = APIClient().get("/api/ruteo/demanda/")

    assert (respuesta.status_code, respuesta.json()) == (401, {"detalle": "Inicia sesión para continuar."})


@pytest.mark.integracion
@pytest.mark.django_db
def prueba_la_demanda_se_lee_de_las_instituciones_registradas() -> None:
    """Con PostgreSQL cuenta las instituciones registradas y suma sus estudiantes."""
    repositorio = RepositorioEscuelasPostgres()
    for escuela, estudiantes in zip(ESCUELAS, (1077, 35, 0)):
        repositorio.registrar(Institucion(escuela, "IBARRA", "SAGRARIO", "Fiscal", estudiantes))

    assert ConsultarDemanda(repositorio).ejecutar() == Demanda(3, 1112)
