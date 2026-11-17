"""Traducción entre JSON y los objetos del motor de ruteo."""
from rest_framework import serializers

from ruteo.aplicacion.puertos import Ejecucion
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.modelo import Escenario

ESCENARIO, ACO = Escenario(), ParametrosAco()


class SerializadorPeticion(serializers.Serializer):
    vehiculos = serializers.IntegerField(min_value=1, default=ESCENARIO.vehiculos)
    dias_habiles = serializers.IntegerField(min_value=1, default=ESCENARIO.dias_habiles)
    max_escuelas_por_ruta = serializers.IntegerField(min_value=1, default=ESCENARIO.max_escuelas_por_ruta)
    hormigas = serializers.IntegerField(min_value=1, max_value=100, default=ACO.hormigas)
    iteraciones = serializers.IntegerField(min_value=1, max_value=1000, default=ACO.iteraciones)
    semilla = serializers.IntegerField(min_value=0, default=ACO.semilla)


def serializar_ejecucion(ejecucion: Ejecucion) -> dict:
    """Convierte la ejecución en JSON con su id, kilómetros, horas HH:MM y cada ruta con su día y vehículo."""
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
            "max_escuelas_por_ruta": escenario.max_escuelas_por_ruta,
            "hormigas": parametros.hormigas,
            "iteraciones": parametros.iteraciones,
            "semilla": parametros.semilla,
        },
        "rutas": [
            {
                "numero": ruta.numero,
                "dia": ruta.dia,
                "vehiculo": ruta.vehiculo,
                "distancia_km": round(ruta.distancia_m / 1000, 3),
                "paradas": [
                    {
                        "amie": parada.escuela.amie,
                        "nombre": parada.escuela.nombre,
                        "latitud": parada.escuela.ubicacion.latitud,
                        "longitud": parada.escuela.ubicacion.longitud,
                        "fin_servicio": f"{parada.fin_servicio_s // 3600:02d}:{parada.fin_servicio_s % 3600 // 60:02d}",
                    }
                    for parada in ruta.paradas
                ],
            }
            for ruta in ejecucion.rutas
        ],
    }
