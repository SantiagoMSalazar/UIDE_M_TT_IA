"""Pruebas del caso de uso que ejecuta ACO sobre las escuelas registradas."""
from collections.abc import Sequence
from contextlib import contextmanager
from dataclasses import replace

import pytest

from pruebas.ruteo.prueba_vias import A, B, RepositorioViasMemoria
from ruteo.aplicacion.ejecutar_ruteo import EjecutarRuteo, SinEscuelasRegistradas, SinVehiculosDisponibles, flota_disponible
from ruteo.aplicacion.puertos import (
    AplicadorVelocidades, Ejecucion, ErrorFuenteMatriz, ErrorFuenteVias, EscuelasSinAcceso, EstadoOficialVia, FuenteEstadoVias,
    FuenteMatriz, Institucion, Pospuesta, RepositorioEjecuciones, RepositorioEscuelas, VehiculoEjecucion, ViaEjecucion,
)
from ruteo.aplicacion.vias import AplicarVelocidades, CalcularVelocidades, ConsultarVias
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.bodegas import Bodega
from ruteo.dominio.modelo import Escenario, Escuela, Punto
from ruteo.dominio.vehiculos import Vehiculo
from ruteo.dominio.vias import version_velocidades

DEPOSITO = Punto(0.3517, -78.1222)
ESCUELAS = tuple(Escuela(f"10H0000{i}", f"Escuela {i}", Punto(0.3 + i / 100, -78.1)) for i in range(1, 4))


class RepositorioFijo(RepositorioEscuelas):
    def __init__(self, escuelas: tuple[Escuela, ...]) -> None:
        """Guarda las escuelas que devolverá."""
        self._escuelas = escuelas

    def registrar(self, institucion: Institucion) -> None:
        """No se usa en estas pruebas."""
        raise NotImplementedError

    def listar(self) -> tuple[Escuela, ...]:
        """Devuelve las escuelas fijas."""
        return self._escuelas


class FuenteFija(FuenteMatriz):
    def __init__(self, eventos: list | None = None, inaccesibles: tuple[int, ...] = ()) -> None:
        """Registra los puntos pedidos y, si se dan, los eventos y los índices de la primera petición que simulará sin ruta."""
        self.puntos: list[Punto] = []
        self._eventos = [] if eventos is None else eventos
        self._inaccesibles = inaccesibles
        self._aislados: set[Punto] | None = None

    def obtener(self, puntos: Sequence[Punto], version: str = "") -> tuple[list[list[float]], list[list[float]]]:
        """Devuelve 5 km y 10 minutos entre cualquier par de puntos distintos o falla con los índices de los puntos aislados que se pidan."""
        self.puntos = list(puntos)
        self._eventos.append(("matriz", version))
        if self._aislados is None:
            self._aislados = {puntos[i] for i in self._inaccesibles}
        sin_ruta = tuple(i for i, punto in enumerate(puntos) if punto in self._aislados)
        if sin_ruta:
            raise ErrorFuenteMatriz("OSRM no encontró ruta", sin_ruta)
        n = len(puntos)
        return (
            [[0.0 if i == j else 5000.0 for j in range(n)] for i in range(n)],
            [[0.0 if i == j else 600.0 for j in range(n)] for i in range(n)],
        )


class RepositorioEjecucionesMemoria(RepositorioEjecuciones):
    def __init__(self) -> None:
        """Arranca sin ejecuciones guardadas."""
        self.ejecuciones: dict[int, Ejecucion] = {}

    def guardar(self, ejecucion: Ejecucion) -> int:
        """Guarda la ejecución con el siguiente id."""
        identificador = len(self.ejecuciones) + 1
        self.ejecuciones[identificador] = replace(ejecucion, id=identificador)
        return identificador

    def obtener(self, identificador: int) -> Ejecucion | None:
        """Devuelve la ejecución guardada o None."""
        return self.ejecuciones.get(identificador)


class AplicadorMemoria(AplicadorVelocidades):
    def __init__(self, eventos: list) -> None:
        """Registra en la lista dada cada aplicación de velocidades."""
        self._eventos = eventos

    @contextmanager
    def aplicar(self, filas, version):
        """Registra las filas y la versión aplicadas y cuándo se sueltan."""
        self._eventos.append(("aplicar", tuple(filas), version))
        yield
        self._eventos.append("liberar")


