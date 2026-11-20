"""Adaptador del repositorio de ejecuciones sobre las funciones almacenadas de PostgreSQL."""
import json
from dataclasses import replace

from django.db import connections

from ruteo.aplicacion.puertos import (
    Ejecucion, Parada, Pospuesta, RepositorioEjecuciones, RutaProgramada, VehiculoEjecucion, ViaEjecucion,
)
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.bodegas import Bodega
from ruteo.dominio.entregas import Pendiente
from ruteo.dominio.modelo import Escenario, Escuela, Punto


class RepositorioEjecucionesPostgres(RepositorioEjecuciones):
    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a usar."""
        self._alias = alias

    def guardar(self, ejecucion: Ejecucion) -> int:
        """Invoca fn_guardar_ejecucion_ruteo_ciclo con la ejecución, su ciclo de entregas, la capacidad, los kits, los pendientes, las pospuestas con sus corredores, el estado de vías, el dueño, la bodega, la flota, el horario de visita, la velocidad segura con su margen y la salida de cada ruta en JSON y devuelve su id."""
        escenario, parametros, bodega = ejecucion.escenario, ejecucion.parametros, ejecucion.bodega
        documento = {
            "vehiculos": escenario.vehiculos,
            "dias_habiles": escenario.dias_habiles,
            "capacidad_camion": escenario.capacidad_camion,
            "hora_inicio_visita_s": escenario.hora_inicio_visita_s,
            "hora_fin_visita_s": escenario.hora_limite_servicio_s,
            "velocidad_segura_kmh": escenario.velocidad_segura_kmh,
            "margen_contratiempos_pct": escenario.margen_contratiempos_pct,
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
                    "salida_s": ruta.salida_s,
                    "paradas": [
                        {"amie": p.escuela.amie, "fin_servicio_s": p.fin_servicio_s, "kits": p.kits} for p in ruta.paradas
                    ],
                }
                for ruta in ejecucion.rutas
            ],
            "pendientes": [{"amie": p.escuela.amie, "kits_pendientes": p.kits_pendientes} for p in ejecucion.pendientes],
            "pospuestas": [
                {"amie": p.escuela.amie, "kits": p.kits, "corredores": [c.id_ecu911 for c in p.corredores]}
                for p in ejecucion.pospuestas
            ],
            "ciclo_id": ejecucion.ciclo_id,
            "version_velocidades": ejecucion.version_velocidades,
            "vias": [{"id": via.id_ecu911, "estado": via.estado} for via in ejecucion.vias],
            "usuario_id": ejecucion.usuario_id,
            "bodega": bodega and {
                "id": bodega.id, "nombre": bodega.nombre, "latitud": bodega.ubicacion.latitud,
                "longitud": bodega.ubicacion.longitud, "hora_salida_s": bodega.hora_salida_s,
            },
            "flota": [
                {
                    "numero": v.numero, "nombre": v.nombre, "tipo": v.tipo, "placa": v.placa, "conductor": v.conductor,
                    "capacidad_kits": v.capacidad_kits,
                }
                for v in ejecucion.flota
            ],
        }
        with connections[self._alias].cursor() as cursor:
            cursor.execute("SELECT fn_guardar_ejecucion_ruteo_ciclo(%s::jsonb)", [json.dumps(documento)])
            return cursor.fetchone()[0]

    def obtener(self, identificador: int) -> Ejecucion | None:
        """Lee la ejecución con su ciclo de entregas, los kits entregados de cada parada (None sin registro), su capacidad, carga, kits, pendientes, pospuestas, estado de vías, dueño, bodega, flota, horario, salidas, velocidad segura y margen con fn_obtener_ejecucion_ruteo_ciclo (sin capacidad, flota, horario, salidas, velocidad ni pospuestas en las anteriores) o devuelve None si no existe; con flota, el escenario lleva su capacidad por vehículo, con horario, su inicio y su fin, y con velocidad, la velocidad segura y el margen."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute("SELECT fn_obtener_ejecucion_ruteo_ciclo(%s)", [identificador])
            fila = cursor.fetchone()[0]
        if fila is None:
            return None
        d = json.loads(fila)
        entregas = {(e["numero"], e["orden"]): e["kits"] for e in d["entregas"]}
        rutas = tuple(
            RutaProgramada(
                r["numero"], r["dia"], r["vehiculo"], r["distancia_m"],
                tuple(
                    Parada(
                        Escuela(p["amie"], p["nombre"], Punto(p["latitud"], p["longitud"])), p["fin_servicio_s"], p["kits"],
                        entregas.get((r["numero"], orden)),
                    )
                    for orden, p in enumerate(r["paradas"], start=1)
                ),
                r["carga"], r["salida_s"],
            )
            for r in d["rutas"]
        )
        b = d["bodega"]
        bodega = b and Bodega(b["id"], b["nombre"], Punto(b["latitud"], b["longitud"]), b["hora_salida_s"])
        capacidad = d["capacidad_camion"]
        flota = tuple(VehiculoEjecucion(**v) for v in d["flota"])
        con_horario = d["hora_inicio_visita_s"] is not None
        horario = {"hora_inicio_visita_s": d["hora_inicio_visita_s"], "hora_limite_servicio_s": d["hora_fin_visita_s"]} if con_horario else {}
        con_velocidad = d["velocidad_segura_kmh"] is not None
        velocidad = {campo: d[campo] for campo in ("velocidad_segura_kmh", "margen_contratiempos_pct")} if con_velocidad else {}
        if flota:
            escenario = Escenario(len(flota), d["dias_habiles"], capacidades=tuple(v.capacidad_kits for v in flota), **horario, **velocidad)
        else:
            escenario = Escenario(
                d["vehiculos"], d["dias_habiles"], **({} if capacidad is None else {"capacidad_camion": capacidad}), **horario, **velocidad,
            )
        pendientes = tuple(
            Pendiente(Escuela(p["amie"], p["nombre"], Punto(p["latitud"], p["longitud"])), p["kits_pendientes"])
            for p in d["pendientes"]
        )
        pospuestas = tuple(
            Pospuesta(
                Escuela(p["amie"], p["nombre"], Punto(p["latitud"], p["longitud"])), p["kits"],
                tuple(ViaEjecucion(c["id"], c["descripcion"], c["estado"]) for c in p["corredores"]),
            )
            for p in d["pospuestas"]
        )
        return Ejecucion(
            escenario if bodega is None else replace(escenario, hora_salida_s=bodega.hora_salida_s),
            ParametrosAco(hormigas=d["hormigas"], iteraciones=d["iteraciones"], semilla=d["semilla"]),
            d["factible"], d["distancia_total_m"], d["duracion_s"], tuple(d["incumplimientos"]), rutas, d["id"],
            tuple(ViaEjecucion(v["id"], v["descripcion"], v["estado"]) for v in d["vias"]), d["version_velocidades"],
            d["usuario_id"], bodega, pendientes, capacidad is not None, flota, con_horario, con_velocidad, pospuestas, d["ciclo_id"],
        )
