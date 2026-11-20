"""Pruebas del caso de uso de la configuración vigente con un repositorio en memoria."""
from contextlib import contextmanager

import pytest

from ruteo.aplicacion.configuracion import GestionarConfiguracion
from ruteo.aplicacion.puertos import RepositorioConfiguracion
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import Configuracion, ConfiguracionInvalida, escenario_vigente
from ruteo.dominio.modelo import Escenario

DIAS_FUERA_DE_RANGO = "Los días hábiles deben estar entre 1 y 60."
HORARIO_INVERTIDO = "El fin del horario debe ser posterior al inicio."
VELOCIDAD_FUERA_DE_RANGO = "La velocidad segura debe ser un entero entre 10 y 120 km/h."
MARGEN_FUERA_DE_RANGO = "El margen de contratiempos debe ser un entero entre 0 y 100 %."
SIETE_Y_MEDIA, DIECISEIS = 7 * 3600 + 30 * 60, 16 * 3600


class RepositorioConfiguracionMemoria(RepositorioConfiguracion):
    def __init__(self, configuracion: Configuracion | None = None) -> None:
        """Arranca con la configuración dada o sin ninguna guardada."""
        self.configuracion = configuracion

    def obtener(self) -> Configuracion | None:
        """Devuelve la configuración guardada o None."""
        return self.configuracion

    def guardar(self, configuracion: Configuracion) -> None:
        """Reemplaza la configuración guardada."""
        self.configuracion = configuracion


class Exclusiva:
    def __init__(self) -> None:
        """Cuenta las veces que se abre la unidad de trabajo exclusiva y si está abierta."""
        self.veces, self.abierta = 0, False

    @contextmanager
    def __call__(self):
        """Marca la unidad de trabajo como abierta mientras dura."""
        self.veces, self.abierta = self.veces + 1, True
        try:
            yield
        finally:
            self.abierta = False


class RepositorioVigilado(RepositorioConfiguracionMemoria):
    def __init__(self, exclusiva: Exclusiva) -> None:
        """Recuerda la unidad de trabajo para comprobar que lee y guarda dentro de ella."""
        super().__init__()
        self.exclusiva, self.fuera = exclusiva, []

    def obtener(self) -> Configuracion | None:
        """Anota si se leyó fuera de la unidad de trabajo exclusiva."""
        self.fuera.append(("obtener", self.exclusiva.abierta))
        return super().obtener()

    def guardar(self, configuracion: Configuracion) -> None:
        """Anota si se guardó fuera de la unidad de trabajo exclusiva."""
        self.fuera.append(("guardar", self.exclusiva.abierta))
        super().guardar(configuracion)


def prueba_sin_configuracion_guardada_la_vigente_son_15_dias_parametros_aco_y_sin_comparacion() -> None:
    """Sin nada guardado la vigente es de 15 días hábiles, los ParametrosAco por defecto con semilla 0 y comparación None."""
    repositorio = RepositorioConfiguracionMemoria()

    configuracion = GestionarConfiguracion(repositorio).obtener()

    assert configuracion == Configuracion(15, ParametrosAco(), None, SIETE_Y_MEDIA, DIECISEIS, 60, 15)
    assert configuracion.aco.semilla == 0
    assert repositorio.configuracion is None


def prueba_obtener_devuelve_la_guardada() -> None:
    """Con una configuración guardada, la vigente es esa."""
    guardada = Configuracion(20, ParametrosAco(hormigas=30, iteraciones=200, alfa=2.0), 4)

    assert GestionarConfiguracion(RepositorioConfiguracionMemoria(guardada)).obtener() == guardada


@pytest.mark.parametrize("dias", [1, 15, 20, 60])
def prueba_cambiar_dias_habiles_guarda_y_conserva_aco_y_comparacion(dias: int) -> None:
    """Los días entre 1 y 60 se guardan sin tocar los parámetros de ACO ni la comparación de origen."""
    aco = ParametrosAco(hormigas=30, iteraciones=200)
    repositorio = RepositorioConfiguracionMemoria(Configuracion(15, aco, 4))

    configuracion = GestionarConfiguracion(repositorio).cambiar(dias_habiles=dias)

    assert configuracion == repositorio.configuracion == Configuracion(dias, aco, 4)


@pytest.mark.parametrize("dias", [0, 61, -1, 1000])
def prueba_dias_fuera_de_1_a_60_se_rechazan_sin_guardar(dias: int) -> None:
    """Fuera de 1–60 lanza ConfiguracionInvalida en dias_habiles con el mensaje exacto y no guarda nada."""
    repositorio = RepositorioConfiguracionMemoria()

    with pytest.raises(ConfiguracionInvalida) as error:
        GestionarConfiguracion(repositorio).cambiar(dias_habiles=dias)

    assert (error.value.campo, str(error.value)) == ("dias_habiles", DIAS_FUERA_DE_RANGO)
    assert repositorio.configuracion is None


