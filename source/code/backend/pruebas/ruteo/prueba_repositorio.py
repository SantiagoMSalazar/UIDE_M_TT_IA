"""Pruebas de integración del repositorio de escuelas sobre PostgreSQL."""
import pytest
from django.db import IntegrityError

from ruteo.aplicacion.puertos import Institucion
from ruteo.dominio.modelo import Escuela, Punto
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]


def institucion(
    amie: str, nombre: str, canton: str = "IBARRA", parroquia: str = "SAGRARIO", estudiantes: int = 0
) -> Institucion:
    """Arma una institución fiscal de prueba."""
    return Institucion(Escuela(amie, nombre, Punto(0.35, -78.12)), canton, parroquia, "Fiscal", estudiantes)


def prueba_registra_y_lista_las_escuelas_ordenadas_por_amie() -> None:
    """Lo registrado se lista como escuelas del dominio, ordenadas por AMIE."""
    repositorio = RepositorioEscuelasPostgres()

    repositorio.registrar(institucion("10H2", "Escuela Dos", "OTAVALO", "SAGRARIO", 35))
    repositorio.registrar(institucion("10H1", "Escuela Uno", estudiantes=1077))

    assert repositorio.listar() == (
        Escuela("10H1", "Escuela Uno", Punto(0.35, -78.12), demanda=1077),
        Escuela("10H2", "Escuela Dos", Punto(0.35, -78.12), demanda=35),
    )


def prueba_registrar_el_mismo_amie_actualiza_sin_duplicar() -> None:
    """Registrar otra vez un AMIE actualiza sus datos, incluidos los estudiantes."""
    repositorio = RepositorioEscuelasPostgres()

    repositorio.registrar(institucion("10H1", "Nombre anterior", estudiantes=10))
    repositorio.registrar(institucion("10H1", "Nombre nuevo", "OTAVALO", "JORDAN", 75))

    assert repositorio.listar() == (Escuela("10H1", "Nombre nuevo", Punto(0.35, -78.12), demanda=75),)


def prueba_rechaza_estudiantes_negativos() -> None:
    """La base no admite una institución con estudiantes negativos."""
    with pytest.raises(IntegrityError):
        RepositorioEscuelasPostgres().registrar(institucion("10H1", "Escuela Uno", estudiantes=-1))
