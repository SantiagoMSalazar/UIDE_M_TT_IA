"""Comando que compara Clarke-Wright, ACO, GWO y OR-Tools sobre la misma matriz, con estadísticas y pruebas no paramétricas."""
import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from ruteo.aplicacion.comparar_algoritmos import contrastar, mann_whitney, resumir
from ruteo.aplicacion.ejecutar_ruteo import SinEscuelasRegistradas
from ruteo.aplicacion.puertos import ErrorFuenteMatriz, ErrorResolvedorReferencia
from ruteo.infraestructura.fabrica import construir_comparar_algoritmos

FILA = "{:<14}{:>7}{:>16}{:>7}{:>6}  {:<8}{:>10}"


class Command(BaseCommand):
    help = (
        "Compara Clarke-Wright + 2-opt y OR-Tools (una vez) con ACO y GWO en varias semillas sobre la misma instancia, "
        "sin guardar ejecuciones."
    )

    def add_arguments(self, parser) -> None:
        """Declara las semillas o el número de corridas de ACO y GWO (por defecto semillas 0 a 4) y el CSV opcional."""
        parser.add_argument("--semillas", nargs="+", type=int, help="Semillas de ACO y GWO (por defecto 0 a 4)")
        parser.add_argument("--corridas", type=int, help="Corre ACO y GWO con las semillas 0 a N − 1")
        parser.add_argument("--csv", dest="ruta_csv", type=Path, help="Archivo CSV con una fila por corrida")

    def handle(self, *args, semillas: list[int] | None, corridas: int | None, ruta_csv: Path | None, **opciones) -> None:
        """Corre la comparación, imprime la tabla, los resúmenes, Wilcoxon, Mann-Whitney y A12, y opcionalmente el CSV."""
        if corridas is not None and semillas is not None:
            raise CommandError("usa --corridas o --semillas, no ambas")
        if corridas is not None and corridas < 1:
            raise CommandError("--corridas debe ser al menos 1")
        try:
            comparacion = construir_comparar_algoritmos().ejecutar(semillas or list(range(corridas or 5)))
        except (SinEscuelasRegistradas, ErrorFuenteMatriz, ErrorResolvedorReferencia) as error:
            raise CommandError(str(error)) from error
        filas = [
            (r.algoritmo, r.semilla, f"{r.distancia_m / 1000:.3f}",
             r.rutas, r.dias, "sí" if r.factible else "no", f"{r.duracion_s:.2f}")
            for r in (comparacion.clarke_wright, *comparacion.aco, *comparacion.gwo, comparacion.ortools)
        ]
        self.stdout.write(FILA.format("Algoritmo", "Semilla", "Distancia (km)", "Rutas", "Días", "Factible", "Segundos"))
        for fila in filas:
            self.stdout.write(FILA.format(fila[0], "-" if fila[1] is None else fila[1], *fila[2:]))
        referencias = (comparacion.clarke_wright, comparacion.ortools)
        for nombre, ejecuciones in (("ACO", comparacion.aco), ("GWO", comparacion.gwo)):
            resumen = resumir(ejecuciones)
            contra_cw, contra_ortools = (contrastar(ejecuciones, referencia.distancia_m) for referencia in referencias)
            for etiqueta, distancia, brecha_cw, brecha_ortools in (
                ("mejor", resumen.mejor_m, contra_cw.brecha_mejor_pct, contra_ortools.brecha_mejor_pct),
                ("media", resumen.media_m, contra_cw.brecha_media_pct, contra_ortools.brecha_media_pct),
                ("mediana", resumen.mediana_m, contra_cw.brecha_mediana_pct, contra_ortools.brecha_mediana_pct),
            ):
                self.stdout.write(
                    f"{nombre} {etiqueta}: {distancia / 1000:.3f} km, brecha {brecha_cw:.2f} % frente a Clarke-Wright "
                    f"y {brecha_ortools:.2f} % frente a OR-Tools"
                )
            for etiqueta, distancia in (
                ("peor", resumen.peor_m), ("desviación estándar", resumen.desviacion_m), ("IQR (Q3 − Q1)", resumen.iqr_m),
            ):
                self.stdout.write(f"{nombre} {etiqueta}: {distancia / 1000:.3f} km")
            self.stdout.write(f"{nombre} tiempo medio: {resumen.media_s:.2f} s")
        for referencia in referencias:
            prueba, nombre = contrastar(comparacion.aco, referencia.distancia_m).wilcoxon, referencia.algoritmo
            if prueba is None:
                self.stdout.write(f"Wilcoxon: no aplica, todas las corridas de ACO igualan a {nombre}")
                continue
            p = f"p = {prueba.p:.4g}"
            self.stdout.write(f"Wilcoxon de una muestra (ACO < {nombre}, α = 0,05): estadístico = {prueba.estadistico}, {p}")
            self.stdout.write(
                f"ACO es significativamente menor que {nombre} ({p})" if prueba.significativa
                else f"ACO no es significativamente menor que {nombre} ({p})"
            )
        prueba = mann_whitney(comparacion.aco, comparacion.gwo)
        encabezado = "Mann-Whitney U bilateral (ACO frente a GWO, α = 0,05): "
        if prueba is None:
            self.stdout.write(f"{encabezado}no aplica, todas las corridas tienen la misma distancia")
        else:
            p = f"p = {prueba.p:.4g}"
            self.stdout.write(f"{encabezado}U = {prueba.estadistico}, {p}")
            self.stdout.write(
                f"ACO y GWO difieren significativamente ({p})" if prueba.significativa
                else f"no hay diferencia significativa entre ACO y GWO ({p})"
            )
            self.stdout.write(
                "A12 de Vargha-Delaney: probabilidad de que una corrida de ACO sea más corta que una de GWO "
                "(los empates cuentan la mitad)"
            )
            self.stdout.write(f"A12 = {prueba.a12:.3f}")
        if ruta_csv is not None:
            ruta_csv.parent.mkdir(parents=True, exist_ok=True)
            with ruta_csv.open("w", encoding="utf-8", newline="") as archivo:
                escritor = csv.writer(archivo, lineterminator="\n")
                escritor.writerow(("algoritmo", "semilla", "distancia_km", "rutas", "dias", "factible", "segundos"))
                escritor.writerows(filas)
