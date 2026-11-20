"""Traducción de las comparaciones de algoritmos a JSON y a CSV."""
import csv
from typing import TextIO

from rest_framework import serializers

from ruteo.aplicacion.comparar_algoritmos import NOMBRES, contrastes_aco, friedman, mann_whitney, resumir_algoritmos
from ruteo.aplicacion.puertos import Comparacion, ResumenComparacion
from ruteo.presentacion.serializadores import hora, serializar_aco, serializar_rutas, serializar_velocidad_segura

COLUMNAS_CSV = ("algoritmo", "semilla", "distancia_km", "rutas", "dias", "factible", "segundos", "ventana_pct")
ALGORITMO_INVALIDO = "Elige aco, gwo, clarke_wright u ortools."


class SerializadorAlgoritmo(serializers.Serializer):
    algoritmo = serializers.ChoiceField(
        choices=list(NOMBRES),
        error_messages={key: ALGORITMO_INVALIDO for key in ("invalid_choice", "required", "blank", "null")},
    )


def escribir_csv(comparacion: Comparacion, archivo: TextIO) -> None:
    """Escribe una fila por corrida (Clarke-Wright, ACO y GWO por semilla, OR-Tools) con kilómetros, factibilidad sí/no, segundos y ventana."""
    escritor = csv.writer(archivo, lineterminator="\n")
    escritor.writerow(COLUMNAS_CSV)
    escritor.writerows(
        (
            r.algoritmo, r.semilla, f"{r.distancia_m / 1000:.3f}", r.rutas, r.dias, "sí" if r.factible else "no",
            f"{r.duracion_s:.2f}", f"{r.ventana_pct:.2f}",
        )
        for r in (comparacion.clarke_wright, *comparacion.aco, *comparacion.gwo, comparacion.ortools)
    )


def serializar_resumen(resumen: ResumenComparacion, publicada: int | None) -> dict:
    """Convierte el resumen en JSON con id, fecha ISO, corridas por algoritmo, escenario, ACO y si es la publicada."""
    escenario = resumen.escenario
    return {
        "id": resumen.id,
        "creada": resumen.creada.isoformat(),
        "corridas": resumen.corridas,
        "instituciones": resumen.instituciones,
        "vehiculos": escenario.vehiculos,
        "capacidad_camion": escenario.capacidad_camion,
        "dias_habiles": escenario.dias_habiles,
        "aco": serializar_aco(resumen.parametros),
        "publicada": resumen.id == publicada,
    }


def serializar_comparacion(comparacion: Comparacion, publicada: int | None) -> dict:
    """Convierte la comparación en JSON: su resumen, el horario de visita HH:MM, la velocidad segura y el margen (null en las guardadas antes), el depósito, cada algoritmo por distancia media con corridas y rutas de su mejor corrida, y Friedman, Wilcoxon y Mann-Whitney."""
    resumen = ResumenComparacion(
        comparacion.id, comparacion.creada, len(comparacion.aco), comparacion.instituciones, comparacion.escenario,
        comparacion.parametros,
    )
    prueba_friedman, prueba_mann_whitney = friedman(comparacion), mann_whitney(comparacion.aco, comparacion.gwo)
    escenario, horario = comparacion.escenario, comparacion.con_horario
    return serializar_resumen(resumen, publicada) | {
        "hora_inicio_visita": hora(escenario.hora_inicio_visita_s) if horario else None,
        "hora_fin_visita": hora(escenario.hora_limite_servicio_s) if horario else None,
        **serializar_velocidad_segura(escenario, comparacion.con_velocidad_segura),
        "deposito": {"latitud": comparacion.deposito.latitud, "longitud": comparacion.deposito.longitud},
        "algoritmos": [
            {
                "algoritmo": a.clave,
                "nombre": a.nombre,
                "distancia_media_km": round(a.media_m / 1000, 3),
                "desviacion_km": None if a.desviacion_m is None else round(a.desviacion_m / 1000, 3),
                "mejor_km": round(a.mejor_m / 1000, 3),
                "peor_km": round(a.peor_m / 1000, 3),
                "ventana_pct": round(a.ventana_pct, 2),
                "computo_s": round(a.computo_s, 2),
                "brecha_pct": round(a.brecha_pct, 2),
                "mejor": a.mejor,
                "corridas": [
                    {
                        "semilla": r.semilla, "distancia_km": round(r.distancia_m / 1000, 3), "ventana_pct": round(r.ventana_pct, 2),
                        "segundos": round(r.duracion_s, 2), "factible": r.factible,
                    }
                    for r in a.corridas
                ],
                "rutas": serializar_rutas(a.rutas),
            }
            for a in resumir_algoritmos(comparacion)
        ],
        "estadistica": {
            "friedman": prueba_friedman and {"chi2": prueba_friedman.estadistico, "p": prueba_friedman.p},
            "wilcoxon": [{"contra": w.contra, "p": w.p, "mejor": w.mejor} for w in contrastes_aco(comparacion)],
            "mann_whitney": prueba_mann_whitney and {
                "u": prueba_mann_whitney.estadistico, "p": prueba_mann_whitney.p, "a12": prueba_mann_whitney.a12,
            },
        },
    }
