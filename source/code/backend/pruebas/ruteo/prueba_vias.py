"""Pruebas del estado de vías: reglas de dominio y casos de uso."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from ruteo.aplicacion.puertos import CorredorVial, ErrorFuenteVias, EstadoOficialVia, FuenteEstadoVias, RepositorioVias
from ruteo.aplicacion.vias import (
    CalcularVelocidades, ConsultarVias, CorredorInexistente, EstadoInvalido, ForzarEstadoVia,
)
from ruteo.dominio.vias import version_velocidades

AHORA = datetime(2026, 11, 17, 12, 0, tzinfo=UTC)
A, B = "id-a", "id-b"


class RepositorioViasMemoria(RepositorioVias):
    def __init__(self, ids=(A, B)) -> None:
        """Arranca con los corredores dados, sin consultas ni forzados."""
        self.corredores = {i: CorredorVial(i, f"corredor {i}", None, None, None, None, ((0.1, -78.1), (0.2, -78.2))) for i in ids}
        self.pares = {A: ((1, 2), (2, 1)), B: ((2, 3), (3, 2))}
        self.nodos = {}
        self.pueblos = {}
        self.consultas = []
        self.registrados = {}

    def centroide_parroquia(self, canton, parroquia):
        """No resuelve parroquias."""
        return None

    def registrar(self, id_ecu911, descripcion, geometria, pares, nodos=(), poblados=(), provincia="IMBABURA") -> None:
        """Guarda el trazado y la provincia en memoria."""
        self.registrados[id_ecu911] = (descripcion, geometria, pares, nodos, poblados, provincia)

    def guardar_consulta(self, estados) -> None:
        """Guarda la consulta con la hora fija AHORA y actualiza el estado oficial de los corredores conocidos."""
        self.consultas.append(tuple(estados))
        for estado in estados:
            self.corredores[estado.id_ecu911] = replace(
                self.corredores[estado.id_ecu911], estado_oficial=estado.estado, observaciones=estado.observaciones, consultado_en=AHORA
            )

    def listar(self):
        """Devuelve los corredores ordenados por id."""
        return tuple(self.corredores[i] for i in sorted(self.corredores))

    def forzar(self, id_ecu911, estado) -> bool:
        """Fija o quita el estado forzado si el corredor existe."""
        if id_ecu911 not in self.corredores:
            return False
        self.corredores[id_ecu911] = replace(self.corredores[id_ecu911], estado_forzado=estado)
        return True

    def tramos(self):
        """Devuelve los pares de nodos de cada corredor con la coordenada conocida de cada nodo."""
        return tuple((i, a, b, self.nodos.get(a), self.nodos.get(b)) for i, pares in sorted(self.pares.items()) for a, b in pares)

    def poblados(self):
        """Devuelve los pueblos de paso de cada corredor."""
        return tuple((i, punto) for i, puntos in sorted(self.pueblos.items()) for punto in puntos)


class FuenteFija(FuenteEstadoVias):
    def __init__(self, estados=(), error: str | None = None) -> None:
        """Devuelve los estados dados o falla con el mensaje dado."""
        self.estados, self.error = estados, error

    def consultar(self):
        """Devuelve los estados o lanza ErrorFuenteVias."""
        if self.error:
            raise ErrorFuenteVias(self.error)
        return self.estados


ESTADOS = (
    EstadoOficialVia(A, "corredor a", "CERRADA", "DERRUMBE"),
    EstadoOficialVia("id-fuera", "fuera del catálogo", "CERRADA", "SN"),
)


def prueba_consulta_guarda_solo_corredores_del_catalogo_y_devuelve_estado_actual() -> None:
    """Filtra los ids fuera del catálogo, guarda la consulta y responde actualizada sin aviso."""
    repositorio = RepositorioViasMemoria()

    estado = ConsultarVias(FuenteFija(ESTADOS), repositorio, lambda: AHORA + timedelta(seconds=5)).ejecutar()

    assert repositorio.consultas == [(ESTADOS[0],)]
    assert (estado.actualizado, estado.aviso, estado.antiguedad_s) == (True, None, 5)
    assert [(c.id_ecu911, c.estado_oficial, c.estado_efectivo) for c in estado.corredores] == [(A, "CERRADA", "CERRADA"), (B, None, None)]


def prueba_consulta_usa_la_ultima_guardada_si_el_ecu911_falla() -> None:
    """Si el servicio falla, no guarda nada y devuelve lo último guardado con su antigüedad y el aviso."""
    repositorio = RepositorioViasMemoria()
    ConsultarVias(FuenteFija(ESTADOS), repositorio, lambda: AHORA).ejecutar()

    estado = ConsultarVias(FuenteFija(error="ECU 911 caído"), repositorio, lambda: AHORA + timedelta(hours=2)).ejecutar()

    assert len(repositorio.consultas) == 1
    assert (estado.actualizado, estado.aviso, estado.antiguedad_s) == (False, "ECU 911 caído", 7200)
    assert estado.corredores[0].estado_oficial == "CERRADA"


def prueba_consulta_sin_historial_no_tiene_antiguedad() -> None:
    """Sin ninguna consulta guardada la antigüedad es None."""
    estado = ConsultarVias(FuenteFija(error="caído"), RepositorioViasMemoria(), lambda: AHORA).ejecutar()

    assert (estado.actualizado, estado.antiguedad_s) == (False, None)


def prueba_forzar_y_quitar_estado() -> None:
    """El forzado cambia el efectivo sin tocar el oficial y al quitarlo vuelve el oficial."""
    repositorio = RepositorioViasMemoria()
    repositorio.guardar_consulta([EstadoOficialVia(A, "a", "HABILITADA", "SN")])
    caso = ForzarEstadoVia(repositorio)

    forzado = caso.forzar(A, "CERRADA")
    quitado = caso.quitar(A)

    assert (forzado.estado_oficial, forzado.estado_forzado, forzado.estado_efectivo) == ("HABILITADA", "CERRADA", "CERRADA")
    assert (quitado.estado_oficial, quitado.estado_forzado, quitado.estado_efectivo) == ("HABILITADA", None, "HABILITADA")


def prueba_forzar_rechaza_estado_invalido_y_corredor_inexistente() -> None:
    """Un estado fuera de los cuatro o un id desconocido fallan sin cambiar nada."""
    repositorio = RepositorioViasMemoria()
    caso = ForzarEstadoVia(repositorio)

    with pytest.raises(EstadoInvalido, match=r"^estado inválido: ABIERTA; use CERRADA, PARCIALMENTE HABILITADA, HABILITADA CON RESTRICCIÓN VEHICULAR o HABILITADA$"):
        caso.forzar(A, "ABIERTA")
    with pytest.raises(CorredorInexistente, match=r"^no existe el corredor id-x$"):
        caso.forzar("id-x", "CERRADA")
    with pytest.raises(CorredorInexistente, match=r"^no existe el corredor id-x$"):
        caso.quitar("id-x")
    assert all(c.estado_forzado is None for c in repositorio.listar())


def prueba_calcular_velocidades_usa_el_estado_efectivo() -> None:
    """Combina tramos guardados y estados efectivos (forzado sobre oficial) en filas y versión."""
    repositorio = RepositorioViasMemoria()
    repositorio.guardar_consulta([EstadoOficialVia(A, "a", "CERRADA", ""), EstadoOficialVia(B, "b", "HABILITADA", "")])
    repositorio.forzar(B, "PARCIALMENTE HABILITADA")

    velocidades = CalcularVelocidades(repositorio, 12).ejecutar()

    assert velocidades.filas == ((1, 2, 0), (2, 1, 0), (2, 3, 12), (3, 2, 12))
    assert velocidades.version == version_velocidades(velocidades.filas)
