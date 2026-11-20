"""Pruebas del ciclo de entregas del proveedor: registro de kits por parada, nuevo ciclo y replanificación con lo que falta."""
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from pruebas.ruteo.prueba_ejecutar_ruteo import (
    DEPOSITO, ESCUELAS, FuenteFija, RepositorioEjecucionesMemoria, RepositorioFijo, velocidades,
)
from pruebas.ruteo.prueba_vias import A, RepositorioViasMemoria
from ruteo.aplicacion.ciclo import CicloCerrado, GestionarCiclo, ParadaInexistente
from ruteo.aplicacion.ejecutar_ruteo import CicloCompleto, EjecutarRuteo
from ruteo.aplicacion.puertos import Ejecucion, Pospuesta, RepositorioCiclos, ViaEjecucion
from ruteo.aplicacion.trazar_geometrias import EjecucionInexistente
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.ciclo import CICLO_CERRADO, CICLO_COMPLETO, AvanceEscuela, Ciclo, EntregaInvalida
from ruteo.dominio.modelo import Escenario

INICIO = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)
UNO, DOS, TRES = (replace(e, demanda=100 * i) for i, e in enumerate(ESCUELAS, 1))
ACO = ParametrosAco(hormigas=2, iteraciones=2)


class RepositorioCiclosMemoria(RepositorioCiclos):
    def __init__(self, ejecuciones: RepositorioEjecucionesMemoria) -> None:
        """Arranca sin ciclos; las entregas se guardan en las paradas de las ejecuciones en memoria."""
        self.ciclos: list[tuple[int, Ciclo]] = []
        self._ejecuciones = ejecuciones

    def vigente(self, usuario_id: int) -> Ciclo:
        """Devuelve el último ciclo del usuario o crea el primero."""
        propios = [c for u, c in self.ciclos if u == usuario_id]
        return propios[-1] if propios else self.iniciar(usuario_id)

    def iniciar(self, usuario_id: int) -> Ciclo:
        """Crea el siguiente ciclo del usuario con la hora fija INICIO."""
        numero = sum(u == usuario_id for u, _ in self.ciclos) + 1
        ciclo = Ciclo(len(self.ciclos) + 1, numero, INICIO)
        self.ciclos.append((usuario_id, ciclo))
        return ciclo

    def entregadas(self, ciclo_id: int) -> dict[str, int]:
        """Suma por AMIE los kits registrados en las paradas de las ejecuciones del ciclo."""
        suma: dict[str, int] = {}
        for ejecucion in self._ejecuciones.ejecuciones.values():
            for parada in (p for r in ejecucion.rutas for p in r.paradas if ejecucion.ciclo_id == ciclo_id):
                if parada.entregados is not None:
                    suma[parada.escuela.amie] = suma.get(parada.escuela.amie, 0) + parada.entregados
        return suma

    def registrar(self, ejecucion_id: int, numero: int, orden: int, kits: int) -> None:
        """Fija los kits entregados en la parada de la ejecución en memoria."""
        ejecucion = self._ejecuciones.ejecuciones[ejecucion_id]
        rutas = tuple(
            replace(r, paradas=tuple(replace(p, entregados=kits) if i == orden else p for i, p in enumerate(r.paradas, 1)))
            if r.numero == numero else r
            for r in ejecucion.rutas
        )
        self._ejecuciones.ejecuciones[ejecucion_id] = replace(ejecucion, rutas=rutas)


class Entorno:
    def __init__(self, escuelas=(UNO, DOS, TRES), vias: RepositorioViasMemoria | None = None) -> None:
        """Arma en memoria las escuelas, las ejecuciones, los ciclos, el ruteo y la gestión del ciclo, registrando cada cerrojo pedido."""
        self.ejecuciones = RepositorioEjecucionesMemoria()
        self.ciclos = RepositorioCiclosMemoria(self.ejecuciones)
        self.escuelas = RepositorioFijo(escuelas)
        self.cerrojos: list[int] = []
        self.vias = vias
        self.cambiar_fuente(FuenteFija())
        self.ciclo = GestionarCiclo(self.ciclos, self.ejecuciones, self.escuelas, self._cerrojo)

    def cambiar_fuente(self, fuente: FuenteFija) -> None:
        """Arma el ruteo con la fuente de matrices dada y los mismos repositorios."""
        self.ruteo = EjecutarRuteo(
            self.escuelas, fuente, self.ejecuciones, DEPOSITO, velocidades(self.vias), ciclos=self.ciclos,
        )

    @contextmanager
    def _cerrojo(self, usuario_id: int):
        """Registra el usuario cuyo cerrojo se tomó."""
        self.cerrojos.append(usuario_id)
        yield

    def ejecutar(self, usuario_id: int = 1) -> Ejecucion:
        """Ejecuta el ruteo del usuario con 2 hormigas y 2 iteraciones."""
        return self.ruteo.ejecutar(Escenario(), ACO, usuario_id=usuario_id)


def parada_de(ejecucion: Ejecucion, amie: str) -> tuple[int, int]:
    """Número de ruta y orden de la primera parada de la escuela en la ejecución."""
    return next((r.numero, i) for r in ejecucion.rutas for i, p in enumerate(r.paradas, 1) if p.escuela.amie == amie)


