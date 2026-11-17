"""Comando que compara Clarke-Wright con ACO en varias semillas sobre la misma matriz, con estadísticas y Wilcoxon."""
import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from ruteo.aplicacion.comparar_algoritmos import resumir
from ruteo.aplicacion.ejecutar_ruteo import SinEscuelasRegistradas
from ruteo.aplicacion.puertos import ErrorFuenteMatriz
from ruteo.infraestructura.fabrica import construir_comparar_algoritmos

FILA = "{:<14}{:>7}{:>16}{:>7}{:>6}  {:<8}{:>10}"


class Command(BaseCommand):
    help = "Compara Clarke-Wright + 2-opt con ACO en varias semillas sobre la misma instancia, sin guardar ejecuciones."

    def add_arguments(self, parser) -> None:
        """Declara las semillas o el número de corridas de ACO (por defecto semillas 0 a 4) y el CSV opcional."""
        parser.add_argument("--semillas", nargs="+", type=int, help="Semillas de ACO (por defecto 0 a 4)")
        parser.add_argument("--corridas", type=int, help="Corre ACO con las semillas 0 a N − 1")
        parser.add_argument("--csv", dest="ruta_csv", type=Path, help="Archivo CSV con una fila por corrida")

    def handle(self, *args, semillas: list[int] | None, corridas: int | None, ruta_csv: Path | None, **opciones) -> None:
        """Corre la comparación, imprime la tabla, el resumen de ACO y Wilcoxon, y opcionalmente escribe el CSV."""
        if corridas is not None and semillas is not None:
            raise CommandError("usa --corridas o --semillas, no ambas")
        if corridas is not None and corridas < 1:
            raise CommandError("--corridas debe ser al menos 1")
        try:
            comparacion = construir_comparar_algoritmos().ejecutar(semillas or list(range(corridas or 5)))
        except (SinEscuelasRegistradas, ErrorFuenteMatriz) as error:
            raise CommandError(str(error)) from error
        filas = [
            (r.algoritmo, r.semilla, f"{r.distancia_m / 1000:.3f}",
             r.rutas, r.dias, "sí" if r.factible else "no", f"{r.duracion_s:.2f}")
            for r in (comparacion.clarke_wright, *comparacion.aco)
        ]
        self.stdout.write(FILA.format("Algoritmo", "Semilla", "Distancia (km)", "Rutas", "Días", "Factible", "Segundos"))
        for fila in filas:
            self.stdout.write(FILA.format(fila[0], "-" if fila[1] is None else fila[1], *fila[2:]))
        resumen = resumir(comparacion)
        for nombre, distancia, brecha in (
            ("mejor", resumen.mejor_m, resumen.brecha_mejor_pct), ("media", resumen.media_m, resumen.brecha_media_pct),
            ("mediana", resumen.mediana_m, resumen.brecha_mediana_pct),
        ):
            self.stdout.write(f"ACO {nombre}: {distancia / 1000:.3f} km, brecha {brecha:.2f} % frente a Clarke-Wright")
        for nombre, distancia in (
            ("peor", resumen.peor_m), ("desviación estándar", resumen.desviacion_m), ("IQR (Q3 − Q1)", resumen.iqr_m),
        ):
            self.stdout.write(f"ACO {nombre}: {distancia / 1000:.3f} km")
        self.stdout.write(f"ACO tiempo medio: {resumen.media_s:.2f} s")
        prueba = resumen.wilcoxon
        if prueba is None:
            self.stdout.write("Wilcoxon: no aplica, todas las corridas de ACO igualan a Clarke-Wright")
        else:
            p = f"p = {prueba.p:.4g}"
            self.stdout.write(f"Wilcoxon de una muestra (ACO < Clarke-Wright, α = 0,05): estadístico = {prueba.estadistico}, {p}")
            self.stdout.write(
                f"ACO es significativamente menor que Clarke-Wright ({p})" if prueba.significativa
                else f"no hay diferencia significativa ({p})"
            )
        if ruta_csv is not None:
            ruta_csv.parent.mkdir(parents=True, exist_ok=True)
            with ruta_csv.open("w", encoding="utf-8", newline="") as archivo:
                escritor = csv.writer(archivo, lineterminator="\n")
                escritor.writerow(("algoritmo", "semilla", "distancia_km", "rutas", "dias", "factible", "segundos"))
                escritor.writerows(filas)
