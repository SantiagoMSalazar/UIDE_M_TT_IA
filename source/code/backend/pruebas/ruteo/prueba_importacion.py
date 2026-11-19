"""Pruebas de la lectura del Excel de instituciones y del caso de uso de importación."""
from pathlib import Path

import pytest
from django.conf import settings
from openpyxl import Workbook

from ruteo.aplicacion.importar_instituciones import ErrorImportacion, ImportarInstituciones
from ruteo.aplicacion.puertos import Institucion, RepositorioEscuelas
from ruteo.dominio.modelo import Escuela, Punto
from ruteo.infraestructura.lector_excel import leer_filas

ENCABEZADOS = (
    "tipo_nodo", "AMIE", "nombre", "canton", "parroquia", "area", "sostenimiento", "lat", "lon", "estudiantes",
    "atendida_pae",
)
EXCEL_DATASET = settings.DIRECTORIO_BD / "datos" / "dataset_final.xlsx"


def crear_excel(ruta: Path, encabezados: tuple, *filas: tuple, hoja: str = "Nodos") -> Path:
    """Escribe un libro con una hoja de portada y la hoja de nodos indicada."""
    libro = Workbook()
    libro.active.title = "Portada"
    nodos = libro.create_sheet(hoja)
    nodos.append(encabezados)
    for fila in filas:
        nodos.append(fila)
    libro.save(ruta)
    return ruta


class RepositorioEnMemoria(RepositorioEscuelas):
    def __init__(self) -> None:
        """Guarda las instituciones registradas en una lista."""
        self.registradas: list[Institucion] = []

    def registrar(self, institucion: Institucion) -> None:
        """Agrega la institución a la lista."""
        self.registradas.append(institucion)

    def listar(self) -> tuple[Escuela, ...]:
        """Devuelve las escuelas registradas."""
        return tuple(i.escuela for i in self.registradas)


def fila(numero: int, amie: str, sostenimiento: str = "Fiscal", latitud=0.35, longitud=-78.12, **otros) -> dict:
    """Arma una fila leída de la hoja Nodos con valores por defecto válidos de una institución PAE."""
    base = {
        "tipo_nodo": "institucion", "amie": amie, "nombre": f"Escuela {amie}", "canton": "IBARRA",
        "parroquia": "SAN FRANCISCO", "estudiantes": 120, "atendida_pae": True,
    }
    return {**base, "numero": numero, "sostenimiento": sostenimiento, "latitud": latitud, "longitud": longitud, **otros}


def prueba_lector_lee_la_hoja_nodos_sin_importar_tildes_mayusculas_ni_espacios(tmp_path: Path) -> None:
    """Se lee la hoja Nodos, los encabezados se comparan normalizados y cada fila conserva su número."""
    encabezados = (
        " TIPO_NODO", "amie ", "Nombre", "Cantón", "PARROQUIA", "Sostenimiento", "LAT", "Lon", "Estudiantes",
        "Atendida_PAE",
    )
    ruta = crear_excel(
        tmp_path / "i.xlsx", encabezados,
        ("institucion", "10H1", "Escuela Uno", "IBARRA", "SAGRARIO", "Fiscal", 0.35, -78.1, 450, True),
    )

    assert leer_filas(ruta) == [
        {
            "numero": 2, "tipo_nodo": "institucion", "amie": "10H1", "nombre": "Escuela Uno", "canton": "IBARRA",
            "parroquia": "SAGRARIO", "sostenimiento": "Fiscal", "latitud": 0.35, "longitud": -78.1,
            "estudiantes": 450, "atendida_pae": True,
        }
    ]


def prueba_lector_omite_filas_vacias(tmp_path: Path) -> None:
    """Las filas sin ningún valor no son nodos."""
    ruta = crear_excel(
        tmp_path / "i.xlsx", ENCABEZADOS,
        ("institucion", "10H1", "E", "IBARRA", "SAGRARIO", "Urbana", "Fiscal", 0.3, -78.1, 10, True),
        (None,) * 11,
    )

    assert [f["amie"] for f in leer_filas(ruta)] == ["10H1"]


def prueba_lector_reporta_todas_las_columnas_faltantes(tmp_path: Path) -> None:
    """Si faltan columnas se nombran todas en el error."""
    ruta = crear_excel(tmp_path / "i.xlsx", ("tipo_nodo", "AMIE", "canton", "parroquia", "sostenimiento", "lat"))

    with pytest.raises(
        ErrorImportacion, match=r"^Faltan columnas en el Excel: nombre, lon, estudiantes, atendida_pae$"
    ):
        leer_filas(ruta)


