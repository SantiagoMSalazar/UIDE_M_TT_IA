"""Adaptador que lee los nodos de la hoja Nodos de un Excel."""
from pathlib import Path

from openpyxl import load_workbook

from ruteo.aplicacion.importar_instituciones import COLUMNAS, HOJA, ErrorImportacion, normalizar


def leer_filas(ruta: str | Path) -> list[dict[str, object]]:
    """Devuelve cada fila no vacía de la hoja Nodos con las columnas requeridas y su número en la hoja."""
    libro = load_workbook(ruta, read_only=True, data_only=True)
    try:
        if HOJA not in libro.sheetnames:
            raise ErrorImportacion(f"El Excel no tiene la hoja {HOJA}")
        filas = libro[HOJA].iter_rows(values_only=True)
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
