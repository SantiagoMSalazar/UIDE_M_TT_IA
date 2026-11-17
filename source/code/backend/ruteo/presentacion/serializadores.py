"""Traducción entre JSON y los objetos del motor de ruteo."""
from rest_framework import serializers

from ruteo.aplicacion.ejecutar_ruteo import ResultadoRuteo
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.evaluacion import distancia_ruta_m, fines_de_servicio_s
from ruteo.dominio.modelo import Escenario

ESCENARIO, ACO = Escenario(), ParametrosAco()


class SerializadorPeticion(serializers.Serializer):
    vehiculos = serializers.IntegerField(min_value=1, default=ESCENARIO.vehiculos)
    dias_habiles = serializers.IntegerField(min_value=1, default=ESCENARIO.dias_habiles)
    max_escuelas_por_ruta = serializers.IntegerField(min_value=1, default=ESCENARIO.max_escuelas_por_ruta)
    hormigas = serializers.IntegerField(min_value=1, max_value=100, default=ACO.hormigas)
    iteraciones = serializers.IntegerField(min_value=1, max_value=1000, default=ACO.iteraciones)
    semilla = serializers.IntegerField(min_value=0, default=ACO.semilla)


def serializar_resultado(resultado: ResultadoRuteo, peticion: dict) -> dict:
    """Convierte el resultado en JSON con kilómetros, horas HH:MM y cada ruta con su día y vehículo."""
    instancia, evaluacion = resultado.instancia, resultado.evaluacion
    rutas = []
    for asignacion, ruta in zip(resultado.cronograma, evaluacion.rutas):
        paradas = [
            {
                "amie": instancia.escuelas[nodo - 1].amie,
                "nombre": instancia.escuelas[nodo - 1].nombre,
                "latitud": instancia.escuelas[nodo - 1].ubicacion.latitud,
                "longitud": instancia.escuelas[nodo - 1].ubicacion.longitud,
                "fin_servicio": f"{int(fin) // 3600:02d}:{int(fin) % 3600 // 60:02d}",
            }
            for nodo, fin in zip(ruta, fines_de_servicio_s(instancia, ruta))
        ]
        rutas.append(
            {
                "numero": asignacion.ruta,
                "dia": asignacion.dia,
                "vehiculo": asignacion.vehiculo,
                "distancia_km": round(distancia_ruta_m(instancia, ruta) / 1000, 3),
                "paradas": paradas,
            }
        )
    return {
        "factible": evaluacion.factible,
        "incumplimientos": list(evaluacion.incumplimientos),
        "distancia_total_km": round(evaluacion.distancia_total_m / 1000, 3),
        "duracion_s": round(resultado.duracion_s, 2),
        "parametros": peticion,
        "rutas": rutas,
    }