def velocidades(vias: RepositorioViasMemoria | None = None, eventos: list | None = None) -> AplicarVelocidades:
    """Aplica en memoria las velocidades de los corredores dados, con 10 km/h para los parciales."""
    return AplicarVelocidades(
        CalcularVelocidades(vias or RepositorioViasMemoria(), 10), AplicadorMemoria([] if eventos is None else eventos)
    )


def prueba_ejecuta_aco_y_devuelve_rutas_factibles_con_cronograma() -> None:
    """Pide la matriz con el depósito primero, resuelve con la capacidad del camión, evalúa y guarda la ejecución con su id."""
    fuente, ejecuciones = FuenteFija(), RepositorioEjecucionesMemoria()
    escuelas = tuple(replace(escuela, demanda=6000) for escuela in ESCUELAS)
    caso = EjecutarRuteo(RepositorioFijo(escuelas), fuente, ejecuciones, DEPOSITO, velocidades())

    resultado = caso.ejecutar(Escenario(capacidad_camion=15000), ParametrosAco(hormigas=3, iteraciones=5))

    assert fuente.puntos == [DEPOSITO, *(escuela.ubicacion for escuela in ESCUELAS)]
    assert resultado.factible is True
    assert resultado.incumplimientos == ()
    assert sorted(parada.escuela.amie for ruta in resultado.rutas for parada in ruta.paradas) == [e.amie for e in ESCUELAS]
    assert [(ruta.numero, ruta.dia, ruta.vehiculo) for ruta in resultado.rutas] == [(1, 1, 1), (2, 1, 2)]
    assert sorted(ruta.carga for ruta in resultado.rutas) == [6000, 12000]
    assert all(ruta.carga == sum(p.kits for p in ruta.paradas) for ruta in resultado.rutas)
    assert resultado.distancia_total_m == sum(ruta.distancia_m for ruta in resultado.rutas) == 25000.0
    assert resultado.escenario == Escenario(capacidad_camion=15000)
    assert resultado.parametros == ParametrosAco(hormigas=3, iteraciones=5)
    assert (resultado.con_capacidad, resultado.pendientes, resultado.pospuestas) == (True, (), ())
    assert resultado.duracion_s >= 0
    assert resultado.id == 1
    assert ejecuciones.obtener(1) == resultado


def prueba_divide_la_escuela_que_no_cabe_en_camiones_distintos_que_suman_su_demanda() -> None:
    """35000 kits con camión de 15000 llegan en 3 rutas distintas (15000, 15000 y 5000) y la otra escuela recibe sus kits."""
    escuelas = (replace(ESCUELAS[0], demanda=35000), replace(ESCUELAS[1], demanda=4000))
    caso = EjecutarRuteo(RepositorioFijo(escuelas), FuenteFija(), RepositorioEjecucionesMemoria(), DEPOSITO, velocidades())

    resultado = caso.ejecutar(Escenario(vehiculos=2, dias_habiles=2), ParametrosAco(hormigas=3, iteraciones=5))

    entregas = [(ruta.numero, p.escuela.amie, p.kits) for ruta in resultado.rutas for p in ruta.paradas]
    divididas = [(numero, kits) for numero, amie, kits in entregas if amie == ESCUELAS[0].amie]
    assert sorted(kits for _, kits in divididas) == [5000, 15000, 15000]
    assert len({numero for numero, _ in divididas}) == 3
    assert [kits for _, amie, kits in entregas if amie == ESCUELAS[1].amie] == [4000]
    assert all(ruta.carga <= 15000 and ruta.dia <= 2 for ruta in resultado.rutas)
    assert (resultado.factible, resultado.pendientes) == (True, ())