def kits_planificados(ejecucion: Ejecucion) -> dict[str, int]:
    """Kits planificados por AMIE sumando todas sus paradas."""
    suma: dict[str, int] = {}
    for parada in (p for r in ejecucion.rutas for p in r.paradas):
        suma[parada.escuela.amie] = suma.get(parada.escuela.amie, 0) + parada.kits
    return suma


def entregados(entorno: Entorno, ejecucion_id: int) -> list[int | None]:
    """Kits entregados guardados en cada parada de la ejecución, en orden."""
    return [p.entregados for r in entorno.ejecuciones.obtener(ejecucion_id).rutas for p in r.paradas]


def prueba_el_resumen_crea_el_primer_ciclo_con_toda_la_demanda() -> None:
    """Un proveedor sin ciclos empieza el 1 con toda la demanda por entregar."""
    entorno = Entorno()

    resumen = entorno.ciclo.resumen(1)

    assert resumen.ciclo == Ciclo(1, 1, INICIO)
    assert (resumen.kits_total, resumen.kits_entregados, resumen.escuelas_completas) == (600, 0, 0)
    assert resumen.escuelas == tuple(AvanceEscuela(e, 0, False) for e in (UNO, DOS, TRES))


def prueba_registra_los_kits_de_una_parada_y_el_resumen_los_descuenta() -> None:
    """Registrar es fijar el valor de la parada dentro del cerrojo del proveedor; el resumen cuenta entregados y completas."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()

    resumen = entorno.ciclo.registrar(1, ejecucion.id, *parada_de(ejecucion, DOS.amie), 200)
    resumen = entorno.ciclo.registrar(1, ejecucion.id, *parada_de(ejecucion, UNO.amie), 40)

    assert entorno.cerrojos == [1, 1]
    assert (resumen.kits_total, resumen.kits_entregados, resumen.escuelas_completas) == (600, 240, 1)
    assert resumen.escuelas == (AvanceEscuela(UNO, 40, True), AvanceEscuela(DOS, 200, True), AvanceEscuela(TRES, 0, False))
    assert entorno.ciclo.resumen(1) == resumen


def prueba_registrar_otra_vez_la_misma_parada_corrige_el_valor() -> None:
    """El registro reemplaza lo anterior de la parada (no suma): se puede corregir hacia arriba, hacia abajo o a 0."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()
    numero, orden = parada_de(ejecucion, UNO.amie)

    for kits in (60, 100, 0):
        resumen = entorno.ciclo.registrar(1, ejecucion.id, numero, orden, kits)

    assert resumen.escuelas[0] == AvanceEscuela(UNO, 0, True)
    assert resumen.escuelas[0].faltan == 100
    assert entregados(entorno, ejecucion.id).count(0) == 1


def prueba_registrar_mas_de_lo_que_falta_se_rechaza_sin_cambiar_nada() -> None:
    """Lo que falta descuenta lo entregado en las otras paradas del ciclo pero no lo que ya tenía esta parada."""
    entorno = Entorno()
    primera = entorno.ejecutar()
    entorno.ciclo.registrar(1, primera.id, *parada_de(primera, TRES.amie), 120)
    segunda = entorno.ejecutar()
    numero, orden = parada_de(segunda, TRES.amie)
    entorno.ciclo.registrar(1, segunda.id, numero, orden, 50)
    antes = (entregados(entorno, 1), entregados(entorno, 2))

    with pytest.raises(EntregaInvalida, match="^Los kits entregados no pueden superar los 180 que le faltan a la escuela en el ciclo.$"):
        entorno.ciclo.registrar(1, segunda.id, numero, orden, 181)

    assert (entregados(entorno, 1), entregados(entorno, 2)) == antes
    assert entorno.ciclo.registrar(1, segunda.id, numero, orden, 180).escuelas[2] == AvanceEscuela(TRES, 300, True)


def prueba_solo_el_dueno_registra_en_su_ejecucion() -> None:
    """Otro proveedor recibe que la ejecución no existe y nada cambia, igual que con un id desconocido."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()

    for usuario_id, identificador in ((2, ejecucion.id), (1, 99)):
        with pytest.raises(EjecucionInexistente, match=f"^no existe la ejecución {identificador}$"):
            entorno.ciclo.registrar(usuario_id, identificador, 1, 1, 10)

    assert set(entregados(entorno, ejecucion.id)) == {None}


def prueba_una_parada_que_no_existe_se_rechaza() -> None:
    """Una ruta o un orden fuera de la ejecución responden que la parada no existe."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()

    for numero, orden in ((1, 9), (5, 1), (1, 0)):
        with pytest.raises(ParadaInexistente, match=f"^no existe la parada {orden} de la ruta {numero}$"):
            entorno.ciclo.registrar(1, ejecucion.id, numero, orden, 10)

    assert set(entregados(entorno, ejecucion.id)) == {None}


