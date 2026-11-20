"""Traducción entre JSON y los objetos del motor de ruteo."""
import re
from collections.abc import Sequence

from rest_framework import serializers

from ruteo.aplicacion.puertos import CorredorVial, Ejecucion, EscuelasSinAcceso, RutaProgramada
from ruteo.aplicacion.vias import EstadoVias
from ruteo.dominio.bodegas import Bodega, Verificacion
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.ciclo import KITS_INVALIDOS, ResumenCiclo
from ruteo.dominio.configuracion import MARGEN_INVALIDO, VELOCIDAD_INVALIDA, Configuracion
from ruteo.dominio.modelo import Escenario


class SerializadorPeticion(serializers.Serializer):
    bodega = serializers.IntegerField(required=False)


class SerializadorEntrega(serializers.Serializer):
    kits = serializers.IntegerField(
        min_value=0, error_messages=dict.fromkeys(("invalid", "null", "required", "min_value", "max_string_length"), KITS_INVALIDOS),
    )


class SerializadorPunto(serializers.Serializer):
    latitud = serializers.FloatField(min_value=-90, max_value=90)
    longitud = serializers.FloatField(min_value=-180, max_value=180)


class HoraEstricta(serializers.TimeField):
    def to_internal_value(self, valor):
        """Acepta solo HH:MM con dos dígitos de hora y dos de minutos; si no, 400 con el mensaje de formato de DRF."""
        if not isinstance(valor, str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}", valor):
            self.fail("invalid", format="hh:mm")
        return super().to_internal_value(valor)


class SerializadorBodega(SerializadorPunto):
    nombre = serializers.CharField(max_length=80)
    hora_salida = HoraEstricta(input_formats=["%H:%M"])


FORMATO_HORA = {"invalid": "Usa el formato HH:MM.", "null": "Usa el formato HH:MM."}


class SerializadorConfiguracion(serializers.Serializer):
    dias_habiles = serializers.IntegerField(required=False)
    hora_inicio_visita = HoraEstricta(input_formats=["%H:%M"], required=False, error_messages=FORMATO_HORA)
    hora_fin_visita = HoraEstricta(input_formats=["%H:%M"], required=False, error_messages=FORMATO_HORA)
    velocidad_segura_kmh = serializers.IntegerField(required=False, error_messages=dict.fromkeys(("invalid", "null"), VELOCIDAD_INVALIDA))
    margen_contratiempos_pct = serializers.IntegerField(required=False, error_messages=dict.fromkeys(("invalid", "null"), MARGEN_INVALIDO))

    def validate(self, datos: dict) -> dict:
        """Exige al menos un campo; sin ninguno responde, como antes, el 400 de campo requerido en dias_habiles."""
        if not datos:
            raise serializers.ValidationError({"dias_habiles": [self.fields["dias_habiles"].error_messages["required"]]})
        return datos


def segundos(valor) -> int | None:
    """Convierte una hora (datetime.time) en segundos desde las 00:00, o None si no hay."""
    return None if valor is None else valor.hour * 3600 + valor.minute * 60


def hora(segundos: int | None) -> str | None:
    """Convierte segundos desde las 00:00 en HH:MM, o None si no hay."""
    return None if segundos is None else f"{segundos // 3600:02d}:{segundos % 3600 // 60:02d}"


def serializar_bodega(bodega: Bodega | None, con_principal: bool = True) -> dict | None:
    """Convierte la bodega en JSON con id, nombre, coordenadas, hora HH:MM y, si se pide, la marca de principal."""
    if bodega is None:
        return None
    datos = {
        "id": bodega.id, "nombre": bodega.nombre, "latitud": bodega.ubicacion.latitud,
        "longitud": bodega.ubicacion.longitud, "hora_salida": hora(bodega.hora_salida_s),
    }
    return datos | {"principal": bodega.principal} if con_principal else datos


