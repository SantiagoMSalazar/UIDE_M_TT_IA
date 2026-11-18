"""Adaptador del repositorio de ejecuciones sobre las funciones almacenadas de PostgreSQL."""
import json

from django.db import connections

from ruteo.aplicacion.puertos import Ejecucion, Parada, RepositorioEjecuciones, RutaProgramada, ViaEjecucion
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.modelo import Escenario, Escuela, Punto


class RepositorioEjecucionesPostgres(RepositorioEjecuciones):
    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a usar."""
        self._alias = alias

    def guardar(self, ejecucion: Ejecucion) -> int:
        """Invoca fn_guardar_ejecucion_ruteo_vias con la ejecución y el estado de vías usado en JSON y devuelve su id."""
        escenario, parametros = ejecucion.escenario, ejecucion.parametros
        documento = {
            "vehiculos": escenario.vehiculos,
            "dias_habiles": escenario.dias_habiles,
            "max_escuelas_por_ruta": escenario.max_escuelas_por_ruta,
            "hormigas": parametros.hormigas,
            "iteraciones": parametros.iteraciones,
            "semilla": parametros.semilla,
            "distancia_total_m": ejecucion.distancia_total_m,
            "factible": ejecucion.factible,
            "duracion_s": ejecucion.duracion_s,
            "incumplimientos": list(ejecucion.incumplimientos),
            "rutas": [
                {
                    "numero": ruta.numero,
                    "dia": ruta.dia,
                    "vehiculo": ruta.vehiculo,
                    "distancia_m": ruta.distancia_m,
                    "paradas": [{"amie": p.escuela.amie, "fin_servicio_s": p.fin_servicio_s} for p in ruta.paradas],
                }
                for ruta in ejecucion.rutas
            ],
            "version_velocidades": ejecucion.version_velocidades,
            "vias": [{"id": via.id_ecu911, "estado": via.estado} for via in ejecucion.vias],
        }
        with connections[self._alias].cursor() as cursor:
            cursor.execute("SELECT fn_guardar_ejecucion_ruteo_vias(%s::jsonb)", [json.dumps(documento)])
            return cursor.fetchone()[0]

    def obtener(self, identificador: int) -> Ejecucion | None:
        """Lee la ejecución y su estado de vías con fn_obtener_ejecucion_ruteo_vias o devuelve None si no existe."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute("SELECT fn_obtener_ejecucion_ruteo_vias(%s)", [identificador])
            fila = cursor.fetchone()[0]
        if fila is None:
            return None
        d = json.loads(fila)
        rutas = tuple(
            RutaProgramada(
                r["numero"], r["dia"], r["vehiculo"], r["distancia_m"],
                tuple(
                    Parada(Escuela(p["amie"], p["nombre"], Punto(p["latitud"], p["longitud"])), p["fin_servicio_s"])
                    for p in r["paradas"]
                ),
            )
            for r in d["rutas"]
        )
        return Ejecucion(
            Escenario(d["vehiculos"], d["dias_habiles"], d["max_escuelas_por_ruta"]),
            ParametrosAco(hormigas=d["hormigas"], iteraciones=d["iteraciones"], semilla=d["semilla"]),
            d["factible"], d["distancia_total_m"], d["duracion_s"], tuple(d["incumplimientos"]), rutas, d["id"],
            tuple(ViaEjecucion(v["id"], v["descripcion"], v["estado"]) for v in d["vias"]), d["version_velocidades"],
        )