@pytest.mark.parametrize(("cambios", "esperada"), [
    ({"hora_inicio_visita_s": 8 * 3600}, Configuracion(20, ParametrosAco(hormigas=30), 4, 8 * 3600, DIECISEIS)),
    ({"hora_fin_visita_s": 15 * 3600}, Configuracion(20, ParametrosAco(hormigas=30), 4, SIETE_Y_MEDIA, 15 * 3600)),
    ({"hora_inicio_visita_s": 0, "hora_fin_visita_s": 60}, Configuracion(20, ParametrosAco(hormigas=30), 4, 0, 60)),
    (
        {"dias_habiles": 30, "hora_inicio_visita_s": 6 * 3600, "hora_fin_visita_s": 17 * 3600},
        Configuracion(30, ParametrosAco(hormigas=30), 4, 6 * 3600, 17 * 3600),
    ),
])
def prueba_cambiar_el_horario_lo_combina_con_el_vigente_y_conserva_lo_demas(cambios: dict, esperada: Configuracion) -> None:
    """Cada campo dado reemplaza al vigente; los que faltan, ACO y la comparación se conservan."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20, ParametrosAco(hormigas=30), 4))

    configuracion = GestionarConfiguracion(repositorio).cambiar(**cambios)

    assert configuracion == repositorio.configuracion == esperada


@pytest.mark.parametrize("cambios", [
    {"hora_inicio_visita_s": DIECISEIS},
    {"hora_inicio_visita_s": 17 * 3600},
    {"hora_fin_visita_s": SIETE_Y_MEDIA},
    {"hora_fin_visita_s": 7 * 3600},
    {"hora_inicio_visita_s": 10 * 3600, "hora_fin_visita_s": 9 * 3600},
    {"dias_habiles": 30, "hora_inicio_visita_s": 9 * 3600, "hora_fin_visita_s": 9 * 3600},
])
def prueba_un_inicio_igual_o_posterior_al_fin_se_rechaza_sin_guardar(cambios: dict) -> None:
    """Si, combinado con el vigente, el inicio no es anterior al fin, lanza ConfiguracionInvalida en hora_fin_visita y no guarda nada."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20))

    with pytest.raises(ConfiguracionInvalida) as error:
        GestionarConfiguracion(repositorio).cambiar(**cambios)

    assert (error.value.campo, str(error.value)) == ("hora_fin_visita", HORARIO_INVERTIDO)
    assert repositorio.configuracion == Configuracion(20)


def prueba_el_escenario_vigente_lleva_los_dias_y_el_horario_de_la_configuracion() -> None:
    """El escenario de una ejecución o comparación toma los días, el inicio y el fin (límite de servicio) vigentes."""
    escenario = escenario_vigente(Configuracion(12, hora_inicio_visita_s=8 * 3600, hora_fin_visita_s=15 * 3600))

    assert escenario == Escenario(dias_habiles=12, hora_inicio_visita_s=8 * 3600, hora_limite_servicio_s=15 * 3600)


def prueba_el_escenario_vigente_lleva_la_velocidad_segura_y_el_margen_de_la_configuracion() -> None:
    """El escenario de una ejecución o comparación toma la velocidad segura y el margen de contratiempos vigentes."""
    escenario = escenario_vigente(Configuracion(12, velocidad_segura_kmh=45, margen_contratiempos_pct=30))

    assert escenario == Escenario(dias_habiles=12, velocidad_segura_kmh=45, margen_contratiempos_pct=30)


