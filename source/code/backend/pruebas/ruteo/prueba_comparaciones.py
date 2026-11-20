"""Pruebas de la Ventana, Friedman, Wilcoxon y el resumen por algoritmo de una comparación, y de guardarla, consultarla, trazarla y publicarla."""
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from pruebas.ruteo.prueba_comparar_algoritmos import ReferenciaFija
from pruebas.ruteo.prueba_configuracion import RepositorioConfiguracionMemoria
from pruebas.ruteo.prueba_ejecutar_ruteo import DEPOSITO, ESCUELAS, FuenteFija, RepositorioFijo, velocidades
from pruebas.ruteo.prueba_geometria import FuenteRecta
from ruteo.aplicacion import comparar_algoritmos as caso_comparar
from ruteo.aplicacion.comparaciones import ComparacionInexistente, ConsultarComparaciones
from ruteo.aplicacion.comparar_algoritmos import (
    CompararAlgoritmos, Comparacion, Resultado, Wilcoxon, contrastes_aco, friedman, mejor_corrida, resumir_algoritmos,
)
from ruteo.aplicacion.configuracion import GestionarConfiguracion
from ruteo.aplicacion.puertos import Parada, RepositorioComparaciones, ResumenComparacion, RutaProgramada
from ruteo.aplicacion.trazar_geometrias import Geometria
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import Configuracion, ConfiguracionInvalida, validar_aco
from ruteo.dominio.entregas import Entrega, Programacion, RutaPlanificada, en_ventana_pct
from ruteo.dominio.modelo import Escenario, Instancia, Punto

PUBLICABLES = ParametrosAco(hormigas=30, iteraciones=200, alfa=1.5, beta=3.0, rho=0.1, p_mejor=0.2)
DEPOSITO_COMPARACION = Punto(0.36, -78.13)
RUTAS_ACO = (
    RutaProgramada(1, 1, 1, 60000.0, (Parada(ESCUELAS[1], 27000, 40), Parada(ESCUELAS[0], 28800, 60)), 100, 25200),
    RutaProgramada(2, 1, 2, 40000.0, (Parada(ESCUELAS[2], 27000, 30),), 30, 25800),
)
RUTAS_ORTOOLS = (RutaProgramada(1, 1, 1, 105000.0, (Parada(ESCUELAS[0], 27000, 60),), 60, 25200),)


def resultado(algoritmo: str, semilla: int | None, km: float, ventana: float = 100.0, segundos: float = 1.0, rutas=()) -> Resultado:
    """Una corrida con 2 rutas en 1 día, factible, con la distancia en km, la ventana, los segundos y las rutas dados."""
    return Resultado(algoritmo, semilla, km * 1000, 2, 1, True, segundos, ventana, rutas)


COMPARACION = Comparacion(
    resultado("Clarke-Wright", None, 110.0, segundos=0.5),
    (resultado("ACO", 0, 100.0, 100.0, 30.0, RUTAS_ACO), resultado("ACO", 1, 102.0, 50.0, 32.0)),
    (
        resultado("GWO", 0, 120.0, 100.0, 35.0),
        replace(resultado("GWO", 1, 118.0, 0.0, 36.0, RUTAS_ACO[:1]), rutas=3, dias=2, factible=False),
    ),
    resultado("OR-Tools", None, 105.0, segundos=60.0, rutas=RUTAS_ORTOOLS),
    Escenario(dias_habiles=15), DEPOSITO_COMPARACION, 3, PUBLICABLES, 1, datetime(2026, 5, 8, 15, 0, tzinfo=UTC),
)


