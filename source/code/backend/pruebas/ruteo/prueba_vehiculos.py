"""Pruebas del caso de uso de la flota del proveedor con un repositorio de vehículos en memoria."""
from dataclasses import replace

import pytest

from ruteo.aplicacion.puertos import RepositorioVehiculos
from ruteo.aplicacion.vehiculos import GestionarVehiculos, VehiculoInexistente
from ruteo.dominio.vehiculos import Vehiculo, VehiculoInvalido


class RepositorioVehiculosMemoria(RepositorioVehiculos):
    def __init__(self) -> None:
        """Arranca sin vehículos; guarda cada uno con el id de su dueño."""
        self.vehiculos: dict[int, tuple[int, Vehiculo]] = {}

    def listar(self, usuario_id: int) -> tuple[Vehiculo, ...]:
        """Devuelve los vehículos del usuario por id."""
        return tuple(v for u, v in sorted(self.vehiculos.values(), key=lambda x: x[1].id) if u == usuario_id)

    def guardar(self, usuario_id: int, vehiculo: Vehiculo) -> int:
        """Da de alta el vehículo con el siguiente id si no tiene, o lo reemplaza; devuelve su id."""
        identificador = vehiculo.id or max(self.vehiculos, default=0) + 1
        self.vehiculos[identificador] = (usuario_id, replace(vehiculo, id=identificador))
        return identificador

    def eliminar(self, usuario_id: int, identificador: int) -> None:
        """Borra el vehículo."""
        del self.vehiculos[identificador]


def vehiculo(nombre: str = "Camión 1", placa: str = "IBA-1234", **cambios) -> Vehiculo:
    """Vehículo sin id con datos válidos y los cambios dados."""
    return Vehiculo(None, nombre, cambios.pop("tipo", "Camión"), placa, cambios.pop("conductor", "Juan Pérez"),
                    cambios.pop("capacidad_kits", 15000), cambios.pop("disponible", True))


def con_vehiculos(*vehiculos: tuple[int, str, str]) -> RepositorioVehiculosMemoria:
    """Crea con el caso de uso los vehículos (usuario, nombre, placa) en orden."""
    repositorio = RepositorioVehiculosMemoria()
    for usuario_id, nombre, placa in vehiculos:
        GestionarVehiculos(repositorio).crear(usuario_id, vehiculo(nombre, placa))
    return repositorio


def prueba_crear_guarda_la_placa_en_mayusculas_y_disponible_por_defecto() -> None:
    """El alta devuelve el vehículo con su id, la placa en mayúsculas y disponible si no se indica otra cosa."""
    repositorio = RepositorioVehiculosMemoria()

    creado = GestionarVehiculos(repositorio).crear(1, vehiculo(placa="iba-123"))

    assert creado == Vehiculo(1, "Camión 1", "Camión", "IBA-123", "Juan Pérez", 15000, True)
    assert repositorio.vehiculos == {1: (1, creado)}


def prueba_cada_proveedor_lista_solo_sus_vehiculos_por_id() -> None:
    """La lista del proveedor trae solo sus vehículos, del más antiguo al más nuevo."""
    repositorio = con_vehiculos((1, "A", "AAA-111"), (2, "B", "BBB-222"), (1, "C", "CCC-333"))

    assert [(v.id, v.nombre) for v in GestionarVehiculos(repositorio).listar(1)] == [(1, "A"), (3, "C")]


def prueba_placa_y_nombre_son_unicos_por_proveedor_sin_importar_mayusculas_de_la_placa() -> None:
    """Repetir placa (en minúsculas) y nombre del mismo proveedor falla con ambos campos y no guarda; otro proveedor sí puede."""
    repositorio = con_vehiculos((1, "Camión 1", "IBA-1234"))

    with pytest.raises(VehiculoInvalido) as error:
        GestionarVehiculos(repositorio).crear(1, vehiculo(placa="iba-1234"))

    assert error.value.errores == {
        "nombre": "Ya tienes un vehículo con ese nombre.", "placa": "Ya tienes un vehículo con esa placa.",
    }
    assert len(repositorio.vehiculos) == 1
    assert GestionarVehiculos(repositorio).crear(2, vehiculo()).id == 2


def prueba_actualizar_conserva_su_propia_placa_y_rechaza_la_de_otro_vehiculo_propio() -> None:
    """Editar sin cambiar placa ni nombre se acepta; tomar la placa de otro vehículo propio falla sin cambiar nada."""
    repositorio = con_vehiculos((1, "A", "AAA-111"), (1, "B", "BBB-222"))
    caso = GestionarVehiculos(repositorio)

    editado = caso.actualizar(1, 2, vehiculo("B", "bbb-222", capacidad_kits=500, disponible=False))
    with pytest.raises(VehiculoInvalido) as error:
        caso.actualizar(1, 2, vehiculo("B", "AAA-111"))

    assert editado == Vehiculo(2, "B", "Camión", "BBB-222", "Juan Pérez", 500, False)
    assert error.value.errores == {"placa": "Ya tienes un vehículo con esa placa."}
    assert repositorio.vehiculos[2] == (1, editado)


@pytest.mark.parametrize("identificador", [1, 9])
def prueba_vehiculo_ajeno_o_inexistente_no_existe_para_el_proveedor(identificador: int) -> None:
    """Editar o borrar un vehículo de otro proveedor (1) o inexistente (9) lanza VehiculoInexistente y nada cambia."""
    repositorio = con_vehiculos((2, "Ajeno", "AJE-123"))
    antes = dict(repositorio.vehiculos)
    caso = GestionarVehiculos(repositorio)

    for accion in (lambda: caso.actualizar(1, identificador, vehiculo()), lambda: caso.eliminar(1, identificador)):
        with pytest.raises(VehiculoInexistente, match=rf"^No existe el vehículo {identificador}\.$"):
            accion()

    assert repositorio.vehiculos == antes


def prueba_cada_cambio_corre_dentro_de_la_unidad_exclusiva_del_proveedor() -> None:
    """Alta, edición y baja abren la unidad de trabajo exclusiva del proveedor que hace el cambio; listar no."""
    abiertas: list[int] = []

    class Registro:
        def __init__(self, usuario_id: int) -> None:
            """Anota el proveedor de la unidad abierta."""
            abiertas.append(usuario_id)

        def __enter__(self) -> None:
            """Entra sin hacer nada más."""

        def __exit__(self, *excepcion) -> None:
            """Sale sin suprimir errores."""

    caso = GestionarVehiculos(RepositorioVehiculosMemoria(), Registro)
    creado = caso.crear(7, vehiculo())
    caso.actualizar(7, creado.id, vehiculo(nombre="Otro"))
    caso.listar(7)
    caso.eliminar(7, creado.id)

    assert abiertas == [7, 7, 7]
