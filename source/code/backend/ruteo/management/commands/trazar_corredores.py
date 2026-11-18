"""Comando que traza con OSRM los corredores viales del catálogo y guarda su geometría y sus pares de nodos."""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ruteo.aplicacion.puertos import ErrorFuenteMatriz
from ruteo.aplicacion.vias import CorredorCatalogo, Lugar, LugarSinUbicar
from ruteo.dominio.modelo import Punto
from ruteo.infraestructura.fabrica import construir_trazar_corredores


def leer_catalogo(ruta: Path) -> tuple[CorredorCatalogo, ...]:
    """Lee el JSON del catálogo: cada lugar trae cantón y parroquia o latitud y longitud manuales, y si es pueblo."""
    datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    return tuple(
        CorredorCatalogo(c["id"], c["descripcion"], tuple(
            Lugar(
                l["nombre"], l.get("canton"), l.get("parroquia"),
                Punto(l["latitud"], l["longitud"]) if "latitud" in l else None, l["poblado"] is True,
            )
            for l in c["lugares"]
        ))
        for c in datos["corredores"]
    )


class Command(BaseCommand):
    help = "Traza cada corredor del catálogo con OSRM y guarda su geometría, pares y coordenadas de nodos OSM y sus pueblos de paso."

    def add_arguments(self, parser) -> None:
        """Declara la ruta opcional del catálogo (por defecto datos/corredores_imbabura.json de source/BD)."""
        parser.add_argument("ruta", nargs="?", default=settings.DIRECTORIO_BD / "datos" / "corredores_imbabura.json")

    def handle(self, *args, ruta: str, **opciones) -> None:
        """Traza todo el catálogo en una transacción e imprime por corredor sus puntos, kilómetros y pares."""
        try:
            with transaction.atomic():
                resumenes = construir_trazar_corredores().ejecutar(leer_catalogo(ruta))
        except (OSError, ValueError, KeyError, LugarSinUbicar, ErrorFuenteMatriz) as error:
            raise CommandError(str(error)) from error
        for r in resumenes:
            puntos = " → ".join(f"{nombre} ({p.latitud:.5f}, {p.longitud:.5f})" for nombre, p in r.puntos)
            self.stdout.write(f"{r.descripcion}: {puntos}; {r.distancia_m / 1000:.1f} km; {r.pares} pares")
        self.stdout.write(f"Corredores trazados: {len(resumenes)}")
