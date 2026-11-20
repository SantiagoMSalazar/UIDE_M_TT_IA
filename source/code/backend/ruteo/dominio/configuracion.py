"""Reglas de la configuración vigente de la planificación: los días hábiles del ciclo, el horario de visita a las escuelas y los parámetros de ACO publicados."""
from dataclasses import dataclass, replace

from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.modelo import Escenario

DIAS_HABILES_POR_DEFECTO, DIAS_HABILES_MINIMOS, DIAS_HABILES_MAXIMOS = 15, 1, 60
DIAS_FUERA_DE_RANGO = f"Los días hábiles deben estar entre {DIAS_HABILES_MINIMOS} y {DIAS_HABILES_MAXIMOS}."
HORARIO_INVERTIDO = "El fin del horario debe ser posterior al inicio."


@dataclass(frozen=True, slots=True)
class Configuracion:
    dias_habiles: int = DIAS_HABILES_POR_DEFECTO
    aco: ParametrosAco = ParametrosAco()
    comparacion: int | None = None
    hora_inicio_visita_s: int = Escenario().hora_inicio_visita_s
    hora_fin_visita_s: int = Escenario().hora_limite_servicio_s


class ConfiguracionInvalida(Exception):
    def __init__(self, mensaje: str, campo: str) -> None:
        """Guarda el mensaje y el campo rechazado."""
        super().__init__(mensaje)
        self.campo = campo


def con_cambios(
    configuracion: Configuracion, dias_habiles: int | None = None, hora_inicio_visita_s: int | None = None,
    hora_fin_visita_s: int | None = None,
) -> Configuracion:
    """Devuelve la configuración con los días y el horario dados, conservando los que faltan; lanza ConfiguracionInvalida en dias_habiles si los días no están entre 1 y 60 o en hora_fin_visita si el inicio combinado no es anterior al fin."""
    if dias_habiles is not None and not DIAS_HABILES_MINIMOS <= dias_habiles <= DIAS_HABILES_MAXIMOS:
        raise ConfiguracionInvalida(DIAS_FUERA_DE_RANGO, "dias_habiles")
    cambios = {
        campo: valor
        for campo, valor in (("dias_habiles", dias_habiles), ("hora_inicio_visita_s", hora_inicio_visita_s), ("hora_fin_visita_s", hora_fin_visita_s))
        if valor is not None
    }
    nueva = replace(configuracion, **cambios)
    if nueva.hora_inicio_visita_s >= nueva.hora_fin_visita_s:
        raise ConfiguracionInvalida(HORARIO_INVERTIDO, "hora_fin_visita")
    return nueva


def escenario_vigente(configuracion: Configuracion) -> Escenario:
    """Escenario de una ejecución o comparación con los días hábiles y el horario de visita vigentes (el fin es el límite de servicio)."""
    return Escenario(
        dias_habiles=configuracion.dias_habiles, hora_inicio_visita_s=configuracion.hora_inicio_visita_s,
        hora_limite_servicio_s=configuracion.hora_fin_visita_s,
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
