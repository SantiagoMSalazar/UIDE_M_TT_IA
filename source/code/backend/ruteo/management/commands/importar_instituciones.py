"""Comando que importa las instituciones PAE desde la hoja Nodos del Excel versionado."""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ruteo.aplicacion.importar_instituciones import ErrorImportacion
from ruteo.infraestructura.fabrica import construir_importar_instituciones
from ruteo.infraestructura.lector_excel import leer_filas

NOMBRE_EXCEL = "dataset_final.xlsx"


class Command(BaseCommand):
    help = (
        "Importa o actualiza, con sus estudiantes, las instituciones atendidas por el PAE (atendida_pae) "
        f"de la hoja Nodos de un Excel; por defecto source/BD/datos/{NOMBRE_EXCEL}."
    )

    def add_arguments(self, parser) -> None:
        """Declara la ruta del Excel como argumento opcional que apunta al dataset versionado."""
        parser.add_argument(
            "ruta", nargs="?", default=str(settings.DIRECTORIO_BD / "datos" / NOMBRE_EXCEL),
            help=f"Ruta del archivo .xlsx con la hoja Nodos (por defecto, datos/{NOMBRE_EXCEL} de source/BD)",
        )

    def handle(self, *args, ruta: str, **opciones) -> None:
        """Lee el Excel, registra las filas válidas en una transacción y reporta cada problema."""
        try:
            filas = leer_filas(ruta)
        except (ErrorImportacion, OSError) as error:
            raise CommandError(str(error)) from error
        with transaction.atomic():
            resultado = construir_importar_instituciones().ejecutar(filas)
        for problema in resultado.problemas:
            self.stderr.write(problema)
        detalle = ", ".join(f"{nombre} {cantidad}" for nombre, cantidad in sorted(resultado.registradas.items()))
        self.stdout.write(f"Instituciones PAE registradas: {sum(resultado.registradas.values())} ({detalle})")
        self.stdout.write(f"Filas omitidas por no ser PAE: {resultado.omitidas_no_pae}")
        self.stdout.write(f"Filas rechazadas: {len(resultado.problemas)}")
