"""Pruebas de integración del comando crear_usuario."""
from io import StringIO

import pytest
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.core.management import CommandError, call_command

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]

CONTRASENA = "Bodega-Ibarra-2026"


def crear(identificador: str = "1790012345001", rol: str = "proveedor") -> str:
    """Ejecuta el comando con el nombre y rol dados y devuelve su salida."""
    salida = StringIO()
    call_command("crear_usuario", identificador, "--nombre", "Alimentos del Norte", "--rol", rol, stdout=salida)
    return salida.getvalue()


def prueba_crea_el_usuario_con_la_contrasena_de_la_variable(monkeypatch) -> None:
    """Con CREAR_USUARIO_CONTRASENA crea el usuario activo con su nombre, perfil y contraseña."""
    monkeypatch.setenv("CREAR_USUARIO_CONTRASENA", CONTRASENA)

    salida = crear()

    usuario = authenticate(username="1790012345001", password=CONTRASENA)
    assert salida == "Usuario 1790012345001 creado con el perfil proveedor.\n"
    assert usuario.first_name == "Alimentos del Norte"
    assert list(usuario.groups.values_list("name", flat=True)) == ["proveedor"]


def prueba_pide_la_contrasena_dos_veces_sin_eco(monkeypatch) -> None:
    """Sin la variable pide la contraseña dos veces con getpass; si no coinciden no crea nada."""
    monkeypatch.delenv("CREAR_USUARIO_CONTRASENA", raising=False)
    respuestas = iter([CONTRASENA, "otra-distinta-2026", CONTRASENA, CONTRASENA])
    monkeypatch.setattr("cuentas.management.commands.crear_usuario.getpass", lambda texto: next(respuestas))

    with pytest.raises(CommandError, match="^Las contraseñas no coinciden.$"):
        crear()
    assert not User.objects.exists()

    crear("ti@educacion.gob.ec", "especialista_ti")
    usuario = authenticate(username="ti@educacion.gob.ec", password=CONTRASENA)
    assert list(usuario.groups.values_list("name", flat=True)) == ["especialista_ti"]


def prueba_identificador_repetido_falla_sin_crear_nada(monkeypatch) -> None:
    """Un identificador existente termina con error y deja intacto el usuario original."""
    monkeypatch.setenv("CREAR_USUARIO_CONTRASENA", CONTRASENA)
    crear()
    monkeypatch.setenv("CREAR_USUARIO_CONTRASENA", "Otra-Clave-Segura-99")

    with pytest.raises(CommandError, match="^Ya existe un usuario con el identificador 1790012345001.$"):
        crear(rol="especialista_ti")

    assert User.objects.count() == 1
    usuario = authenticate(username="1790012345001", password=CONTRASENA)
    assert list(usuario.groups.values_list("name", flat=True)) == ["proveedor"]


def prueba_contrasena_debil_falla_sin_crear_nada(monkeypatch) -> None:
    """Una contraseña que no pasa los validadores de Django termina con error y no crea el usuario."""
    monkeypatch.setenv("CREAR_USUARIO_CONTRASENA", "123")

    with pytest.raises(CommandError) as error:
        crear()

    assert str(error.value).startswith("Contraseña rechazada: ")
    assert not User.objects.exists()


def prueba_rol_invalido_es_rechazado(monkeypatch) -> None:
    """Un rol fuera de proveedor y especialista_ti es rechazado sin crear nada."""
    monkeypatch.setenv("CREAR_USUARIO_CONTRASENA", CONTRASENA)

    with pytest.raises(CommandError):
        crear(rol="administrador")

    assert not User.objects.exists()