class RepositorioComparacionesMemoria(RepositorioComparaciones):
    def __init__(self, *comparaciones: Comparacion) -> None:
        """Arranca con las comparaciones dadas, por id."""
        self.comparaciones = {c.id: c for c in comparaciones}

    def guardar(self, comparacion: Comparacion) -> int:
        """Guarda la comparación con el siguiente id."""
        identificador = len(self.comparaciones) + 1
        self.comparaciones[identificador] = replace(comparacion, id=identificador)
        return identificador

    def listar(self) -> tuple[ResumenComparacion, ...]:
        """Resume las comparaciones de la de mayor id a la de menor."""
        return tuple(
            ResumenComparacion(c.id, c.creada, len(c.aco), c.instituciones, c.escenario, c.parametros)
            for c in sorted(self.comparaciones.values(), key=lambda c: -c.id)
        )

    def obtener(self, identificador: int) -> Comparacion | None:
        """Devuelve la comparación o None."""
        return self.comparaciones.get(identificador)


def programacion(*fines: tuple[float, ...]) -> Programacion:
    """Una ruta programada por tupla de fines de servicio, con una entrega por fin."""
    return Programacion(
        tuple(
            RutaPlanificada(n, 1, n, 0.0, 0, tuple(Entrega(ESCUELAS[0], 1, fin) for fin in ruta), 0.0)
            for n, ruta in enumerate(fines, start=1)
        ),
        (),
    )


def prueba_la_ventana_es_el_porcentaje_de_paradas_programadas_que_terminan_a_lo_sumo_en_la_hora_limite() -> None:
    """Terminar justo a la hora límite cuenta como dentro; sin paradas programadas la ventana es 0."""
    limite = 16 * 3600

    assert en_ventana_pct(programacion((limite - 1, limite), (limite + 1,), (limite + 60,)), limite) == 50.0
    assert en_ventana_pct(programacion((limite,)), limite) == 100.0
    assert en_ventana_pct(programacion(), limite) == 0.0


class ReferenciaUnaRuta(ReferenciaFija):
    def resolver(self, instancia: Instancia):
        """Devuelve todas las escuelas en una sola ruta, en orden."""
        return (tuple(range(1, len(instancia.escuelas) + 1)),)


def prueba_cada_corrida_lleva_su_ventana_y_sus_rutas_programadas_con_fin_de_servicio_y_kits() -> None:
    """Con 11 min 30 s por tramo (10 de OSRM + 15 %) y 20 de servicio desde las 7:30 la ruta sale a las 7:18:30 y termina a las 7:50, 8:21:30 y 8:53; con límite 8:21:30 quedan 2 de 3."""
    escuelas = tuple(replace(e, demanda=10) for e in ESCUELAS)
    caso = CompararAlgoritmos(RepositorioFijo(escuelas), FuenteFija(), ReferenciaUnaRuta(), DEPOSITO, velocidades())

    comparacion = caso.ejecutar((0,), Escenario(hora_limite_servicio_s=30090), ParametrosAco(hormigas=2, iteraciones=2))

    ortools = comparacion.ortools
    assert ortools.ventana_pct == pytest.approx(200 / 3)
    assert ortools.rutas_programadas == (
        RutaProgramada(1, 1, 1, 20000.0, tuple(Parada(e, fin, 10) for e, fin in zip(escuelas, (28200, 30090, 31980))), 30, 26310),
    )
    assert all(r.rutas_programadas for r in (comparacion.clarke_wright, *comparacion.aco, *comparacion.gwo))


def prueba_la_comparacion_lleva_escenario_deposito_instituciones_y_corre_aco_con_los_parametros_dados(monkeypatch) -> None:
    """ACO corre con los parámetros dados y la semilla de cada corrida; la comparación guarda el escenario, el depósito y 3 instituciones."""
    recibidos, resolver = [], caso_comparar.resolver_aco
    monkeypatch.setattr(caso_comparar, "resolver_aco", lambda instancia, p: recibidos.append(p) or resolver(instancia, p))
    caso = CompararAlgoritmos(RepositorioFijo(ESCUELAS), FuenteFija(), ReferenciaFija(), DEPOSITO, velocidades())
    parametros = replace(PUBLICABLES, iteraciones=2, hormigas=2)

    comparacion = caso.ejecutar((3, 4), Escenario(dias_habiles=20), parametros)

    assert recibidos == [replace(parametros, semilla=3), replace(parametros, semilla=4)]
    assert (comparacion.escenario, comparacion.deposito, comparacion.instituciones, comparacion.parametros) == (
        Escenario(dias_habiles=20), DEPOSITO, 3, parametros,
    )
    assert (comparacion.id, comparacion.creada) == (None, None)


