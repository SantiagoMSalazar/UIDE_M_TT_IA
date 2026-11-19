"""Pruebas de integración del comando importar_instituciones sobre PostgreSQL."""
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command
from openpyxl import Workbook

from ruteo.dominio.modelo import Escuela, Punto
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]

ENCABEZADOS = (
    "tipo_nodo", "AMIE", "nombre", "canton", "parroquia", "sostenimiento", "lat", "lon", "estudiantes", "atendida_pae"
)


def importar(*argumentos: str) -> tuple[str, str]:
    """Ejecuta el comando con los argumentos dados y devuelve su salida estándar y de errores."""
    salida, errores = StringIO(), StringIO()
    call_command("importar_instituciones", *argumentos, stdout=salida, stderr=errores)
    return salida.getvalue(), errores.getvalue()


def crear_excel(ruta: Path, *filas: tuple) -> Path:
    """Escribe un libro con la hoja Nodos y las filas dadas."""
    libro = Workbook()
    libro.active.title = "Nodos"
    libro.active.append(ENCABEZADOS)
    for fila in filas:
        libro.active.append(fila)
    libro.save(ruta)
    return ruta


def prueba_sin_ruta_importa_las_229_escuelas_pae_del_dataset_versionado_y_es_idempotente() -> None:
    """El Excel versionado deja 229 escuelas PAE con sus estudiantes; importarlo otra vez no duplica."""
    primera = importar()
    segunda = importar()

    esperado = (
        "Instituciones PAE registradas: 229 (Fiscal 212, Fiscomisional 15, Municipal 2)\n"
        "Filas omitidas por no ser PAE: 81\n"
        "Filas rechazadas: 0\n"
    )
    assert primera == segunda == (esperado, "")
    escuelas = RepositorioEscuelasPostgres().listar()
    assert len(escuelas) == 229
    assert next(e for e in escuelas if e.amie == "10H00240").demanda == 1077
    assert max(e.demanda for e in escuelas) <= 4127


def prueba_actualiza_todos_los_datos_de_una_institucion_existente(tmp_path: Path) -> None:
    """Reimportar un AMIE reemplaza nombre, ubicación y estudiantes."""
    importar(str(crear_excel(
        tmp_path / "a.xlsx", ("institucion", "10H1", "Anterior", "IBARRA", "SAGRARIO", "Fiscal", 0.35, -78.12, 10, True)
    )))

    importar(str(crear_excel(
        tmp_path / "b.xlsx", ("institucion", "10H1", "Nueva", "OTAVALO", "JORDAN", "Municipal", 0.23, -78.26, 75, True)
    )))

    assert RepositorioEscuelasPostgres().listar() == (Escuela("10H1", "Nueva", Punto(0.23, -78.26), 75),)


def prueba_reporta_las_filas_rechazadas_y_registra_las_validas(tmp_path: Path) -> None:
    """Cada fila rechazada aparece en la salida de errores con su motivo."""
    ruta = crear_excel(
        tmp_path / "i.xlsx",
        ("institucion", "10H1", "Escuela Uno", "IBARRA", "SAGRARIO", "Fiscal", 0.35, -78.12, 300, True),
        ("institucion", "10H2", "Escuela Dos", "IBARRA", "SAGRARIO", "Fiscal", None, -78.12, 40, True),
        ("institucion", "10H1", "Escuela Uno bis", "IBARRA", "SAGRARIO", "Municipal", 0.35, -78.12, 300, True),
        ("institucion", "10H3", "Escuela Tres", "IBARRA", "SAGRARIO", "Fiscal", 0.35, -78.12, -5, True),
        ("institucion", "10H4", "Particular", "IBARRA", "SAGRARIO", "Particular", 0.35, -78.12, 20, False),
        ("bodega", "BODEGA", "Bodega", "IBARRA", "SAGRARIO", None, 0.35, -78.12, 0, False),
    )

    salida, errores = importar(str(ruta))

    assert salida == (
        "Instituciones PAE registradas: 1 (Fiscal 1)\nFilas omitidas por no ser PAE: 1\nFilas rechazadas: 3\n"
    )
    assert errores == (
        "Fila 3: coordenadas inválidas (None, -78.12)\nFila 4: AMIE '10H1' duplicado (ya está en la fila 2)\n"
        "Fila 5: estudiantes inválidos -5\n"
    )
    assert RepositorioEscuelasPostgres().listar() == (Escuela("10H1", "Escuela Uno", Punto(0.35, -78.12), 300),)


def prueba_falla_sin_registrar_nada_si_faltan_columnas(tmp_path: Path) -> None:
    """Un Excel sin las columnas requeridas no importa ninguna fila."""
    libro = Workbook()
    libro.active.title = "Nodos"
    libro.active.append(("tipo_nodo", "AMIE", "sostenimiento"))
    libro.active.append(("institucion", "10H1", "Fiscal"))
    libro.save(tmp_path / "i.xlsx")

    with pytest.raises(CommandError, match="^Faltan columnas en el Excel: nombre, canton, parroquia"):
        importar(str(tmp_path / "i.xlsx"))
    assert RepositorioEscuelasPostgres().listar() == ()
