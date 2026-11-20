"""Reglas de la configuración vigente de la planificación: los días hábiles del ciclo, el horario de visita a las escuelas, la velocidad segura con su margen para contratiempos y los parámetros de ACO publicados."""
from dataclasses import dataclass, replace

from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.modelo import Escenario

DIAS_HABILES_POR_DEFECTO, DIAS_HABILES_MINIMOS, DIAS_HABILES_MAXIMOS = 15, 1, 60
DIAS_FUERA_DE_RANGO = f"Los días hábiles deben estar entre {DIAS_HABILES_MINIMOS} y {DIAS_HABILES_MAXIMOS}."
HORARIO_INVERTIDO = "El fin del horario debe ser posterior al inicio."
VELOCIDAD_MINIMA, VELOCIDAD_MAXIMA, MARGEN_MINIMO, MARGEN_MAXIMO = 10, 120, 0, 100
VELOCIDAD_INVALIDA = f"La velocidad segura debe ser un entero entre {VELOCIDAD_MINIMA} y {VELOCIDAD_MAXIMA} km/h."
MARGEN_INVALIDO = f"El margen de contratiempos debe ser un entero entre {MARGEN_MINIMO} y {MARGEN_MAXIMO} %."


@dataclass(frozen=True, slots=True)
class Configuracion:
    dias_habiles: int = DIAS_HABILES_POR_DEFECTO
    aco: ParametrosAco = ParametrosAco()
    comparacion: int | None = None
    hora_inicio_visita_s: int = Escenario().hora_inicio_visita_s
    hora_fin_visita_s: int = Escenario().hora_limite_servicio_s
    velocidad_segura_kmh: int = Escenario().velocidad_segura_kmh
    margen_contratiempos_pct: int = Escenario().margen_contratiempos_pct


class ConfiguracionInvalida(Exception):
    def __init__(self, mensaje: str, campo: str) -> None:
        """Guarda el mensaje y el campo rechazado."""
        super().__init__(mensaje)
        self.campo = campo


def con_cambios(
    configuracion: Configuracion, dias_habiles: int | None = None, hora_inicio_visita_s: int | None = None,
    hora_fin_visita_s: int | None = None, velocidad_segura_kmh: int | None = None, margen_contratiempos_pct: int | None = None,
) -> Configuracion:
    """Devuelve la configuración con los días, el horario, la velocidad segura y el margen dados, conservando los que faltan; lanza ConfiguracionInvalida en dias_habiles fuera de 1–60, en velocidad_segura_kmh fuera de 10–120, en margen_contratiempos_pct fuera de 0–100 o en hora_fin_visita si el inicio combinado no es anterior al fin."""
    rangos = (
        ("dias_habiles", dias_habiles, DIAS_HABILES_MINIMOS, DIAS_HABILES_MAXIMOS, DIAS_FUERA_DE_RANGO),
        ("velocidad_segura_kmh", velocidad_segura_kmh, VELOCIDAD_MINIMA, VELOCIDAD_MAXIMA, VELOCIDAD_INVALIDA),
        ("margen_contratiempos_pct", margen_contratiempos_pct, MARGEN_MINIMO, MARGEN_MAXIMO, MARGEN_INVALIDO),
    )
    for campo, valor, minimo, maximo, mensaje in rangos:
        if valor is not None and not minimo <= valor <= maximo:
            raise ConfiguracionInvalida(mensaje, campo)
    cambios = {
        campo: valor
        for campo, valor in (
            ("dias_habiles", dias_habiles), ("hora_inicio_visita_s", hora_inicio_visita_s), ("hora_fin_visita_s", hora_fin_visita_s),
            ("velocidad_segura_kmh", velocidad_segura_kmh), ("margen_contratiempos_pct", margen_contratiempos_pct),
        )
        if valor is not None
    }
    nueva = replace(configuracion, **cambios)
    if nueva.hora_inicio_visita_s >= nueva.hora_fin_visita_s:
        raise ConfiguracionInvalida(HORARIO_INVERTIDO, "hora_fin_visita")
    return nueva


def escenario_vigente(configuracion: Configuracion) -> Escenario:
    """Escenario de una ejecución o comparación con los días hábiles, el horario de visita (el fin es el límite de servicio), la velocidad segura y el margen vigentes."""
    return Escenario(
        dias_habiles=configuracion.dias_habiles, hora_inicio_visita_s=configuracion.hora_inicio_visita_s,
        hora_limite_servicio_s=configuracion.hora_fin_visita_s, velocidad_segura_kmh=configuracion.velocidad_segura_kmh,
        margen_contratiempos_pct=configuracion.margen_contratiempos_pct,
    )


def validar_aco(parametros: ParametrosAco) -> None:
    """Lanza ConfiguracionInvalida en el primer parámetro de ACO que la configuración vigente no puede publicar: hormigas e iteraciones al menos 1, alfa y beta al menos 0, rho en (0, 1] y p_mejor en (0, 1)."""
    reglas = (
        ("hormigas", parametros.hormigas >= 1, "debe ser al menos 1"),
        ("iteraciones", parametros.iteraciones >= 1, "debe ser al menos 1"),
        ("alfa", parametros.alfa >= 0, "debe ser al menos 0"),
        ("beta", parametros.beta >= 0, "debe ser al menos 0"),
        ("rho", 0 < parametros.rho <= 1, "debe ser mayor que 0 y a lo sumo 1"),
        ("p_mejor", 0 < parametros.p_mejor < 1, "debe ser mayor que 0 y menor que 1"),
    )
    for campo, valido, mensaje in reglas:
        if not valido:
            raise ConfiguracionInvalida(f"{campo} {mensaje}", campo)


def con_aco_publicado(configuracion: Configuracion, parametros: ParametrosAco, comparacion: int) -> Configuracion:
    """Devuelve la configuración con hormigas, iteraciones, alfa, beta, rho y p_mejor publicados desde la comparación, con semilla 0 y búsqueda local."""
    aco = ParametrosAco(
        parametros.hormigas, parametros.iteraciones, parametros.alfa, parametros.beta, parametros.rho, parametros.p_mejor,
    )
    return replace(configuracion, aco=aco, comparacion=comparacion)