def serializar_configuracion(configuracion: Configuracion) -> dict:
    """Convierte la configuración vigente en JSON con los días hábiles, los parámetros de ACO con su semilla, la comparación de origen, el horario de visita HH:MM, la velocidad segura y el margen de contratiempos."""
    return {
        "dias_habiles": configuracion.dias_habiles,
        "aco": serializar_aco(configuracion.aco),
        "comparacion": configuracion.comparacion,
        "hora_inicio_visita": hora(configuracion.hora_inicio_visita_s),
        "hora_fin_visita": hora(configuracion.hora_fin_visita_s),
        "velocidad_segura_kmh": configuracion.velocidad_segura_kmh,
        "margen_contratiempos_pct": configuracion.margen_contratiempos_pct,
    }


def serializar_velocidad_segura(escenario: Escenario, vigente: bool) -> dict:
    """Velocidad segura en km/h y margen de contratiempos en % del escenario, o null en ambos si se guardó antes de que existieran."""
    return {
        "velocidad_segura_kmh": escenario.velocidad_segura_kmh if vigente else None,
        "margen_contratiempos_pct": escenario.margen_contratiempos_pct if vigente else None,
    }


def serializar_aco(aco: ParametrosAco) -> dict:
    """Convierte los parámetros de ACO en JSON con hormigas, iteraciones, alfa, beta, rho, p_mejor y semilla."""
    return {
        "hormigas": aco.hormigas, "iteraciones": aco.iteraciones, "alfa": aco.alfa, "beta": aco.beta, "rho": aco.rho,
        "p_mejor": aco.p_mejor, "semilla": aco.semilla,
    }


def serializar_rutas(rutas: Sequence[RutaProgramada], con_entregas: bool = False) -> list[dict]:
    """Convierte las rutas en JSON con número, día, vehículo, kilómetros, carga, salida HH:MM (null en las guardadas antes) y paradas con coordenadas, fin de servicio HH:MM, kits y, si se pide, los kits entregados (null sin registro)."""
    return [
        {
            "numero": ruta.numero,
            "dia": ruta.dia,
            "vehiculo": ruta.vehiculo,
            "distancia_km": round(ruta.distancia_m / 1000, 3),
            "carga": ruta.carga,
            "salida": hora(ruta.salida_s),
            "paradas": [
                {
                    "amie": parada.escuela.amie,
                    "nombre": parada.escuela.nombre,
                    "latitud": parada.escuela.ubicacion.latitud,
                    "longitud": parada.escuela.ubicacion.longitud,
                    "fin_servicio": hora(parada.fin_servicio_s),
                    "kits": parada.kits,
                    **({"entregados": parada.entregados} if con_entregas else {}),
                }
                for parada in ruta.paradas
            ],
        }
        for ruta in rutas
    ]


def serializar_verificacion(verificacion: Verificacion) -> dict:
    """Convierte la verificación de un punto en JSON con la distancia a la red redondeada a decímetros."""
    return {
        "dentro_imbabura": verificacion.dentro_imbabura,
        "distancia_red_m": round(verificacion.distancia_red_m, 1),
        "conectada": verificacion.conectada,
    }


def serializar_corredor(corredor: CorredorVial) -> dict:
    """Convierte el corredor en JSON con su provincia, sus estados, la fecha ISO de la consulta y su geometría [[lat, lon], ...]."""
    return {
        "id": corredor.id_ecu911,
        "descripcion": corredor.descripcion,
        "provincia": corredor.provincia,
        "estado_oficial": corredor.estado_oficial,
        "estado_forzado": corredor.estado_forzado,
        "estado_efectivo": corredor.estado_efectivo,
        "observaciones": corredor.observaciones,
        "consultado_en": corredor.consultado_en and corredor.consultado_en.isoformat(),
        "geometria": [list(c) for c in corredor.geometria],
    }


def serializar_estado_vias(estado: EstadoVias) -> dict:
    """Convierte el estado de vías en JSON con su vigencia, aviso, antigüedad y corredores."""
    return {
        "actualizado": estado.actualizado,
        "aviso": estado.aviso,
        "antiguedad_s": estado.antiguedad_s,
        "corredores": [serializar_corredor(c) for c in estado.corredores],
    }


