"""Traducción entre JSON y los vehículos de la flota."""
from dataclasses import asdict

from rest_framework import serializers

from ruteo.dominio.vehiculos import Vehiculo


class SerializadorVehiculo(serializers.Serializer):
    nombre = serializers.CharField(allow_blank=True)
    tipo = serializers.CharField(allow_blank=True)
    placa = serializers.CharField(allow_blank=True)
    conductor = serializers.CharField(allow_blank=True)
    capacidad_kits = serializers.IntegerField()
    disponible = serializers.BooleanField(default=True)


def leer_vehiculo(datos) -> Vehiculo:
    """Valida los tipos del JSON (si no, DRF responde 400 por campo) y devuelve el vehículo sin id; las reglas las aplica el dominio."""
    serializador = SerializadorVehiculo(data=datos)
    serializador.is_valid(raise_exception=True)
    return Vehiculo(None, **serializador.validated_data)


def serializar_vehiculo(vehiculo: Vehiculo) -> dict:
    """Convierte el vehículo en JSON con id, nombre, tipo, placa, conductor, capacidad_kits y disponible."""
    return asdict(vehiculo)