def prueba_lo_que_no_cabe_en_vehiculos_por_dias_queda_pendiente_por_escuela() -> None:
    """Con un vehículo y dos días se programan dos rutas; lo que falta entregar queda pendiente y suma la demanda, sin incumplimientos."""
    escuelas = (replace(ESCUELAS[0], demanda=35000), replace(ESCUELAS[1], demanda=4000))
    ejecuciones = RepositorioEjecucionesMemoria()
    caso = EjecutarRuteo(RepositorioFijo(escuelas), FuenteFija(), ejecuciones, DEPOSITO, velocidades())

    resultado = caso.ejecutar(Escenario(vehiculos=1, dias_habiles=2), ParametrosAco(hormigas=3, iteraciones=5))

    assert [(ruta.numero, ruta.dia, ruta.vehiculo) for ruta in resultado.rutas] == [(1, 1, 1), (2, 2, 1)]
    assert resultado.distancia_total_m == sum(ruta.distancia_m for ruta in resultado.rutas)
    assert (resultado.factible, resultado.incumplimientos) == (True, ())
    assert resultado.pendientes and all(p.kits_pendientes > 0 for p in resultado.pendientes)
    assert [p.escuela.amie for p in resultado.pendientes] == sorted(p.escuela.amie for p in resultado.pendientes)
    for escuela in escuelas:
        entregados = sum(p.kits for ruta in resultado.rutas for p in ruta.paradas if p.escuela.amie == escuela.amie)
        pendientes = sum(p.kits_pendientes for p in resultado.pendientes if p.escuela.amie == escuela.amie)
        assert entregados + pendientes == escuela.demanda
    assert ejecuciones.obtener(1) == resultado


def prueba_falla_si_no_hay_escuelas_registradas() -> None:
    """Sin escuelas no hay instancia que resolver."""
    ejecuciones = RepositorioEjecucionesMemoria()
    caso = EjecutarRuteo(RepositorioFijo(()), FuenteFija(), ejecuciones, DEPOSITO, velocidades())

    with pytest.raises(SinEscuelasRegistradas, match="no hay escuelas PAE registradas"):
        caso.ejecutar(Escenario(), ParametrosAco())
    assert ejecuciones.ejecuciones == {}


def prueba_aplica_las_velocidades_antes_de_pedir_la_matriz_y_registra_las_vias() -> None:
    """Pide la matriz con la versión mientras OSRM la mantiene aplicada y guarda la versión y el estado de cada corredor."""
    eventos, vias, ejecuciones = [], RepositorioViasMemoria(), RepositorioEjecucionesMemoria()
    vias.forzar(A, "CERRADA")
    caso = EjecutarRuteo(RepositorioFijo(ESCUELAS), FuenteFija(eventos), ejecuciones, DEPOSITO, velocidades(vias, eventos))

    resultado = caso.ejecutar(Escenario(), ParametrosAco(hormigas=2, iteraciones=2))

    filas = ((1, 2, 0), (2, 1, 0))
    assert eventos == [("aplicar", filas, version_velocidades(filas)), ("matriz", version_velocidades(filas)), "liberar"]
    assert resultado.version_velocidades == version_velocidades(filas)
    assert resultado.vias == (ViaEjecucion(A, "corredor id-a", "CERRADA"), ViaEjecucion(B, "corredor id-b", None))
    assert ejecuciones.obtener(1) == resultado


def prueba_pospone_las_escuelas_sin_acceso_y_planifica_las_alcanzables() -> None:
    """Las escuelas sin ruta con el depósito se posponen con su demanda y los corredores cerrados vigentes; la matriz se vuelve a pedir con las alcanzables bajo las mismas velocidades y la ejecución se guarda sin tratarlas como pendientes."""
    eventos, vias, ejecuciones = [], RepositorioViasMemoria(), RepositorioEjecucionesMemoria()
    vias.forzar(A, "CERRADA")
    vias.forzar(B, "PARCIALMENTE HABILITADA")
    escuelas = tuple(replace(escuela, demanda=100 * i) for i, escuela in enumerate(ESCUELAS, 1))
    fuente = FuenteFija(eventos, inaccesibles=(1, 3))
    caso = EjecutarRuteo(RepositorioFijo(escuelas), fuente, ejecuciones, DEPOSITO, velocidades(vias, eventos))

    resultado = caso.ejecutar(Escenario(), ParametrosAco(hormigas=2, iteraciones=2))

    cerrados = (ViaEjecucion(A, "corredor id-a", "CERRADA"),)
    assert resultado.pospuestas == (Pospuesta(escuelas[0], 100, cerrados), Pospuesta(escuelas[2], 300, cerrados))
    assert fuente.puntos == [DEPOSITO, escuelas[1].ubicacion]
    assert [e[0] if isinstance(e, tuple) else e for e in eventos] == ["aplicar", "matriz", "matriz", "liberar"]
    assert [p.escuela.amie for ruta in resultado.rutas for p in ruta.paradas] == [escuelas[1].amie]
    assert (resultado.factible, resultado.incumplimientos, resultado.pendientes) == (True, (), ())
    assert resultado.distancia_total_m == 10000.0
    assert ejecuciones.obtener(1) == resultado