def serializar_sin_acceso(error: EscuelasSinAcceso) -> dict:
    """Convierte el error en JSON con su detalle, las escuelas sin acceso y los corredores cerrados."""
    return {
        "detalle": str(error),
        "escuelas_sin_acceso": [{"amie": e.amie, "nombre": e.nombre} for e in error.escuelas],
        "corredores_cerrados": [{"id": c.id_ecu911, "descripcion": c.descripcion} for c in error.corredores_cerrados],
    }


def serializar_ciclo(resumen: ResumenCiclo) -> dict:
    """Convierte el resumen del ciclo en JSON con su id, número, inicio ISO, los totales de kits y escuelas y el avance de cada escuela por AMIE."""
    return {
        "id": resumen.ciclo.id,
        "numero": resumen.ciclo.numero,
        "iniciado_en": resumen.ciclo.iniciado_en.isoformat(),
        "kits_total": resumen.kits_total,
        "kits_entregados": resumen.kits_entregados,
        "escuelas_total": len(resumen.escuelas),
        "escuelas_completas": resumen.escuelas_completas,
        "escuelas": [
            {
                "amie": a.escuela.amie, "nombre": a.escuela.nombre, "demanda": a.escuela.demanda, "entregados": a.entregados,
                "faltan": a.faltan, "completa": a.completa,
            }
            for a in resumen.escuelas
        ],
    }


def serializar_ejecucion(ejecucion: Ejecucion) -> dict:
    """Convierte la ejecución en JSON con su id, su ciclo de entregas (null si no tiene), kilómetros, horas HH:MM, el horario de visita, la velocidad segura y el margen (null en las anteriores), cada ruta con su día, vehículo, carga, salida y kits por parada, los pendientes y las pospuestas (con sus kits y corredores cerrados) por AMIE, el estado de vías, la bodega y la flota usados; con flota la capacidad del camión es null."""
    escenario, parametros, horario = ejecucion.escenario, ejecucion.parametros, ejecucion.con_horario
    return {
        "id": ejecucion.id,
        "factible": ejecucion.factible,
        "incumplimientos": list(ejecucion.incumplimientos),
        "distancia_total_km": round(ejecucion.distancia_total_m / 1000, 3),
        "duracion_s": round(ejecucion.duracion_s, 2),
        "parametros": {
            "vehiculos": escenario.vehiculos,
            "dias_habiles": escenario.dias_habiles,
            "capacidad_camion": escenario.capacidad_camion if ejecucion.con_capacidad and not ejecucion.flota else None,
            "hormigas": parametros.hormigas,
            "iteraciones": parametros.iteraciones,
            "semilla": parametros.semilla,
            "hora_inicio_visita": hora(escenario.hora_inicio_visita_s) if horario else None,
            "hora_fin_visita": hora(escenario.hora_limite_servicio_s) if horario else None,
            **serializar_velocidad_segura(escenario, ejecucion.con_velocidad_segura),
        },
        "rutas": serializar_rutas(ejecucion.rutas, con_entregas=True),
        "pendientes": [
            {"amie": p.escuela.amie, "nombre": p.escuela.nombre, "kits_pendientes": p.kits_pendientes}
            for p in sorted(ejecucion.pendientes, key=lambda p: p.escuela.amie)
        ],
        "pospuestas": [
            {
                "amie": p.escuela.amie, "nombre": p.escuela.nombre, "kits": p.kits,
                "corredores": [{"id": c.id_ecu911, "descripcion": c.descripcion} for c in p.corredores],
            }
            for p in sorted(ejecucion.pospuestas, key=lambda p: p.escuela.amie)
        ],
        "version_velocidades": ejecucion.version_velocidades,
        "vias": [{"id": v.id_ecu911, "descripcion": v.descripcion, "estado": v.estado} for v in ejecucion.vias],
        "bodega": serializar_bodega(ejecucion.bodega, con_principal=False),
        "flota": [
            {
                "numero": v.numero, "nombre": v.nombre, "tipo": v.tipo, "placa": v.placa, "conductor": v.conductor,
                "capacidad_kits": v.capacidad_kits,
            }
            for v in ejecucion.flota
        ],
        "ciclo": ejecucion.ciclo_id,
    }
