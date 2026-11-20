"""Adaptador del repositorio de comparaciones de algoritmos sobre las funciones almacenadas de PostgreSQL."""
import json
from datetime import datetime

from django.db import connections

from ruteo.aplicacion.comparar_algoritmos import NOMBRES
from ruteo.aplicacion.puertos import (
    Comparacion, Parada, RepositorioComparaciones, Resultado, ResumenComparacion, RutaProgramada,
)
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.modelo import Escenario, Escuela, Punto

CLAVES = {nombre: clave for clave, nombre in NOMBRES.items()}


class RepositorioComparacionesPostgres(RepositorioComparaciones):
    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a usar."""
        self._alias = alias

    def guardar(self, comparacion: Comparacion) -> int:
        """Invoca fn_guardar_comparacion_algoritmos_velocidad con el escenario, su horario de visita, su velocidad segura y su margen, el depósito, ACO y cada corrida con sus rutas y salidas en JSON y devuelve su id."""
        escenario, aco, deposito = comparacion.escenario, comparacion.parametros, comparacion.deposito
        documento = {
            "instituciones": comparacion.instituciones,
            "vehiculos": escenario.vehiculos,
            "capacidad_camion": escenario.capacidad_camion,
            "dias_habiles": escenario.dias_habiles,
            "hora_inicio_visita_s": escenario.hora_inicio_visita_s,
            "hora_fin_visita_s": escenario.hora_limite_servicio_s,
            "velocidad_segura_kmh": escenario.velocidad_segura_kmh,
            "margen_contratiempos_pct": escenario.margen_contratiempos_pct,
            "deposito_latitud": deposito.latitud,
            "deposito_longitud": deposito.longitud,
            "hormigas": aco.hormigas, "iteraciones": aco.iteraciones, "alfa": aco.alfa, "beta": aco.beta, "rho": aco.rho,
            "p_mejor": aco.p_mejor,
            "corridas": [
                {
                    "algoritmo": CLAVES[r.algoritmo], "semilla": r.semilla, "distancia_m": r.distancia_m, "rutas": r.rutas,
                    "dias": r.dias, "factible": r.factible, "segundos": r.duracion_s, "ventana_pct": r.ventana_pct,
                    "programadas": [
                        {
                            "numero": ruta.numero, "dia": ruta.dia, "vehiculo": ruta.vehiculo, "distancia_m": ruta.distancia_m,
                            "salida_s": ruta.salida_s,
                            "paradas": [
                                {"amie": p.escuela.amie, "fin_servicio_s": p.fin_servicio_s, "kits": p.kits} for p in ruta.paradas
                            ],
                        }
                        for ruta in r.rutas_programadas
                    ],
                }
                for r in (comparacion.clarke_wright, *comparacion.aco, *comparacion.gwo, comparacion.ortools)
            ],
        }
        with connections[self._alias].cursor() as cursor:
            cursor.execute("SELECT fn_guardar_comparacion_algoritmos_velocidad(%s::jsonb)", [json.dumps(documento)])
            return cursor.fetchone()[0]

    def listar(self) -> tuple[ResumenComparacion, ...]:
        """Lee con fn_listar_comparaciones_algoritmos cada comparación, de la más nueva a la más vieja, con sus corridas por algoritmo."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute("SELECT * FROM fn_listar_comparaciones_algoritmos()")
            filas = cursor.fetchall()
        return tuple(
            ResumenComparacion(
                identificador, creada, corridas, instituciones, Escenario(vehiculos, dias, capacidad), ParametrosAco(*aco),
            )
            for identificador, creada, instituciones, vehiculos, capacidad, dias, *aco, corridas in filas
        )

    def obtener(self, identificador: int) -> Comparacion | None:
        """Lee con fn_obtener_comparacion_algoritmos_velocidad la comparación con su horario, velocidad segura y margen, sus corridas por algoritmo y semilla y sus rutas guardadas con su salida (sin horario, velocidad ni salidas en las anteriores), o None si no existe."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute("SELECT fn_obtener_comparacion_algoritmos_velocidad(%s)", [identificador])
            fila = cursor.fetchone()[0]
        if fila is None:
            return None
        d = json.loads(fila)
        corridas: dict[str, list[Resultado]] = {clave: [] for clave in NOMBRES}
        for c in d["corridas"]:
            corridas[c["algoritmo"]].append(Resultado(
                NOMBRES[c["algoritmo"]], c["semilla"], c["distancia_m"], c["rutas"], c["dias"], c["factible"], c["segundos"],
                c["ventana_pct"], tuple(
                    RutaProgramada(
                        r["numero"], r["dia"], r["vehiculo"], r["distancia_m"],
                        tuple(
                            Parada(Escuela(p["amie"], p["nombre"], Punto(p["latitud"], p["longitud"])), p["fin_servicio_s"], p["kits"])
                            for p in r["paradas"]
                        ),
                        r["carga"], r["salida_s"],
                    )
                    for r in c["programadas"]
                ),
            ))
        con_horario = d["hora_inicio_visita_s"] is not None
        horario = {"hora_inicio_visita_s": d["hora_inicio_visita_s"], "hora_limite_servicio_s": d["hora_fin_visita_s"]} if con_horario else {}
        con_velocidad = d["velocidad_segura_kmh"] is not None
        velocidad = {campo: d[campo] for campo in ("velocidad_segura_kmh", "margen_contratiempos_pct")} if con_velocidad else {}
        return Comparacion(
            corridas["clarke_wright"][0], tuple(corridas["aco"]), tuple(corridas["gwo"]), corridas["ortools"][0],
            Escenario(d["vehiculos"], d["dias_habiles"], d["capacidad_camion"], **horario, **velocidad),
            Punto(d["deposito_latitud"], d["deposito_longitud"]), d["instituciones"],
            ParametrosAco(d["hormigas"], d["iteraciones"], d["alfa"], d["beta"], d["rho"], d["p_mejor"]),
            d["id"], datetime.fromisoformat(d["creada_en"]), con_horario, con_velocidad,
        )