@pytest.mark.parametrize(("cambios", "esperada"), [
    ({"velocidad_segura_kmh": 10}, Configuracion(20, ParametrosAco(hormigas=30), 4, velocidad_segura_kmh=10)),
    ({"velocidad_segura_kmh": 120}, Configuracion(20, ParametrosAco(hormigas=30), 4, velocidad_segura_kmh=120)),
    ({"margen_contratiempos_pct": 0}, Configuracion(20, ParametrosAco(hormigas=30), 4, margen_contratiempos_pct=0)),
    ({"margen_contratiempos_pct": 100}, Configuracion(20, ParametrosAco(hormigas=30), 4, margen_contratiempos_pct=100)),
    (
        {"dias_habiles": 30, "hora_fin_visita_s": 15 * 3600, "velocidad_segura_kmh": 50, "margen_contratiempos_pct": 20},
        Configuracion(30, ParametrosAco(hormigas=30), 4, SIETE_Y_MEDIA, 15 * 3600, 50, 20),
    ),
])
def prueba_cambiar_la_velocidad_y_el_margen_los_combina_con_la_vigente(cambios: dict, esperada: Configuracion) -> None:
    """La velocidad entre 10 y 120 km/h y el margen entre 0 y 100 % reemplazan a los vigentes; lo que falta, ACO y la comparación se conservan."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20, ParametrosAco(hormigas=30), 4))

    configuracion = GestionarConfiguracion(repositorio).cambiar(**cambios)

    assert configuracion == repositorio.configuracion == esperada


@pytest.mark.parametrize(("cambios", "campo", "mensaje"), [
    ({"velocidad_segura_kmh": 9}, "velocidad_segura_kmh", VELOCIDAD_FUERA_DE_RANGO),
    ({"velocidad_segura_kmh": 121}, "velocidad_segura_kmh", VELOCIDAD_FUERA_DE_RANGO),
    ({"velocidad_segura_kmh": 0}, "velocidad_segura_kmh", VELOCIDAD_FUERA_DE_RANGO),
    ({"margen_contratiempos_pct": -1}, "margen_contratiempos_pct", MARGEN_FUERA_DE_RANGO),
    ({"margen_contratiempos_pct": 101}, "margen_contratiempos_pct", MARGEN_FUERA_DE_RANGO),
    ({"dias_habiles": 30, "margen_contratiempos_pct": 101}, "margen_contratiempos_pct", MARGEN_FUERA_DE_RANGO),
])
def prueba_velocidad_o_margen_fuera_de_rango_se_rechazan_sin_guardar(cambios: dict, campo: str, mensaje: str) -> None:
    """Una velocidad fuera de 10–120 km/h o un margen fuera de 0–100 % lanzan ConfiguracionInvalida en su campo con el mensaje exacto y no guardan nada."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20))

    with pytest.raises(ConfiguracionInvalida) as error:
        GestionarConfiguracion(repositorio).cambiar(**cambios)

    assert (error.value.campo, str(error.value)) == (campo, mensaje)
    assert repositorio.configuracion == Configuracion(20)


def prueba_publicar_conserva_la_velocidad_segura_y_el_margen() -> None:
    """Publicar ACO no toca la velocidad segura ni el margen vigentes."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20, velocidad_segura_kmh=50, margen_contratiempos_pct=5))

    GestionarConfiguracion(repositorio).publicar_aco(ParametrosAco(hormigas=5), 1)

    assert repositorio.configuracion == Configuracion(20, ParametrosAco(hormigas=5), 1, velocidad_segura_kmh=50, margen_contratiempos_pct=5)


def prueba_publicar_aco_guarda_los_seis_parametros_con_semilla_0_y_la_comparacion() -> None:
    """Publicar toma hormigas, iteraciones, alfa, beta, rho y p_mejor, fija la semilla en 0 y anota la comparación; los días no cambian."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20))
    publicados = ParametrosAco(hormigas=30, iteraciones=250, alfa=1.5, beta=3.0, rho=0.1, p_mejor=0.2, semilla=9, busqueda_local=False)

    configuracion = GestionarConfiguracion(repositorio).publicar_aco(publicados, 7)

    esperada = Configuracion(20, ParametrosAco(hormigas=30, iteraciones=250, alfa=1.5, beta=3.0, rho=0.1, p_mejor=0.2), 7)
    assert configuracion == repositorio.configuracion == esperada


def prueba_publicar_conserva_el_horario_de_visita() -> None:
    """Publicar ACO no toca el inicio ni el fin del horario vigente."""
    repositorio = RepositorioConfiguracionMemoria(Configuracion(20, ParametrosAco(), None, 8 * 3600, 15 * 3600))

    GestionarConfiguracion(repositorio).publicar_aco(ParametrosAco(hormigas=5), 1)

    assert repositorio.configuracion == Configuracion(20, ParametrosAco(hormigas=5), 1, 8 * 3600, 15 * 3600)


def prueba_publicar_sin_configuracion_guardada_parte_de_15_dias() -> None:
    """La primera publicación conserva los 15 días hábiles por defecto."""
    repositorio = RepositorioConfiguracionMemoria()

    GestionarConfiguracion(repositorio).publicar_aco(ParametrosAco(hormigas=5), 1)

    assert repositorio.configuracion == Configuracion(15, ParametrosAco(hormigas=5), 1)


def prueba_cada_cambio_lee_y_guarda_dentro_de_la_unidad_de_trabajo_exclusiva() -> None:
    """Fijar días y publicar leen la vigente y la guardan con la unidad exclusiva abierta, para que no se pisen."""
    exclusiva = Exclusiva()
    repositorio = RepositorioVigilado(exclusiva)
    caso = GestionarConfiguracion(repositorio, exclusiva)

    caso.cambiar(dias_habiles=20)
    caso.publicar_aco(ParametrosAco(hormigas=5), 1)

    assert exclusiva.veces == 2
    assert repositorio.fuera == [("obtener", True), ("guardar", True)] * 2
