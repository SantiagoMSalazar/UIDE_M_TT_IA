"""Tiempos de viaje a velocidad segura y con margen para contratiempos, aplicados una vez a la matriz común a todos los motores."""
from ruteo.dominio.modelo import Matriz


def tiempos_seguros(
    distancias_m: Matriz, tiempos_s: Matriz, velocidad_segura_kmh: int, margen_contratiempos_pct: int,
) -> list[list[float]]:
    """Cada viaje dura max(duración de OSRM, distancia / velocidad segura) × (1 + margen / 100); la diagonal queda en 0 y las distancias no cambian."""
    metros_por_hora, factor_pct = velocidad_segura_kmh * 1000, 100 + margen_contratiempos_pct
    return [
        [max(tiempo, distancia * 3600 / metros_por_hora) * factor_pct / 100 for distancia, tiempo in zip(distancias, tiempos)]
        for distancias, tiempos in zip(distancias_m, tiempos_s)
    ]