def prueba_guardar_persiste_solo_las_rutas_de_la_mejor_corrida_de_cada_algoritmo_y_devuelve_el_id() -> None:
    """Con guardar, el repositorio recibe cada corrida y solo la mejor de cada algoritmo con rutas; sin guardar no se toca."""
    repositorio = RepositorioComparacionesMemoria()
    caso = CompararAlgoritmos(RepositorioFijo(ESCUELAS), FuenteFija(), ReferenciaFija(), DEPOSITO, velocidades(), repositorio)
    parametros = ParametrosAco(hormigas=2, iteraciones=2)

    sin_guardar = caso.ejecutar((0, 1), parametros=parametros)
    guardada = caso.ejecutar((0, 1), parametros=parametros, guardar=True)

    assert (sin_guardar.id, guardada.id, list(repositorio.comparaciones)) == (None, 1, [1])
    persistida = repositorio.comparaciones[1]
    for corridas in ((persistida.clarke_wright,), persistida.aco, persistida.gwo, (persistida.ortools,)):
        mejor = mejor_corrida(corridas)
        assert mejor.rutas_programadas
        assert all(c.rutas_programadas == () for c in corridas if c is not mejor)
    assert [c.distancia_m for c in persistida.aco] == [c.distancia_m for c in guardada.aco]


def prueba_la_mejor_corrida_es_la_mas_corta_y_ante_empate_la_primera() -> None:
    """Gana la menor distancia; con distancias iguales, la primera."""
    corridas = (resultado("ACO", 0, 101.0), resultado("ACO", 1, 100.0), resultado("ACO", 2, 100.0))

    assert mejor_corrida(corridas) is corridas[1]


def prueba_friedman_compara_los_cuatro_algoritmos_pareados_por_semilla() -> None:
    """Con 2 semillas y el mismo orden en ambas (ACO, OR-Tools, Clarke-Wright, GWO), χ² = 6."""
    prueba = friedman(COMPARACION)

    assert (prueba.estadistico, prueba.p) == (pytest.approx(6.0), pytest.approx(0.1116102251))


def prueba_friedman_no_aplica_con_menos_de_2_semillas_o_sin_diferencias() -> None:
    """Con una semilla, o con todas las distancias iguales (scipy da nan), Friedman es None."""
    una = replace(COMPARACION, aco=COMPARACION.aco[:1], gwo=COMPARACION.gwo[:1])
    iguales = replace(
        COMPARACION, clarke_wright=resultado("Clarke-Wright", None, 5.0), ortools=resultado("OR-Tools", None, 5.0),
        aco=(resultado("ACO", 0, 5.0), resultado("ACO", 1, 5.0)), gwo=(resultado("GWO", 0, 5.0), resultado("GWO", 1, 5.0)),
    )

    assert (friedman(una), friedman(iguales)) == (None, None)


def _seis(algoritmo: str, km: tuple[float, ...]) -> tuple[Resultado, ...]:
    """Una corrida por distancia, con semillas 0, 1, 2…"""
    return tuple(resultado(algoritmo, i, d) for i, d in enumerate(km))


