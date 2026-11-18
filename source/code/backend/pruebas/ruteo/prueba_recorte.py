"""Pruebas del recorte urbano: el estado de un corredor no se aplica cerca de sus pueblos de paso."""
import pytest

from pruebas.ruteo.prueba_vias import A, B, RepositorioViasMemoria
from ruteo.aplicacion.vias import CalcularVelocidades
from ruteo.dominio.modelo import Punto
from ruteo.dominio.vias import coordenadas_nodos, distancia_km, pares_fuera_de_poblados

PUEBLO = Punto(0.3, -78.2)
KM_POR_GRADO = 111.19492664455873


def al_norte(km: float) -> Punto:
    """Punto a esos kilómetros al norte de PUEBLO por su meridiano."""
    return Punto(PUEBLO.latitud + km / KM_POR_GRADO, PUEBLO.longitud)


def prueba_distancia_haversine_en_kilometros() -> None:
    """Un grado de meridiano mide 111,195 km y un punto está a 0 km de sí mismo."""
    assert distancia_km(PUEBLO, Punto(1.3, -78.2)) == pytest.approx(KM_POR_GRADO, rel=1e-9)
    assert distancia_km(al_norte(1.5), PUEBLO) == pytest.approx(1.5, rel=1e-9)
    assert distancia_km(PUEBLO, PUEBLO) == 0


def prueba_descarta_solo_los_pares_con_ambos_nodos_dentro_del_radio() -> None:
    """Dentro se descarta; con un nodo afuera, del todo afuera o sin coordenadas se conserva, en el orden recibido."""
    tramos = [
        ((1, 2), al_norte(0.5), al_norte(1.0)),
        ((2, 3), al_norte(1.0), al_norte(2.0)),
        ((3, 4), al_norte(2.0), al_norte(3.0)),
        ((5, 6), None, al_norte(0.1)),
    ]

    assert pares_fuera_de_poblados(tramos, [PUEBLO], 1.5) == ((2, 3), (3, 4), (5, 6))


def prueba_un_nodo_justo_en_el_radio_queda_dentro() -> None:
    """La distancia igual al radio cuenta como dentro; un radio apenas menor conserva el par."""
    borde = al_norte(1.5)
    tramos = [((1, 2), al_norte(0.2), borde)]
    radio = distancia_km(PUEBLO, borde)

    assert pares_fuera_de_poblados(tramos, [PUEBLO], radio) == ()
    assert pares_fuera_de_poblados(tramos, [PUEBLO], radio - 1e-9) == ((1, 2),)


def prueba_sin_pueblos_no_se_recorta_nada() -> None:
    """Un corredor sin pueblos de paso (solo puntos sobre la vía) conserva todos sus pares."""
    tramos = [((1, 2), PUEBLO, al_norte(0.1)), ((2, 1), al_norte(0.1), PUEBLO)]

    assert pares_fuera_de_poblados(tramos, [], 1.5) == ((1, 2), (2, 1))


def prueba_dos_pueblos_recortan_cada_uno_su_radio() -> None:
    """Se recorta cerca de cada pueblo; un par con un nodo en el radio de cada pueblo y el tramo entre ambos se conservan."""
    otro = al_norte(2.5)
    tramos = [
        ((1, 2), al_norte(0.2), al_norte(0.5)),
        ((3, 4), al_norte(0.9), al_norte(1.6)),
        ((5, 6), al_norte(2.2), al_norte(2.4)),
        ((7, 8), al_norte(4.5), al_norte(5.5)),
    ]

    assert pares_fuera_de_poblados(tramos, [PUEBLO, otro], 1.5) == ((3, 4), (7, 8))


def prueba_coordenadas_de_nodos_prefieren_las_interiores_de_cada_tramo() -> None:
    """Los extremos de un tramo (punto de paso ajustado) ceden ante la coordenada interior exacta del mismo nodo."""
    exacto, ajustado = Punto(0.31, -78.2), Punto(0.3101, -78.2)
    uno = ([1, 2, 3], [PUEBLO, exacto, al_norte(1)])
    dos = ([2, 4], [ajustado, al_norte(2)])

    esperado = {1: PUEBLO, 2: exacto, 3: al_norte(1), 4: al_norte(2)}
    assert coordenadas_nodos([uno, dos]) == coordenadas_nodos([dos, uno]) == esperado


def repositorio_con_pueblos() -> RepositorioViasMemoria:
    """A cerrado y B parcial comparten el par 2-3; los nodos 1, 2 y 3 están junto al pueblo de A y el 4 lejos."""
    repositorio = RepositorioViasMemoria()
    repositorio.pares = {A: ((1, 2), (2, 3), (3, 4)), B: ((2, 3), (5, 6))}
    repositorio.nodos = {1: PUEBLO, 2: al_norte(0.5), 3: al_norte(1.0), 4: al_norte(3.0), 5: PUEBLO, 6: al_norte(0.1)}
    repositorio.pueblos = {A: (PUEBLO,)}
    repositorio.forzar(A, "CERRADA")
    repositorio.forzar(B, "PARCIALMENTE HABILITADA")
    return repositorio


def prueba_calcular_velocidades_recorta_con_los_pueblos_de_cada_corredor() -> None:
    """A pierde sus pares junto a su pueblo; el par compartido toma la velocidad de B y el pueblo de A no recorta a B."""
    velocidades = CalcularVelocidades(repositorio_con_pueblos(), 12, 1.5).ejecutar()

    assert velocidades.filas == ((2, 3, 12), (3, 4, 0), (5, 6, 12))


def prueba_sin_filas_tras_el_recorte_la_version_es_la_base() -> None:
    """Un cierre que queda entero dentro de su pueblo no produce filas y vuelve a las velocidades base."""
    repositorio = repositorio_con_pueblos()
    repositorio.pares = {A: ((1, 2), (2, 1))}
    repositorio.forzar(B, None)

    velocidades = CalcularVelocidades(repositorio, 12, 1.5).ejecutar()

    assert (velocidades.filas, velocidades.version) == ((), "")
