"""Reglas de la configuración vigente de la planificación: los días hábiles del ciclo y los parámetros de ACO publicados."""
from dataclasses import dataclass, replace

from ruteo.dominio.aco import ParametrosAco

DIAS_HABILES_POR_DEFECTO, DIAS_HABILES_MINIMOS, DIAS_HABILES_MAXIMOS = 15, 1, 60
DIAS_FUERA_DE_RANGO = f"Los días hábiles deben estar entre {DIAS_HABILES_MINIMOS} y {DIAS_HABILES_MAXIMOS}."


@dataclass(frozen=True, slots=True)
class Configuracion:
    dias_habiles: int = DIAS_HABILES_POR_DEFECTO
    aco: ParametrosAco = ParametrosAco()
    comparacion: int | None = None


class ConfiguracionInvalida(Exception):
    def __init__(self, mensaje: str, campo: str) -> None:
        """Guarda el mensaje y el campo rechazado."""
        super().__init__(mensaje)
        self.campo = campo


def con_dias_habiles(configuracion: Configuracion, dias: int) -> Configuracion:
    """Devuelve la configuración con esos días hábiles si están entre 1 y 60; si no, lanza ConfiguracionInvalida en dias_habiles."""
    if not DIAS_HABILES_MINIMOS <= dias <= DIAS_HABILES_MAXIMOS:
        raise ConfiguracionInvalida(DIAS_FUERA_DE_RANGO, "dias_habiles")
    return replace(configuracion, dias_habiles=dias)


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
