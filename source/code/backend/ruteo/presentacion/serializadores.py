"""Traducción entre JSON y los objetos del motor de ruteo."""
import re
from collections.abc import Sequence

from rest_framework import serializers

from ruteo.aplicacion.puertos import CorredorVial, Ejecucion, EscuelasSinAcceso, RutaProgramada
from ruteo.aplicacion.vias import EstadoVias
from ruteo.dominio.bodegas import Bodega, Verificacion
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import Configuracion


class SerializadorPeticion(serializers.Serializer):
    bodega = serializers.IntegerField(required=False)


class SerializadorDiasHabiles(serializers.Serializer):
    dias_habiles = serializers.IntegerField()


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


def hora(segundos: int) -> str:
    """Convierte segundos desde las 00:00 en HH:MM."""
    return f"{segundos // 3600:02d}:{segundos % 3600 // 60:02d}"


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
    """Convierte la configuración vigente en JSON con los días hábiles, los parámetros de ACO con su semilla y la comparación de origen."""
    return {
        "dias_habiles": configuracion.dias_habiles,
        "aco": serializar_aco(configuracion.aco),
        "comparacion": configuracion.comparacion,
    }


def serializar_aco(aco: ParametrosAco) -> dict:
    """Convierte los parámetros de ACO en JSON con hormigas, iteraciones, alfa, beta, rho, p_mejor y semilla."""
    return {
        "hormigas": aco.hormigas, "iteraciones": aco.iteraciones, "alfa": aco.alfa, "beta": aco.beta, "rho": aco.rho,
        "p_mejor": aco.p_mejor, "semilla": aco.semilla,
    }


def serializar_rutas(rutas: Sequence[RutaProgramada]) -> list[dict]:
    """Convierte las rutas en JSON con número, día, vehículo, kilómetros, carga y paradas con coordenadas, fin de servicio HH:MM y kits."""
    return [
        {
            "numero": ruta.numero,
            "dia": ruta.dia,
            "vehiculo": ruta.vehiculo,
            "distancia_km": round(ruta.distancia_m / 1000, 3),
            "carga": ruta.carga,
            "paradas": [
                {
                    "amie": parada.escuela.amie,
                    "nombre": parada.escuela.nombre,
                    "latitud": parada.escuela.ubicacion.latitud,
                    "longitud": parada.escuela.ubicacion.longitud,
                    "fin_servicio": hora(parada.fin_servicio_s),
                    "kits": parada.kits,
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
    """Convierte el corredor en JSON con sus estados, la fecha ISO de la consulta y su geometría [[lat, lon], ...]."""
    return {
        "id": corredor.id_ecu911,
        "descripcion": corredor.descripcion,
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


def serializar_ejecucion(ejecucion: Ejecucion) -> dict:
    """Convierte la ejecución en JSON con su id, kilómetros, horas HH:MM, cada ruta con su día, vehículo, carga y kits por parada, los pendientes por AMIE, el estado de vías, la bodega y la flota usados; con flota la capacidad del camión es null."""
    escenario, parametros = ejecucion.escenario, ejecucion.parametros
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
        },
        "rutas": serializar_rutas(ejecucion.rutas),
        "pendientes": [
            {"amie": p.escuela.amie, "nombre": p.escuela.nombre, "kits_pendientes": p.kits_pendientes}
            for p in sorted(ejecucion.pendientes, key=lambda p: p.escuela.amie)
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
    }
