"""Usuarios sobre el sistema de autenticación de Django; cada perfil es un grupo con su nombre."""
from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

from cuentas.dominio.perfiles import Perfil


class UsuarioRechazado(Exception):
    pass


def perfil_de(usuario) -> Perfil | None:
    """Devuelve el perfil del usuario según sus grupos, o None si no tiene sesión ni perfil."""
    if not usuario.is_authenticated:
        return None
    nombre = usuario.groups.filter(name__in=list(Perfil)).values_list("name", flat=True).first()
    return Perfil(nombre) if nombre else None


def crear_usuario(identificador: str, nombre: str, perfil: Perfil, contrasena: str) -> None:
    """Crea el usuario activo con su perfil; UsuarioRechazado si el identificador existe o los datos o la contraseña no son válidos."""
    usuario = User(username=identificador, first_name=nombre)
    try:
        usuario.clean_fields(exclude=["password"])
    except ValidationError as error:
        raise UsuarioRechazado("Datos inválidos: " + " ".join(error.messages)) from error
    try:
        validate_password(contrasena, usuario)
    except ValidationError as error:
        raise UsuarioRechazado("Contraseña rechazada: " + " ".join(error.messages)) from error
    with transaction.atomic():
        if User.objects.select_for_update().filter(username=identificador).exists():
            raise UsuarioRechazado(f"Ya existe un usuario con el identificador {identificador}.")
        usuario.set_password(contrasena)
        usuario.save()
        usuario.groups.add(Group.objects.get_or_create(name=perfil)[0])
