"""Pruebas de integración de las funciones almacenadas de bodegas sobre PostgreSQL."""
import pytest
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction

from ruteo.dominio.bodegas import Bodega
from ruteo.dominio.modelo import Punto
from ruteo.infraestructura.repositorio_bodegas import RepositorioBodegasPostgres

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]

IBARRA, OTAVALO = Punto(0.3517, -78.1222), Punto(0.2343, -78.2611)


@pytest.fixture
def usuarios() -> tuple[int, int]:
    """Crea dos proveedores y devuelve sus ids."""
    return tuple(User.objects.create_user(f"p{i}@correo.ec", password="Bodega-Ibarra-2026").id for i in (1, 2))


def prueba_crea_lista_actualiza_y_elimina_solo_las_del_usuario(usuarios) -> None:
    """Cada usuario ve sus bodegas por id; actualizar conserva la marca de principal y eliminar la borra."""
    uno, dos = usuarios
    repositorio = RepositorioBodegasPostgres()
    a = repositorio.crear(uno, Bodega(None, "Norte", IBARRA, 7 * 3600, True))
    b = repositorio.crear(uno, Bodega(None, "Sur", OTAVALO, 6 * 3600))
    c = repositorio.crear(dos, Bodega(None, "Norte", IBARRA, 7 * 3600, True))

    repositorio.actualizar(uno, Bodega(a, "Matriz", OTAVALO, 5 * 3600, False))
    repositorio.eliminar(dos, b)
    repositorio.eliminar(uno, b)

    assert repositorio.listar(uno) == (Bodega(a, "Matriz", OTAVALO, 5 * 3600, True),)
    assert repositorio.listar(dos) == (Bodega(c, "Norte", IBARRA, 7 * 3600, True),)


def prueba_marcar_principal_deja_una_sola_por_usuario(usuarios) -> None:
    """Marcar una bodega quita la marca de las demás del usuario y no toca las de otro."""
    uno, dos = usuarios
    repositorio = RepositorioBodegasPostgres()
    a = repositorio.crear(uno, Bodega(None, "A", IBARRA, 7 * 3600, True))
    b = repositorio.crear(uno, Bodega(None, "B", IBARRA, 7 * 3600))
    repositorio.crear(dos, Bodega(None, "C", IBARRA, 7 * 3600, True))

    repositorio.marcar_principal(uno, b)
    repositorio.marcar_principal(dos, a)

    assert [(x.id, x.principal) for x in repositorio.listar(uno)] == [(a, False), (b, True)]
    assert [x.principal for x in repositorio.listar(dos)] == [True]


def prueba_el_esquema_impide_nombres_repetidos_y_dos_principales(usuarios) -> None:
    """UNIQUE (usuario, nombre) y el índice de una principal por usuario rechazan los duplicados; otro usuario repite nombre."""
    uno, dos = usuarios
    repositorio = RepositorioBodegasPostgres()
    repositorio.crear(uno, Bodega(None, "Norte", IBARRA, 7 * 3600, True))

    for bodega in (Bodega(None, "Norte", IBARRA, 7 * 3600), Bodega(None, "Sur", IBARRA, 7 * 3600, True)):
        with pytest.raises(IntegrityError), transaction.atomic():
            repositorio.crear(uno, bodega)
    repositorio.crear(dos, Bodega(None, "Norte", IBARRA, 7 * 3600, True))

    assert [x.nombre for x in repositorio.listar(uno)] == ["Norte"]
    assert [x.nombre for x in repositorio.listar(dos)] == ["Norte"]
