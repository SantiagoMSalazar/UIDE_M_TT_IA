"""Comando que compara Clarke-Wright con ACO en varias semillas sobre la misma matriz."""
from django.core.management.base import BaseCommand, CommandError

from ruteo.aplicacion.ejecutar_ruteo import SinEscuelasRegistradas
from ruteo.aplicacion.puertos import ErrorFuenteMatriz
from ruteo.infraestructura.fabrica import construir_comparar_algoritmos

FILA = "{:<14}{:>7}{:>16}{:>7}{:>6}  {:<8}{:>10}"


class Command(BaseCommand):
    help = "Compara Clarke-Wright + 2-opt con ACO en varias semillas sobre la misma instancia, sin guardar ejecuciones."

    def add_arguments(self, parser) -> None:
        """Declara las semillas de ACO, por defecto 0 a 4."""
        parser.add_argument("--semillas", nargs="+", type=int, default=[0, 1, 2, 3, 4], help="Semillas de ACO")

    def handle(self, *args, semillas: list[int], **opciones) -> None:
        """Corre la comparación e imprime la tabla y la brecha de ACO frente a Clarke-Wright."""
        try:
            comparacion = construir_comparar_algoritmos().ejecutar(semillas)
        except (SinEscuelasRegistradas, ErrorFuenteMatriz) as error:
            raise CommandError(str(error)) from error
        self.stdout.write(FILA.format("Algoritmo", "Semilla", "Distancia (km)", "Rutas", "Días", "Factible", "Segundos"))
        for r in (comparacion.clarke_wright, *comparacion.aco):
            self.stdout.write(FILA.format(
                r.algoritmo, "-" if r.semilla is None else r.semilla, f"{r.distancia_m / 1000:.3f}",
                r.rutas, r.dias, "sí" if r.factible else "no", f"{r.duracion_s:.2f}",
            ))
        for nombre, distancia in (("mejor", comparacion.mejor_aco_m), ("media", comparacion.media_aco_m)):
            self.stdout.write(
                f"ACO {nombre}: {distancia / 1000:.3f} km, brecha {comparacion.brecha_pct(distancia):.2f} % frente a Clarke-Wright"
            )
