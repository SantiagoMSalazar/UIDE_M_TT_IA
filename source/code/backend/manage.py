#!/usr/bin/env python
"""Punto de entrada de los comandos administrativos de Django."""
import os
import sys


def principal() -> None:
    """Ejecuta el comando de Django recibido por la línea de comandos."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "configuracion.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    principal()
