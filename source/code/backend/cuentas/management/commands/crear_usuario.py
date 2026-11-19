"""Comando que da de alta un usuario con perfil proveedor o especialista_ti."""
from getpass import getpass
from os import environ

from django.core.management.base import BaseCommand, CommandError

from cuentas.dominio.perfiles import Perfil
from cuentas.infraestructura.usuarios import UsuarioRechazado, crear_usuario


class Command(BaseCommand):
    help = "Crea un usuario; la contraseña se pide dos veces sin eco o se lee de CREAR_USUARIO_CONTRASENA."

    def add_arguments(self, parser) -> None:
        """Declara el identificador, el nombre y el rol del usuario."""
        parser.add_argument("identificador", help="Correo institucional o RUC con que inicia sesión")
        parser.add_argument("--nombre", required=True, help="Nombre visible del usuario o del proveedor")
        parser.add_argument("--rol", required=True, choices=[perfil.value for perfil in Perfil], help="Perfil de acceso")

    def handle(self, *args, identificador: str, nombre: str, rol: str, **opciones) -> None:
        """Lee la contraseña, crea el usuario y termina con error sin crear nada si algo no es válido."""
        contrasena = environ.get("CREAR_USUARIO_CONTRASENA") or self.pedir_contrasena()
        try:
            crear_usuario(identificador, nombre, Perfil(rol), contrasena)
        except UsuarioRechazado as error:
            raise CommandError(str(error)) from error
        self.stdout.write(f"Usuario {identificador} creado con el perfil {rol}.")

    def pedir_contrasena(self) -> str:
        """Pide la contraseña dos veces sin eco y exige que coincidan."""
        contrasena = getpass("Contraseña: ")
        if getpass("Repite la contraseña: ") != contrasena:
            raise CommandError("Las contraseñas no coinciden.")
        return contrasena
