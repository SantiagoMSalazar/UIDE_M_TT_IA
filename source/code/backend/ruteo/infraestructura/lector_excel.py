"""Adaptador que lee las instituciones de la primera hoja de un Excel."""
from pathlib import Path

from openpyxl import load_workbook

from ruteo.aplicacion.importar_instituciones import COLUMNAS, ErrorImportacion, normalizar


def leer_filas(ruta: str | Path) -> list[dict[str, object]]:
    """Devuelve cada fila no vacía con las columnas requeridas y su número en la hoja."""
    libro = load_workbook(ruta, read_only=True, data_only=True)
    try:
        filas = libro.worksheets[0].iter_rows(values_only=True)
        encabezados = [normalizar(valor) for valor in next(filas, ())]
        faltantes = [nombre for nombre in COLUMNAS.values() if normalizar(nombre) not in encabezados]
        if faltantes:
            raise ErrorImportacion(f"Faltan columnas en el Excel: {', '.join(faltantes)}")
        indices = {clave: encabezados.index(normalizar(nombre)) for clave, nombre in COLUMNAS.items()}
        return [
            {"numero": numero, **{clave: valores[indice] for clave, indice in indices.items()}}
            for numero, valores in enumerate(filas, start=2)
            if any(valor is not None for valor in valores)
        ]
    finally:
        libro.close()