def prueba_wilcoxon_de_aco_contra_los_otros_tres_dice_cual_es_mejor_si_es_significativo() -> None:
    """Pareado con GWO y de una muestra con Clarke-Wright y OR-Tools, unilateral (ACO menor): con 6 corridas siempre menores p = 1/64 y mejor ACO; siempre mayores, p = 1 y sin mejor; sin diferencia p null."""
    comparacion = replace(
        COMPARACION, aco=_seis("ACO", (95.0, 96.0, 97.0, 98.0, 99.0, 99.5)), gwo=_seis("GWO", (96.0, 97.5, 99.0, 100.5, 102.0, 104.0)),
        clarke_wright=resultado("Clarke-Wright", None, 101.0), ortools=resultado("OR-Tools", None, 90.0),
    )
    sin_diferencia = replace(comparacion, gwo=_seis("GWO", (95.0, 96.0, 97.0, 98.0, 99.0, 99.5)))

    assert contrastes_aco(comparacion) == (
        Wilcoxon("gwo", pytest.approx(0.015625), "aco"),
        Wilcoxon("clarke_wright", pytest.approx(0.015625), "aco"),
        Wilcoxon("ortools", pytest.approx(1.0), None),
    )
    assert contrastes_aco(sin_diferencia)[0] == Wilcoxon("gwo", None, None)


def prueba_wilcoxon_con_5_corridas_siempre_menores_declara_mejor_a_aco() -> None:
    """Con 5 corridas de ACO siempre menores el p unilateral exacto es 1/32 < 0,05, así que ACO es mejor."""
    cinco = (95.0, 96.0, 97.0, 98.0, 99.0)
    comparacion = replace(
        COMPARACION, aco=_seis("ACO", cinco), gwo=_seis("GWO", tuple(d + 5 for d in cinco)),
        clarke_wright=resultado("Clarke-Wright", None, 101.0), ortools=resultado("OR-Tools", None, 100.0),
    )

    assert contrastes_aco(comparacion) == (
        Wilcoxon("gwo", pytest.approx(0.03125), "aco"),
        Wilcoxon("clarke_wright", pytest.approx(0.03125), "aco"),
        Wilcoxon("ortools", pytest.approx(0.03125), "aco"),
    )


def prueba_wilcoxon_sin_significancia_no_elige_mejor() -> None:
    """Con 2 corridas siempre menores el p unilateral exacto es 0,25 y ningún algoritmo es mejor."""
    assert contrastes_aco(COMPARACION) == (
        Wilcoxon("gwo", pytest.approx(0.25), None),
        Wilcoxon("clarke_wright", pytest.approx(0.25), None),
        Wilcoxon("ortools", pytest.approx(0.25), None),
    )


def prueba_resume_cada_algoritmo_ordenado_por_distancia_media_con_brecha_frente_al_mejor() -> None:
    """Media, desviación (None en deterministas), mejor, peor, ventana y cómputo medios, brecha frente a la mejor media, marca de mejor y rutas de la mejor corrida."""
    resumenes = resumir_algoritmos(COMPARACION)

    assert [(r.clave, r.nombre, r.mejor) for r in resumenes] == [
        ("aco", "ACO", True), ("ortools", "OR-Tools", False), ("clarke_wright", "Clarke-Wright", False), ("gwo", "GWO", False),
    ]
    aco, ortools, clarke_wright, gwo = resumenes
    assert (aco.media_m, aco.desviacion_m, aco.mejor_m, aco.peor_m, aco.ventana_pct, aco.computo_s, aco.brecha_pct) == (
        101000.0, pytest.approx(1414.2135), 100000.0, 102000.0, 75.0, 31.0, 0.0,
    )
    assert (ortools.desviacion_m, ortools.brecha_pct, ortools.rutas) == (None, pytest.approx(400 / 101), RUTAS_ORTOOLS)
    assert (clarke_wright.desviacion_m, clarke_wright.brecha_pct) == (None, pytest.approx(900 / 101))
    assert (gwo.media_m, gwo.ventana_pct, gwo.brecha_pct, gwo.rutas) == (119000.0, 50.0, pytest.approx(1800 / 101), RUTAS_ACO[:1])
    assert aco.rutas == RUTAS_ACO


