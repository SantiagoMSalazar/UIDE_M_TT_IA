"""Pruebas de las reglas de dominio del estado de vías: estado efectivo, tramos, velocidades y versión."""
import hashlib

from ruteo.dominio.vias import estado_efectivo, filas_velocidades, pares_consecutivos, version_velocidades


def prueba_estado_efectivo_prefiere_el_forzado() -> None:
    """El forzado manda; sin forzado vale el oficial; sin ninguno es None."""
    assert estado_efectivo("HABILITADA", "CERRADA") == "CERRADA"
    assert estado_efectivo("PARCIALMENTE HABILITADA", None) == "PARCIALMENTE HABILITADA"
    assert estado_efectivo(None, None) is None


def prueba_pares_consecutivos_en_ambos_sentidos_por_tramo() -> None:
    """Une nodos consecutivos de cada tramo en ambos sentidos, sin repetir, sin lazos y sin cruzar tramos."""
    assert pares_consecutivos([[5, 3, 3, 9], [9, 4]]) == ((3, 5), (3, 9), (4, 9), (5, 3), (9, 3), (9, 4))


def prueba_filas_de_velocidad_por_estado() -> None:
    """CERRADA → 0, parcial y con restricción → velocidad reducida, HABILITADA y sin estado → sin fila."""
    corredores = [
        ("CERRADA", [(1, 2), (2, 1)]),
        ("PARCIALMENTE HABILITADA", [(3, 4)]),
        ("HABILITADA CON RESTRICCIÓN VEHICULAR", [(5, 6)]),
        ("HABILITADA", [(7, 8)]),
        (None, [(9, 10)]),
    ]

    assert filas_velocidades(corredores, 10) == ((1, 2, 0), (2, 1, 0), (3, 4, 10), (5, 6, 10))


def prueba_filas_de_velocidad_ordenadas_y_con_el_estado_mas_restrictivo() -> None:
    """Un par compartido toma la menor velocidad y las filas salen ordenadas sin importar el orden de entrada."""
    uno = [("PARCIALMENTE HABILITADA", [(9, 1), (1, 9)]), ("CERRADA", [(1, 9)])]
    dos = list(reversed(uno))

    assert filas_velocidades(uno, 15) == filas_velocidades(dos, 15) == ((1, 9, 0), (9, 1, 15))


def prueba_version_es_el_sha256_del_csv_de_filas() -> None:
    """La versión es determinista y cambia si cambian las filas."""
    filas = ((1, 2, 0), (3, 4, 10))

    assert version_velocidades(filas) == hashlib.sha256(b"1,2,0\n3,4,10\n").hexdigest()
    assert version_velocidades(filas) != version_velocidades(((1, 2, 0),))
