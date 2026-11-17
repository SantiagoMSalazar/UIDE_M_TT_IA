"""Pruebas de la lectura del Excel de instituciones y del caso de uso de importación."""
from pathlib import Path

import pytest
from openpyxl import Workbook

from ruteo.aplicacion.importar_instituciones import ErrorImportacion, ImportarInstituciones
from ruteo.aplicacion.puertos import Institucion, RepositorioEscuelas
from ruteo.dominio.modelo import Escuela, Punto
from ruteo.infraestructura.lector_excel import leer_filas

ENCABEZADOS = (
    "AMIE", "Nombre de la Institución", "Provincia", "Cantón", "Parroquia", "Sostenimiento", "Latitud", "Longitud"
)


def crear_excel(ruta: Path, encabezados: tuple, *filas: tuple) -> Path:
    """Escribe un libro con una hoja de instituciones."""
    libro = Workbook()
    hoja = libro.active
    hoja.append(encabezados)
    for fila in filas:
        hoja.append(fila)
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
    """Arma una fila leída del Excel con valores por defecto válidos."""
    base = {"amie": amie, "nombre": f"Escuela {amie}", "canton": "IBARRA", "parroquia": "SAN FRANCISCO"}
    return {**base, "numero": numero, "sostenimiento": sostenimiento, "latitud": latitud, "longitud": longitud, **otros}


def prueba_lector_reconoce_encabezados_sin_importar_tildes_mayusculas_ni_espacios(tmp_path: Path) -> None:
    """Los encabezados se comparan normalizados y cada fila conserva su número en la hoja."""
    encabezados = (" amie ", "NOMBRE DE LA  INSTITUCION", "canton", "Parroquia", "sostenimiento", "LATITUD", "Longitud ")
    ruta = crear_excel(
        tmp_path / "i.xlsx", encabezados, ("10H1", "Escuela Uno", "IBARRA", "SAGRARIO", "Fiscal", 0.35, -78.1)
    )

    assert leer_filas(ruta) == [
        {
            "numero": 2, "amie": "10H1", "nombre": "Escuela Uno", "canton": "IBARRA", "parroquia": "SAGRARIO",
            "sostenimiento": "Fiscal", "latitud": 0.35, "longitud": -78.1,
        }
    ]


def prueba_lector_omite_filas_vacias(tmp_path: Path) -> None:
    """Las filas sin ningún valor no son instituciones."""
    ruta = crear_excel(
        tmp_path / "i.xlsx", ENCABEZADOS, ("10H1", "E", "IMBABURA", "IBARRA", "SAGRARIO", "Fiscal", 0.3, -78.1),
        (None,) * 8,
    )

    assert [f["amie"] for f in leer_filas(ruta)] == ["10H1"]


def prueba_lector_reporta_todas_las_columnas_faltantes(tmp_path: Path) -> None:
    """Si faltan columnas se nombran todas en el error."""
    ruta = crear_excel(tmp_path / "i.xlsx", ("AMIE", "Cantón", "Parroquia", "Sostenimiento", "Latitud"))

    with pytest.raises(ErrorImportacion, match=r"^Faltan columnas en el Excel: Nombre de la Institución, Longitud$"):
        leer_filas(ruta)


def prueba_importa_solo_sostenimientos_pae_y_cuenta_por_sostenimiento() -> None:
    """Fiscal, Fiscomisional y Municipal se registran; Particular se cuenta como omitida."""
    repositorio = RepositorioEnMemoria()
    filas = [fila(2, "A"), fila(3, "B", " fiscomisional "), fila(4, "C", "Municipal"), fila(5, "D", "Particular")]

    resultado = ImportarInstituciones(repositorio).ejecutar(filas)

    assert resultado.registradas == {"Fiscal": 1, "Fiscomisional": 1, "Municipal": 1}
    assert resultado.omitidas_no_pae == 1
    assert resultado.problemas == ()
    assert repositorio.registradas[1] == Institucion(
        Escuela("B", "Escuela B", Punto(0.35, -78.12)), "IBARRA", "SAN FRANCISCO", "Fiscomisional"
    )


def prueba_reporta_cada_fila_rechazada_y_no_la_registra() -> None:
    """Coordenadas inválidas, campos vacíos, sostenimiento desconocido y AMIE duplicado se reportan."""
    repositorio = RepositorioEnMemoria()
    filas = [
        fila(2, "A"),
        fila(3, "B", latitud=None),
        fila(4, "C", longitud="abc"),
        fila(5, "D", latitud=-78.1, longitud=0.35),
        fila(6, "", nombre=" "),
        fila(7, "E", "Privado"),
        fila(8, "A"),
    ]

    resultado = ImportarInstituciones(repositorio).ejecutar(filas)

    assert resultado.problemas == (
        "Fila 3: coordenadas inválidas (None, -78.12)",
        "Fila 4: coordenadas inválidas (0.35, 'abc')",
        "Fila 5: coordenadas inválidas (-78.1, 0.35)",
        "Fila 6: faltan valores en AMIE, Nombre de la Institución",
        "Fila 7: sostenimiento desconocido 'Privado'",
        "Fila 8: AMIE 'A' duplicado (ya está en la fila 2)",
    )
    assert resultado.registradas == {"Fiscal": 1}
    assert [i.escuela.amie for i in repositorio.registradas] == ["A"]