@pytest.mark.parametrize(("parametros", "mensaje"), [
    (ParametrosAco(hormigas=0), "hormigas debe ser al menos 1"),
    (ParametrosAco(iteraciones=0), "iteraciones debe ser al menos 1"),
    (ParametrosAco(alfa=-0.1), "alfa debe ser al menos 0"),
    (ParametrosAco(beta=-1.0), "beta debe ser al menos 0"),
    (ParametrosAco(rho=0.0), "rho debe ser mayor que 0 y a lo sumo 1"),
    (ParametrosAco(rho=1.5), "rho debe ser mayor que 0 y a lo sumo 1"),
    (ParametrosAco(p_mejor=0.0), "p_mejor debe ser mayor que 0 y menor que 1"),
    (ParametrosAco(p_mejor=1.0), "p_mejor debe ser mayor que 0 y menor que 1"),
])
def prueba_validar_aco_rechaza_lo_que_la_configuracion_no_puede_publicar(parametros: ParametrosAco, mensaje: str) -> None:
    """Los rangos de ACO de la configuración vigente, con el campo rechazado."""
    with pytest.raises(ConfiguracionInvalida, match=f"^{mensaje}$") as error:
        validar_aco(parametros)
    assert error.value.campo == mensaje.split()[0]


def prueba_validar_aco_acepta_los_bordes() -> None:
    """alfa y beta 0, rho 1 y los valores por defecto son publicables."""
    validar_aco(ParametrosAco(alfa=0.0, beta=0.0, rho=1.0))
    validar_aco(ParametrosAco())


def consultar(*comparaciones: Comparacion, configuracion: Configuracion | None = None, fuente=None) -> ConsultarComparaciones:
    """Arma la consulta de comparaciones en memoria."""
    return ConsultarComparaciones(
        RepositorioComparacionesMemoria(*comparaciones), GestionarConfiguracion(RepositorioConfiguracionMemoria(configuracion)),
        fuente or FuenteRecta(), velocidades(),
    )


def prueba_obtener_una_comparacion_inexistente_falla_con_el_mensaje_exacto() -> None:
    """Un id desconocido se informa con el mensaje de la API."""
    with pytest.raises(ComparacionInexistente, match=r"^No existe la comparación 9\.$"):
        consultar(COMPARACION).obtener(9)


def prueba_publicar_fija_el_aco_de_la_comparacion_como_vigente_sin_tocar_los_dias() -> None:
    """Publica hormigas, iteraciones, alfa, beta, rho y p_mejor con semilla 0 y la comparación de origen; la publicada queda marcada."""
    caso = consultar(COMPARACION, configuracion=Configuracion(20))

    configuracion = caso.publicar(1)

    assert configuracion == Configuracion(20, PUBLICABLES, 1)
    assert caso.publicada() == 1


def prueba_publicar_una_comparacion_inexistente_no_cambia_la_vigente() -> None:
    """Sin comparación no se publica nada."""
    caso = consultar(configuracion=Configuracion(20))

    with pytest.raises(ComparacionInexistente):
        caso.publicar(3)
    assert caso.publicada() is None


def prueba_traza_la_mejor_corrida_del_algoritmo_desde_el_deposito_de_la_comparacion() -> None:
    """Cada ruta de la mejor corrida va del depósito guardado a sus paradas y vuelve, en orden de número."""
    fuente = FuenteRecta()

    geometrias = consultar(COMPARACION, fuente=fuente).trazar(1, "aco")

    d = DEPOSITO_COMPARACION
    uno, dos = [d, ESCUELAS[1].ubicacion, ESCUELAS[0].ubicacion, d], [d, ESCUELAS[2].ubicacion, d]
    assert geometrias == (Geometria(1, [(p.latitud, p.longitud) for p in uno]), Geometria(2, [(p.latitud, p.longitud) for p in dos]))
    assert fuente.trazados == [uno, dos]