def prueba_falla_con_las_escuelas_sin_acceso_si_ninguna_es_alcanzable() -> None:
    """Si ninguna escuela tiene ruta con el depósito (o la bodega está aislada) no hay nada que planificar: falla con todas y los corredores cerrados, sin guardar nada."""
    vias, ejecuciones = RepositorioViasMemoria(), RepositorioEjecucionesMemoria()
    vias.forzar(A, "CERRADA")
    vias.forzar(B, "PARCIALMENTE HABILITADA")
    caso = EjecutarRuteo(RepositorioFijo(ESCUELAS), FuenteFija(inaccesibles=(1, 2, 3)), ejecuciones, DEPOSITO, velocidades(vias))

    with pytest.raises(EscuelasSinAcceso, match=r"^las vías cerradas dejan sin acceso por carretera a 3 escuela\(s\)$") as error:
        caso.ejecutar(Escenario(), ParametrosAco())

    assert error.value.escuelas == ESCUELAS
    assert [c.id_ecu911 for c in error.value.corredores_cerrados] == [A]
    assert ejecuciones.ejecuciones == {}


def prueba_sale_de_la_bodega_a_su_hora_y_guarda_el_dueno_y_la_bodega() -> None:
    """Con bodega, la matriz parte de ella, el escenario sale a su hora y la ejecución guarda su dueño y la bodega; cada viaje de 10 min de OSRM dura 11 min 30 s con el 15 % por defecto."""
    fuente, ejecuciones = FuenteFija(), RepositorioEjecucionesMemoria()
    bodega = Bodega(4, "Bodega Otavalo", Punto(0.2343, -78.2611), 6 * 3600, True)
    caso = EjecutarRuteo(RepositorioFijo(ESCUELAS), fuente, ejecuciones, DEPOSITO, velocidades())

    resultado = caso.ejecutar(Escenario(), ParametrosAco(hormigas=2, iteraciones=2), bodega, 7)

    assert fuente.puntos[0] == bodega.ubicacion
    assert resultado.escenario == Escenario(hora_salida_s=6 * 3600)
    assert [p.fin_servicio_s for p in resultado.rutas[0].paradas] == [7 * 3600 + 50 * 60, 8 * 3600 + 21 * 60 + 30, 8 * 3600 + 53 * 60]
    assert (resultado.usuario_id, resultado.bodega) == (7, bodega)
    assert ejecuciones.obtener(1) == resultado


def prueba_cada_ruta_guardada_lleva_su_salida_retrasada_por_el_horario_del_escenario() -> None:
    """Con la bodega a las 06:00, 11 min 30 s a la primera escuela (10 de OSRM + 15 %) e inicio 08:00, la ruta sale a las 07:48:30 y la primera visita termina a las 08:20."""
    ejecuciones = RepositorioEjecucionesMemoria()
    bodega = Bodega(4, "Bodega Otavalo", Punto(0.2343, -78.2611), 6 * 3600, True)
    caso = EjecutarRuteo(RepositorioFijo(ESCUELAS), FuenteFija(), ejecuciones, DEPOSITO, velocidades())
    escenario = Escenario(hora_inicio_visita_s=8 * 3600, hora_limite_servicio_s=15 * 3600)

    resultado = caso.ejecutar(escenario, ParametrosAco(hormigas=2, iteraciones=2), bodega, 7)

    assert resultado.escenario == replace(escenario, hora_salida_s=6 * 3600)
    assert [ruta.salida_s for ruta in resultado.rutas] == [7 * 3600 + 48 * 60 + 30]
    assert [p.fin_servicio_s for p in resultado.rutas[0].paradas] == [8 * 3600 + 20 * 60, 8 * 3600 + 51 * 60 + 30, 9 * 3600 + 23 * 60]
    assert ejecuciones.obtener(1) == resultado


