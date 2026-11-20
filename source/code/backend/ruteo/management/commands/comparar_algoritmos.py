"""Comando que compara Clarke-Wright, ACO, GWO y OR-Tools sobre la misma matriz, con estadísticas y pruebas no paramétricas, y opcionalmente la guarda."""
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from ruteo.aplicacion.comparar_algoritmos import contrastar, friedman, mann_whitney, resumir
from ruteo.aplicacion.ejecutar_ruteo import SinEscuelasRegistradas
from ruteo.aplicacion.puertos import ErrorFuenteMatriz, ErrorResolvedorReferencia
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import ConfiguracionInvalida, escenario_vigente, validar_aco
from ruteo.infraestructura.fabrica import construir_comparar_algoritmos, construir_gestionar_configuracion
from ruteo.presentacion.serializadores_comparaciones import escribir_csv

FILA = "{:<14}{:>7}{:>16}{:>7}{:>6}  {:<8}{:>10}{:>13}"
OPCIONES_ACO = (("hormigas", int), ("iteraciones", int), ("alfa", float), ("beta", float), ("rho", float), ("p_mejor", float))


class Command(BaseCommand):
    help = (
        "Compara Clarke-Wright + 2-opt y OR-Tools (una vez) con ACO y GWO en varias semillas sobre la misma instancia, "
        "con los días hábiles, el horario de visita, la velocidad segura y el margen de contratiempos de la configuración vigente; "
        "con --guardar la guarda para la pantalla de comparación."
    )

    def add_arguments(self, parser) -> None:
        """Declara las semillas o el número de corridas (por defecto semillas 0 a 4), el CSV, --guardar y los parámetros de ACO."""
        parser.add_argument("--semillas", nargs="+", type=int, help="Semillas de ACO y GWO (por defecto 0 a 4)")
        parser.add_argument("--corridas", type=int, help="Corre ACO y GWO con las semillas 0 a N − 1")
        parser.add_argument("--csv", dest="ruta_csv", type=Path, help="Archivo CSV con una fila por corrida")
        parser.add_argument("--guardar", action="store_true", help="Guarda la comparación en PostgreSQL")
        for nombre, tipo in OPCIONES_ACO:
            parser.add_argument(
                f"--{nombre.replace('_', '-')}", dest=nombre, type=tipo,
                help=f"{nombre} de ACO (por defecto {getattr(ParametrosAco(), nombre)})",
            )

    def handle(
        self, *args, semillas: list[int] | None, corridas: int | None, ruta_csv: Path | None, guardar: bool, **opciones,
    ) -> None:
        """Corre la comparación, imprime la tabla con la ventana, los resúmenes, Wilcoxon, Mann-Whitney, A12 y Friedman, opcionalmente el CSV y, con --guardar, el id guardado."""
        if corridas is not None and semillas is not None:
            raise CommandError("usa --corridas o --semillas, no ambas")
        if corridas is not None and corridas < 1:
            raise CommandError("--corridas debe ser al menos 1")
        if semillas is not None and len(set(semillas)) != len(semillas):
            raise CommandError("--semillas no puede repetir semillas")
        parametros = ParametrosAco(**{nombre: opciones[nombre] for nombre, _ in OPCIONES_ACO if opciones[nombre] is not None})
        try:
            validar_aco(parametros)
        except ConfiguracionInvalida as error:
            raise CommandError(str(error)) from error
        escenario = escenario_vigente(construir_gestionar_configuracion().obtener())
        try:
            comparacion = construir_comparar_algoritmos().ejecutar(
                semillas or list(range(corridas or 5)), escenario, parametros, guardar=guardar,
            )
        except (SinEscuelasRegistradas, ErrorFuenteMatriz, ErrorResolvedorReferencia) as error:
            raise CommandError(str(error)) from error
        self.stdout.write(FILA.format("Algoritmo", "Semilla", "Distancia (km)", "Rutas", "Días", "Factible", "Segundos", "Ventana (%)"))
        for r in (comparacion.clarke_wright, *comparacion.aco, *comparacion.gwo, comparacion.ortools):
            self.stdout.write(FILA.format(
                r.algoritmo, "-" if r.semilla is None else r.semilla, f"{r.distancia_m / 1000:.3f}", r.rutas, r.dias,
                "sí" if r.factible else "no", f"{r.duracion_s:.2f}", f"{r.ventana_pct:.2f}",
            ))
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
        prueba = friedman(comparacion)
        if prueba is None:
            self.stdout.write("Friedman: no aplica, hacen falta al menos 2 semillas y alguna diferencia entre las distancias")
        else:
            p = f"p = {prueba.p:.4g}"
            self.stdout.write(f"Friedman de los 4 algoritmos pareados por semilla (α = 0,05): χ² = {prueba.estadistico:.3f}, {p}")
            self.stdout.write(
                f"los 4 algoritmos difieren significativamente ({p})" if prueba.significativa
                else f"no hay diferencia significativa entre los 4 algoritmos ({p})"
            )
        if ruta_csv is not None:
            ruta_csv.parent.mkdir(parents=True, exist_ok=True)
            with ruta_csv.open("w", encoding="utf-8", newline="") as archivo:
                escribir_csv(comparacion, archivo)
        if comparacion.id is not None:
            self.stdout.write(f"Comparación guardada con id {comparacion.id}.")
