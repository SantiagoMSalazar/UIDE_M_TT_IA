"""Pruebas de integración de las funciones almacenadas de vehículos sobre PostgreSQL."""
import threading

import pytest
from django.contrib.auth.models import User
from django.db import IntegrityError, connections, transaction

from pruebas.ruteo.prueba_vehiculos import vehiculo
from ruteo.dominio.vehiculos import Vehiculo, VehiculoInvalido
from ruteo.infraestructura import fabrica
from ruteo.infraestructura.repositorio_vehiculos import RepositorioVehiculosPostgres

pytestmark = pytest.mark.integracion


@pytest.fixture
def usuarios() -> tuple[int, int]:
    """Crea dos proveedores y devuelve sus ids."""
    return tuple(User.objects.create_user(f"v{i}@correo.ec", password="Flota-Ibarra-2026").id for i in (1, 2))


@pytest.fixture
def usuarios_confirmados(django_db_setup, django_db_blocker):
    """Crea y confirma dos proveedores, visibles para otras conexiones, y al final los borra con sus vehículos."""
    with django_db_blocker.unblock():
        ids = tuple(User.objects.create_user(f"vc{i}@correo.ec", password="Flota-Ibarra-2026").id for i in (1, 2))
        try:
            yield ids
        finally:
            User.objects.filter(id__in=ids).delete()


@pytest.mark.django_db
def prueba_guarda_lista_actualiza_y_elimina_solo_los_del_usuario(usuarios) -> None:
    """Cada usuario ve sus vehículos por id; guardar con id cambia solo el propio y eliminar no toca los ajenos."""
    uno, dos = usuarios
    repositorio = RepositorioVehiculosPostgres()
    a = repositorio.guardar(uno, vehiculo("A", "AAA-111"))
    b = repositorio.guardar(uno, vehiculo("B", "BBB-222", disponible=False))
    c = repositorio.guardar(dos, vehiculo("A", "AAA-111"))

    assert repositorio.guardar(uno, Vehiculo(a, "Matriz", "Furgón", "MAT-1234", "Ana", 500, False)) == a
    repositorio.guardar(dos, Vehiculo(b, "Robado", "Furgón", "ROB-123", "X", 500))
    repositorio.eliminar(dos, a)
    repositorio.eliminar(uno, b)

    assert repositorio.listar(uno) == (Vehiculo(a, "Matriz", "Furgón", "MAT-1234", "Ana", 500, False),)
    assert repositorio.listar(dos) == (Vehiculo(c, "A", "Camión", "AAA-111", "Juan Pérez", 15000, True),)


@pytest.mark.django_db
def prueba_el_esquema_traduce_placa_y_nombre_repetidos_y_permite_repetirlos_a_otro_usuario(usuarios) -> None:
    """UNIQUE (usuario, placa) y (usuario, nombre) llegan como errores del dominio al crear o editar; otro usuario los repite."""
    uno, dos = usuarios
    repositorio = RepositorioVehiculosPostgres()
    repositorio.guardar(uno, vehiculo("A", "AAA-111"))
    b = repositorio.guardar(uno, vehiculo("B", "BBB-222"))

    casos = [
        (lambda: repositorio.guardar(uno, vehiculo("C", "AAA-111")), {"placa": "Ya tienes un vehículo con esa placa."}),
        (lambda: repositorio.guardar(uno, Vehiculo(b, "A", "Camión", "BBB-222", "X", 500)), {"nombre": "Ya tienes un vehículo con ese nombre."}),
    ]
    for guardar, errores in casos:
        with pytest.raises(VehiculoInvalido) as error, transaction.atomic():
            guardar()
        assert error.value.errores == errores
    repositorio.guardar(dos, vehiculo("A", "AAA-111"))

    assert [(v.nombre, v.placa) for v in repositorio.listar(uno)] == [("A", "AAA-111"), ("B", "BBB-222")]
    assert [v.placa for v in repositorio.listar(dos)] == ["AAA-111"]


@pytest.mark.django_db
@pytest.mark.parametrize(
    "invalido",
    [vehiculo(capacidad_kits=499), vehiculo(capacidad_kits=50001), vehiculo(tipo="Bus"), vehiculo(placa="abc-123"),
     vehiculo(nombre=""), vehiculo(nombre="x" * 41), vehiculo(conductor=""), vehiculo(conductor="x" * 81)],
)
def prueba_el_esquema_rechaza_datos_fuera_de_las_reglas(usuarios, invalido: Vehiculo) -> None:
    """Las restricciones CHECK repiten las reglas de S2 en la base: un dato inválido no se guarda."""
    repositorio = RepositorioVehiculosPostgres()

    with pytest.raises(IntegrityError), transaction.atomic():
        repositorio.guardar(usuarios[0], invalido)

    assert repositorio.listar(usuarios[0]) == ()


class RepositorioEnEspera(RepositorioVehiculosPostgres):
    def __init__(self, barrera: threading.Barrier) -> None:
        """Usa la barrera compartida por las peticiones simultáneas."""
        super().__init__()
        self._barrera = barrera

    def listar(self, usuario_id: int) -> tuple[Vehiculo, ...]:
        """Lee los vehículos y espera hasta un segundo a la otra petición, para que ambas decidan sobre la misma lectura si nada las ordena."""
        vehiculos = super().listar(usuario_id)
        try:
            self._barrera.wait(timeout=1)
        except threading.BrokenBarrierError:
            pass
        return vehiculos


def en_paralelo(monkeypatch, *acciones) -> list:
    """Corre cada acción en su hilo y conexión con el caso de uso de la fábrica y el repositorio en espera; devuelve el resultado o la excepción de cada una."""
    barrera = threading.Barrier(len(acciones))
    monkeypatch.setattr(fabrica, "RepositorioVehiculosPostgres", lambda: RepositorioEnEspera(barrera))
    resultados: list = [None] * len(acciones)

    def correr(indice: int) -> None:
        """Ejecuta la acción con un caso de uso propio y cierra la conexión del hilo."""
        try:
            resultados[indice] = acciones[indice](fabrica.construir_gestionar_vehiculos())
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


def prueba_dos_altas_simultaneas_con_la_misma_placa_las_ordena_el_cerrojo(usuarios_confirmados, monkeypatch) -> None:
    """Dos altas a la vez con la misma placa: una se guarda y la otra la rechaza el dominio tras esperar el cerrojo, sin pasar por la base."""
    uno, _ = usuarios_confirmados

    resultados = en_paralelo(monkeypatch, lambda caso: caso.crear(uno, vehiculo("A")), lambda caso: caso.crear(uno, vehiculo("B")))

    errores = [r for r in resultados if isinstance(r, Exception)]
    assert [type(e) for e in errores] == [VehiculoInvalido]
    assert errores[0].errores == {"placa": "Ya tienes un vehículo con esa placa."}
    assert errores[0].__cause__ is None
    assert len(RepositorioVehiculosPostgres().listar(uno)) == 1


def prueba_altas_simultaneas_de_proveedores_distintos_no_se_esperan_ni_chocan(usuarios_confirmados, monkeypatch) -> None:
    """Cada proveedor tiene su cerrojo: la misma placa a la vez en dos proveedores se guarda en ambos."""
    uno, dos = usuarios_confirmados

    resultados = en_paralelo(monkeypatch, lambda caso: caso.crear(uno, vehiculo()), lambda caso: caso.crear(dos, vehiculo()))

    assert [type(r) for r in resultados] == [Vehiculo, Vehiculo]
    assert [len(RepositorioVehiculosPostgres().listar(u)) for u in (uno, dos)] == [1, 1]