@pytest.mark.parametrize(("velocidad", "margen", "salida", "fines"), [
    (120, 0, 7 * 3600 + 20 * 60, [7 * 3600 + 50 * 60, 8 * 3600 + 20 * 60, 8 * 3600 + 50 * 60]),
    (20, 10, 7 * 3600 + 13 * 60 + 30, [7 * 3600 + 50 * 60, 8 * 3600 + 26 * 60 + 30, 9 * 3600 + 3 * 60]),
])
def prueba_los_horarios_usan_la_velocidad_segura_y_el_margen_del_escenario(velocidad: int, margen: int, salida: int, fines: list) -> None:
    """Con 120 km/h y 0 % los viajes son los 10 min de OSRM, como antes; con 20 km/h y 10 % los 5 km duran 15 min + 10 % = 16 min 30 s; la ejecución guarda ambos valores."""
    ejecuciones = RepositorioEjecucionesMemoria()
    bodega = Bodega(4, "Bodega Otavalo", Punto(0.2343, -78.2611), 6 * 3600, True)
    caso = EjecutarRuteo(RepositorioFijo(ESCUELAS), FuenteFija(), ejecuciones, DEPOSITO, velocidades())
    escenario = Escenario(velocidad_segura_kmh=velocidad, margen_contratiempos_pct=margen)

    resultado = caso.ejecutar(escenario, ParametrosAco(hormigas=2, iteraciones=2), bodega, 7)

    assert resultado.escenario == replace(escenario, hora_salida_s=6 * 3600)
    assert [ruta.salida_s for ruta in resultado.rutas] == [salida]
    assert [p.fin_servicio_s for p in resultado.rutas[0].paradas] == fines
    assert resultado.distancia_total_m == 20000.0
    assert ejecuciones.obtener(1) == resultado


def prueba_la_flota_son_los_vehiculos_disponibles_numerados_1_a_k_por_id() -> None:
    """Toma solo los disponibles, los ordena por id y los numera desde 1 con su nombre, tipo, placa, conductor y capacidad."""
    vehiculos = (
        Vehiculo(7, "Furgón", "Furgón", "IBA-777", "Ana", 9000),
        Vehiculo(2, "Grande", "Camión", "IBA-1234", "Juan", 15000),
        Vehiculo(5, "Parado", "Camión", "IBA-555", "Luis", 20000, disponible=False),
        Vehiculo(9, "Chica", "Camioneta", "IBA-999", "Eva", 6500),
    )

    assert flota_disponible(vehiculos) == (
        VehiculoEjecucion(1, "Grande", "Camión", "IBA-1234", "Juan", 15000),
        VehiculoEjecucion(2, "Furgón", "Furgón", "IBA-777", "Ana", 9000),
        VehiculoEjecucion(3, "Chica", "Camioneta", "IBA-999", "Eva", 6500),
    )


def prueba_sin_vehiculos_disponibles_no_hay_flota() -> None:
    """Sin vehículos, o con todos no disponibles, falla con el detalle exacto."""
    for vehiculos in ((), (Vehiculo(1, "Parado", "Camión", "IBA-555", "Luis", 20000, disponible=False),)):
        with pytest.raises(SinVehiculosDisponibles, match="^Registra al menos un vehículo disponible antes de ejecutar.$"):
            flota_disponible(vehiculos)


