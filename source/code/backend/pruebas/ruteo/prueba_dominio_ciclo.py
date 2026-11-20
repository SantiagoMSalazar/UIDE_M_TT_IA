"""Pruebas de las reglas de dominio del ciclo de entregas: lo que falta por escuela, las escuelas a planificar y la validación de los kits entregados."""
from dataclasses import replace

import pytest

from ruteo.dominio.ciclo import KITS_INVALIDOS, AvanceEscuela, EntregaInvalida, avance, escuelas_por_entregar, validar_kits
from ruteo.dominio.modelo import Escuela, Punto

UNO, DOS, TRES = (Escuela(f"10H0000{i}", f"Escuela {i}", Punto(0.3 + i / 100, -78.1), 100 * i) for i in range(1, 4))


def prueba_sin_entregas_las_escuelas_a_entregar_son_las_mismas() -> None:
    """Sin entregas registradas en el ciclo no cambia nada, ni siquiera las escuelas sin demanda."""
    escuelas = (UNO, replace(DOS, demanda=0))

    assert escuelas_por_entregar(escuelas, {}) == escuelas


def prueba_con_entregas_la_demanda_es_lo_que_falta_y_las_completas_salen() -> None:
    """La parcial pide lo que falta, la completa y la registrada sin demanda salen, la que recibió de más también y la que no tiene registro sigue igual."""
    escuelas = (UNO, DOS, TRES, replace(UNO, amie="10H9", demanda=0), replace(DOS, amie="10H8", demanda=0))
    entregadas = {UNO.amie: 30, DOS.amie: 200, TRES.amie: 400, "10H9": 0}

    assert escuelas_por_entregar(escuelas, entregadas) == (replace(UNO, demanda=70), escuelas[4])


def prueba_el_avance_por_escuela_dice_lo_entregado_lo_que_falta_y_si_esta_completa() -> None:
    """Completa es la que tiene registro y no le falta nada; lo que falta nunca es negativo."""
    escuelas = (UNO, DOS, TRES, replace(UNO, amie="10H9", demanda=0))

    filas = avance(escuelas, {UNO.amie: 30, DOS.amie: 250})

    assert filas == (
        AvanceEscuela(UNO, 30, True), AvanceEscuela(DOS, 250, True), AvanceEscuela(TRES, 0, False), AvanceEscuela(escuelas[3], 0, False),
    )
    assert [(f.faltan, f.completa) for f in filas] == [(70, False), (0, True), (300, False), (0, False)]


@pytest.mark.parametrize("kits", [-1, 2.5, "3", True, None])
def prueba_los_kits_deben_ser_un_entero_de_cero_en_adelante(kits) -> None:
    """Negativos, decimales, textos, booleanos y nulos se rechazan en el campo kits con el mensaje exacto."""
    with pytest.raises(EntregaInvalida, match=f"^{KITS_INVALIDOS}$") as error:
        validar_kits(kits, 100)

    assert error.value.campo == "kits"


def prueba_los_kits_no_superan_lo_que_le_falta_a_la_escuela() -> None:
    """Se aceptan de 0 hasta lo que falta; uno más se rechaza diciendo cuánto falta."""
    assert (validar_kits(0, 100), validar_kits(100, 100)) == (0, 100)
    with pytest.raises(EntregaInvalida, match="^Los kits entregados no pueden superar los 100 que le faltan a la escuela en el ciclo.$"):
        validar_kits(101, 100)
