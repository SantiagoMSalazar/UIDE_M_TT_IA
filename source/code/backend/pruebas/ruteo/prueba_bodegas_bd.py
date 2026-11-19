"""Pruebas de integración de las funciones almacenadas de bodegas sobre PostgreSQL."""
import threading

import pytest
from django.contrib.auth.models import User
from django.db import IntegrityError, connections, transaction

from pruebas.ruteo.prueba_bodegas import RedFija
from ruteo.dominio.bodegas import Bodega, BodegaInvalida
from ruteo.dominio.modelo import Punto
from ruteo.infraestructura import fabrica
from ruteo.infraestructura.repositorio_bodegas import RepositorioBodegasPostgres

pytestmark = pytest.mark.integracion

IBARRA, OTAVALO = Punto(0.3517, -78.1222), Punto(0.2343, -78.2611)


@pytest.fixture
def usuarios() -> tuple[int, int]:
    """Crea dos proveedores y devuelve sus ids."""
    return tuple(User.objects.create_user(f"p{i}@correo.ec", password="Bodega-Ibarra-2026").id for i in (1, 2))


@pytest.fixture
def usuarios_confirmados(django_db_setup, django_db_blocker):
    """Crea y confirma dos proveedores, visibles para otras conexiones, y al final los borra con sus bodegas."""
    with django_db_blocker.unblock():
        ids = tuple(User.objects.create_user(f"c{i}@correo.ec", password="Bodega-Ibarra-2026").id for i in (1, 2))
        try:
            yield ids
        finally:
            User.objects.filter(id__in=ids).delete()


@pytest.mark.django_db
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


@pytest.mark.django_db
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


@pytest.mark.django_db
def prueba_el_esquema_impide_nombres_repetidos_y_dos_principales(usuarios) -> None:
    """UNIQUE (usuario, nombre) llega como nombre repetido del dominio al crear o renombrar; dos principales, IntegrityError; otro usuario repite nombre."""
    uno, dos = usuarios
    repositorio = RepositorioBodegasPostgres()
    repositorio.crear(uno, Bodega(None, "Norte", IBARRA, 7 * 3600, True))
    sur = repositorio.crear(uno, Bodega(None, "Sur", IBARRA, 7 * 3600))

    for guardar in (lambda: repositorio.crear(uno, Bodega(None, "Norte", IBARRA, 7 * 3600)),
                    lambda: repositorio.actualizar(uno, Bodega(sur, "Norte", IBARRA, 7 * 3600))):
        with pytest.raises(BodegaInvalida, match=r"^Ya tienes una bodega con ese nombre\.$") as error, transaction.atomic():
            guardar()
        assert error.value.campo == "nombre"
    with pytest.raises(IntegrityError), transaction.atomic():
        repositorio.crear(uno, Bodega(None, "Este", IBARRA, 7 * 3600, True))
    repositorio.crear(dos, Bodega(None, "Norte", IBARRA, 7 * 3600, True))

    assert [x.nombre for x in repositorio.listar(uno)] == ["Norte", "Sur"]
    assert [x.nombre for x in repositorio.listar(dos)] == ["Norte"]


class RepositorioEnEspera(RepositorioBodegasPostgres):
    def __init__(self, barrera: threading.Barrier) -> None:
        """Usa la barrera compartida por las peticiones simultáneas."""
        super().__init__()
        self._barrera = barrera

    def listar(self, usuario_id: int) -> tuple[Bodega, ...]:
        """Lee las bodegas y espera hasta un segundo a la otra petición, para que ambas decidan sobre la misma lectura si nada las ordena."""
        bodegas = super().listar(usuario_id)
        try:
            self._barrera.wait(timeout=1)
        except threading.BrokenBarrierError:
            pass
        return bodegas


def en_paralelo(monkeypatch, *acciones) -> list:
    """Corre cada acción en su hilo y conexión con el caso de uso de la fábrica y el repositorio en espera; devuelve el resultado o la excepción de cada una."""
    barrera = threading.Barrier(len(acciones))
    monkeypatch.setattr(fabrica, "RepositorioBodegasPostgres", lambda: RepositorioEnEspera(barrera))
    monkeypatch.setattr(fabrica, "RedVialOsrm", lambda cliente: RedFija())
    resultados: list = [None] * len(acciones)

    def correr(indice: int) -> None:
        """Ejecuta la acción con un caso de uso propio y cierra la conexión del hilo."""
        try:
            resultados[indice] = acciones[indice](fabrica.construir_gestionar_bodegas())
        except Exception as error:
            resultados[indice] = error
        finally:
            connections.close_all()

    hilos = [threading.Thread(target=correr, args=(i,)) for i in range(len(acciones))]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()
    return resultados


def prueba_dos_altas_simultaneas_con_el_mismo_nombre_guardan_una_y_la_otra_es_nombre_repetido(usuarios_confirmados, monkeypatch) -> None:
    """Dos altas a la vez con el mismo nombre: una queda como principal y la otra es BodegaInvalida en nombre, nunca un error de la base."""
    uno, _ = usuarios_confirmados

    resultados = en_paralelo(monkeypatch, *[lambda caso: caso.crear(uno, "Norte", IBARRA, 7 * 3600)] * 2)

    errores = [r for r in resultados if isinstance(r, Exception)]
    assert [type(e) for e in errores] == [BodegaInvalida]
    assert (str(errores[0]), errores[0].campo) == ("Ya tienes una bodega con ese nombre.", "nombre")
    assert [(b.nombre, b.principal) for b in RepositorioBodegasPostgres().listar(uno)] == [("Norte", True)]


def prueba_dos_bajas_simultaneas_dejan_como_principal_la_que_queda(usuarios_confirmados, monkeypatch) -> None:
    """Borrar a la vez la principal y la siguiente deja como principal la única bodega que queda."""
    uno, _ = usuarios_confirmados
    repositorio = RepositorioBodegasPostgres()
    a, b, c = (repositorio.crear(uno, Bodega(None, n, IBARRA, 7 * 3600, n == "A")) for n in "ABC")

    resultados = en_paralelo(monkeypatch, lambda caso: caso.eliminar(uno, a), lambda caso: caso.eliminar(uno, b))

    assert resultados == [None, None]
    assert repositorio.listar(uno) == (Bodega(c, "C", IBARRA, 7 * 3600, True),)