def prueba_iniciar_un_ciclo_devuelve_toda_la_demanda_y_conserva_el_historial() -> None:
    """El ciclo nuevo arranca sin entregas; las del anterior siguen guardadas pero su ejecución ya no se edita."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()
    entorno.ciclo.registrar(1, ejecucion.id, *parada_de(ejecucion, UNO.amie), 100)

    nuevo = entorno.ciclo.iniciar(1)

    assert nuevo.ciclo == Ciclo(2, 2, INICIO)
    assert (nuevo.kits_entregados, nuevo.escuelas_completas) == (0, 0)
    assert entorno.ciclos.entregadas(1) == {UNO.amie: 100}
    with pytest.raises(CicloCerrado, match=f"^{CICLO_CERRADO}$"):
        entorno.ciclo.registrar(1, ejecucion.id, *parada_de(ejecucion, UNO.amie), 0)
    assert entorno.ciclos.entregadas(1) == {UNO.amie: 100}
    assert entorno.cerrojos == [1, 1, 1]


def prueba_cada_proveedor_tiene_su_propio_ciclo() -> None:
    """El nuevo ciclo de un proveedor no cambia el del otro."""
    entorno = Entorno()
    entorno.ciclo.resumen(1)
    entorno.ciclo.resumen(2)

    entorno.ciclo.iniciar(1)

    assert (entorno.ciclo.resumen(1).ciclo.numero, entorno.ciclo.resumen(2).ciclo.numero) == (2, 1)


def prueba_sin_entregas_la_ejecucion_planifica_lo_mismo_que_antes_y_queda_en_el_ciclo() -> None:
    """Un proveedor sin entregas obtiene el mismo plan que sin ciclo; la ejecución queda en su ciclo vigente."""
    entorno = Entorno()
    sin_ciclo = EjecutarRuteo(RepositorioFijo((UNO, DOS, TRES)), FuenteFija(), RepositorioEjecucionesMemoria(), DEPOSITO, velocidades())

    ejecucion = entorno.ejecutar()

    assert ejecucion.ciclo_id == 1
    assert ejecucion.rutas == sin_ciclo.ejecutar(Escenario(), ACO, usuario_id=1).rutas
    assert entorno.ejecuciones.obtener(1) == ejecucion


def prueba_la_replanificacion_toma_solo_lo_que_falta_del_ciclo() -> None:
    """Tras entregar parte de una escuela y completar otra, la siguiente ejecución planifica lo que falta y omite la completa."""
    entorno = Entorno()
    primera = entorno.ejecutar()
    entorno.ciclo.registrar(1, primera.id, *parada_de(primera, UNO.amie), 30)
    entorno.ciclo.registrar(1, primera.id, *parada_de(primera, DOS.amie), 200)

    segunda = entorno.ejecutar()

    assert kits_planificados(segunda) == {UNO.amie: 70, TRES.amie: 300}
    assert segunda.ciclo_id == 1


def prueba_las_entregas_de_otro_proveedor_no_descuentan() -> None:
    """Cada proveedor descuenta solo sus entregas."""
    entorno = Entorno()
    ajena = entorno.ejecutar(usuario_id=2)
    entorno.ciclo.registrar(2, ajena.id, *parada_de(ajena, UNO.amie), 100)

    assert kits_planificados(entorno.ejecutar(usuario_id=1)) == {UNO.amie: 100, DOS.amie: 200, TRES.amie: 300}


def prueba_las_pospuestas_llevan_los_kits_que_faltan() -> None:
    """Una escuela parcial que queda aislada se pospone con lo que le falta, no con su demanda completa."""
    vias = RepositorioViasMemoria()
    vias.forzar(A, "CERRADA")
    entorno = Entorno(vias=vias)
    primera = entorno.ejecutar()
    entorno.ciclo.registrar(1, primera.id, *parada_de(primera, TRES.amie), 120)
    entorno.cambiar_fuente(FuenteFija(inaccesibles=(3,)))

    segunda = entorno.ejecutar()

    cerrados = (ViaEjecucion(A, "corredor id-a", "CERRADA"),)
    assert segunda.pospuestas == (Pospuesta(replace(TRES, demanda=180), 180, cerrados),)
    assert kits_planificados(segunda) == {UNO.amie: 100, DOS.amie: 200}


def prueba_si_todas_estan_completas_no_ejecuta_y_pide_un_ciclo_nuevo() -> None:
    """Con todo entregado falla con el detalle exacto sin guardar nada; tras iniciar otro ciclo vuelve a planificar todo."""
    entorno = Entorno()
    primera = entorno.ejecutar()
    for escuela in (UNO, DOS, TRES):
        entorno.ciclo.registrar(1, primera.id, *parada_de(primera, escuela.amie), escuela.demanda)

    with pytest.raises(CicloCompleto, match=f"^{CICLO_COMPLETO}$"):
        entorno.ejecutar()
    assert list(entorno.ejecuciones.ejecuciones) == [1]

    entorno.ciclo.iniciar(1)
    nueva = entorno.ejecutar()
    assert (nueva.ciclo_id, kits_planificados(nueva)) == (2, {UNO.amie: 100, DOS.amie: 200, TRES.amie: 300})