def prueba_lector_falla_si_no_existe_la_hoja_nodos(tmp_path: Path) -> None:
    """Sin hoja Nodos no hay instituciones que leer."""
    ruta = crear_excel(tmp_path / "i.xlsx", ENCABEZADOS, hoja="Instituciones")

    with pytest.raises(ErrorImportacion, match=r"^El Excel no tiene la hoja Nodos$"):
        leer_filas(ruta)


def prueba_lector_lee_las_310_instituciones_y_la_bodega_del_dataset_versionado() -> None:
    """El Excel versionado trae 310 instituciones, 229 atendidas por el PAE, y una bodega."""
    filas = leer_filas(EXCEL_DATASET)
    instituciones = [f for f in filas if f["tipo_nodo"] == "institucion"]

    assert len(filas) == 311
    assert len(instituciones) == 310
    assert sum(f["atendida_pae"] is True for f in instituciones) == 229


def prueba_registra_las_atendidas_por_el_pae_con_sus_estudiantes_y_cuenta_por_sostenimiento() -> None:
    """Las filas con atendida_pae se registran con sus estudiantes; las demás se cuentan como omitidas."""
    repositorio = RepositorioEnMemoria()
    filas = [
        fila(2, "A"),
        fila(3, "B", " fiscomisional ", estudiantes=4127),
        fila(4, "C", "Municipal", estudiantes=0),
        fila(5, "D", "Particular", atendida_pae=False),
        fila(6, "E", atendida_pae=False),
    ]

    resultado = ImportarInstituciones(repositorio).ejecutar(filas)

    assert resultado.registradas == {"Fiscal": 1, "Fiscomisional": 1, "Municipal": 1}
    assert resultado.omitidas_no_pae == 2
    assert resultado.problemas == ()
    assert repositorio.registradas[1] == Institucion(
        Escuela("B", "Escuela B", Punto(0.35, -78.12)), "IBARRA", "SAN FRANCISCO", "Fiscomisional", 4127
    )
    assert [i.estudiantes for i in repositorio.registradas] == [120, 4127, 0]


def prueba_ignora_los_nodos_que_no_son_instituciones() -> None:
    """La bodega de la hoja Nodos no se registra ni se cuenta."""
    repositorio = RepositorioEnMemoria()
    filas = [fila(2, "BODEGA_IBARRA", None, tipo_nodo="bodega", atendida_pae=False), fila(3, "A")]

    resultado = ImportarInstituciones(repositorio).ejecutar(filas)

    assert resultado.registradas == {"Fiscal": 1}
    assert resultado.omitidas_no_pae == 0
    assert resultado.problemas == ()
    assert [i.escuela.amie for i in repositorio.registradas] == ["A"]


def prueba_reporta_cada_fila_rechazada_y_no_la_registra() -> None:
    """Coordenadas, estudiantes y campos inválidos, sostenimiento desconocido y AMIE duplicado se reportan."""
    repositorio = RepositorioEnMemoria()
    filas = [
        fila(2, "A"),
        fila(3, "B", latitud=None),
        fila(4, "C", longitud="abc"),
        fila(5, "D", latitud=-78.1, longitud=0.35),
        fila(6, "", nombre=" "),
        fila(7, "E", "Privado"),
        fila(8, "A"),
        fila(9, "F", estudiantes=None),
        fila(10, "G", estudiantes=-1),
        fila(11, "H", estudiantes=12.5),
        fila(12, "I", estudiantes="muchos"),
    ]

    resultado = ImportarInstituciones(repositorio).ejecutar(filas)

    assert resultado.problemas == (
        "Fila 3: coordenadas inválidas (None, -78.12)",
        "Fila 4: coordenadas inválidas (0.35, 'abc')",
        "Fila 5: coordenadas inválidas (-78.1, 0.35)",
        "Fila 6: faltan valores en AMIE, nombre",
        "Fila 7: sostenimiento desconocido 'Privado'",
        "Fila 8: AMIE 'A' duplicado (ya está en la fila 2)",
        "Fila 9: estudiantes inválidos None",
        "Fila 10: estudiantes inválidos -1",
        "Fila 11: estudiantes inválidos 12.5",
        "Fila 12: estudiantes inválidos 'muchos'",
    )
    assert resultado.registradas == {"Fiscal": 1}
    assert resultado.omitidas_no_pae == 0
    assert [i.escuela.amie for i in repositorio.registradas] == ["A"]