def prueba_con_flota_mixta_cada_ruta_lleva_a_lo_sumo_la_capacidad_de_su_vehiculo_y_guarda_la_flota() -> None:
    """Con flota, el escenario tiene un vehículo por miembro con su capacidad, cada ruta cabe en el suyo y la ejecución guarda la copia."""
    flota = (
        VehiculoEjecucion(1, "Grande", "Camión", "IBA-1234", "Juan", 1000),
        VehiculoEjecucion(2, "Chica", "Camioneta", "IBA-999", "Eva", 500),
    )
    escuelas = tuple(replace(e, demanda=d) for e, d in zip(ESCUELAS, (900, 450, 400)))
    ejecuciones = RepositorioEjecucionesMemoria()
    caso = EjecutarRuteo(RepositorioFijo(escuelas), FuenteFija(), ejecuciones, DEPOSITO, velocidades())

    resultado = caso.ejecutar(
        Escenario(vehiculos=9, dias_habiles=2, capacidad_camion=50), ParametrosAco(hormigas=3, iteraciones=5), flota=flota
    )

    assert resultado.escenario == Escenario(2, 2, capacidades=(1000, 500))
    assert (resultado.escenario.velocidad_segura_kmh, resultado.escenario.margen_contratiempos_pct) == (60, 15)
    assert resultado.flota == flota
    assert resultado.rutas and all(ruta.vehiculo in (1, 2) and ruta.dia <= 2 for ruta in resultado.rutas)
    assert all(ruta.carga <= flota[ruta.vehiculo - 1].capacidad_kits for ruta in resultado.rutas)
    assert len({(ruta.dia, ruta.vehiculo) for ruta in resultado.rutas}) == len(resultado.rutas)
    for escuela in escuelas:
        entregados = sum(p.kits for ruta in resultado.rutas for p in ruta.paradas if p.escuela.amie == escuela.amie)
        pendientes = sum(p.kits_pendientes for p in resultado.pendientes if p.escuela.amie == escuela.amie)
        assert entregados + pendientes == escuela.demanda
    assert ejecuciones.obtener(1) == resultado


class FuenteViasEventos(FuenteEstadoVias):
    def __init__(self, eventos: list, estados=(), error: str | None = None) -> None:
        """Registra cada consulta en los eventos y devuelve los estados dados o falla con el mensaje dado."""
        self._eventos, self._estados, self._error = eventos, estados, error

    def consultar(self):
        """Registra la consulta y devuelve los estados o lanza ErrorFuenteVias."""
        self._eventos.append("consultar")
        if self._error:
            raise ErrorFuenteVias(self._error)
        return self._estados


def prueba_refresca_el_estado_del_ecu911_antes_de_aplicar_las_velocidades() -> None:
    """Consulta el ECU 911 y guarda su estado antes de aplicar las velocidades: el cierre recién informado ya rige en la ejecución."""
    eventos, vias, ejecuciones = [], RepositorioViasMemoria(), RepositorioEjecucionesMemoria()
    consultar = ConsultarVias(FuenteViasEventos(eventos, (EstadoOficialVia(A, "corredor a", "CERRADA", "DERRUMBE"),)), vias)
    caso = EjecutarRuteo(
        RepositorioFijo(ESCUELAS), FuenteFija(eventos), ejecuciones, DEPOSITO, velocidades(vias, eventos), consultar_vias=consultar,
    )

    resultado = caso.ejecutar(Escenario(), ParametrosAco(hormigas=2, iteraciones=2))

    filas = ((1, 2, 0), (2, 1, 0))
    assert eventos == ["consultar", ("aplicar", filas, version_velocidades(filas)), ("matriz", version_velocidades(filas)), "liberar"]
    assert resultado.vias == (ViaEjecucion(A, "corredor id-a", "CERRADA"), ViaEjecucion(B, "corredor id-b", None))
    assert len(vias.consultas) == 1
    assert ejecuciones.obtener(1) == resultado


def prueba_si_el_ecu911_falla_ejecuta_con_el_ultimo_estado_guardado() -> None:
    """Un ECU 911 caído no impide ejecutar: no guarda consulta nueva y usa el último estado guardado."""
    eventos, vias, ejecuciones = [], RepositorioViasMemoria(), RepositorioEjecucionesMemoria()
    vias.guardar_consulta([EstadoOficialVia(B, "corredor b", "CERRADA", "SN")])
    consultar = ConsultarVias(FuenteViasEventos(eventos, error="ECU 911 caído"), vias)
    caso = EjecutarRuteo(
        RepositorioFijo(ESCUELAS), FuenteFija(eventos), ejecuciones, DEPOSITO, velocidades(vias, eventos), consultar_vias=consultar,
    )

    resultado = caso.ejecutar(Escenario(), ParametrosAco(hormigas=2, iteraciones=2))

    assert [e[0] if isinstance(e, tuple) else e for e in eventos] == ["consultar", "aplicar", "matriz", "liberar"]
    assert resultado.vias == (ViaEjecucion(A, "corredor id-a", None), ViaEjecucion(B, "corredor id-b", "CERRADA"))
    assert len(vias.consultas) == 1
    assert ejecuciones.obtener(1) == resultado
