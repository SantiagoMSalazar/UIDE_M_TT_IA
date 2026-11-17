"""Pruebas de integración del comando importar_instituciones sobre PostgreSQL."""
from io import StringIO
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import CommandError, call_command
from openpyxl import Workbook

from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]

EXCEL_IMBABURA = settings.DIRECTORIO_BD / "datos" / "instituciones_educativas_imbabura.xlsx"
ENCABEZADOS = ("AMIE", "Nombre de la Institución", "Cantón", "Parroquia", "Sostenimiento", "Latitud", "Longitud")


def importar(ruta: Path) -> tuple[str, str]:
    """Ejecuta el comando y devuelve su salida estándar y de errores."""
    salida, errores = StringIO(), StringIO()
    call_command("importar_instituciones", str(ruta), stdout=salida, stderr=errores)
    return salida.getvalue(), errores.getvalue()


def prueba_importa_las_229_escuelas_pae_de_imbabura_y_es_idempotente() -> None:
    """El Excel real deja 229 escuelas PAE; importarlo otra vez no duplica."""
    primera = importar(EXCEL_IMBABURA)
    segunda = importar(EXCEL_IMBABURA)

    esperado = (
        "Instituciones PAE registradas: 229 (Fiscal 212, Fiscomisional 15, Municipal 2)\n"
        "Filas omitidas por no ser PAE: 81\n"
        "Filas rechazadas: 0\n"
    )
    assert primera == segunda == (esperado, "")
    assert len(RepositorioEscuelasPostgres().listar()) == 229


def prueba_reporta_las_filas_rechazadas_y_registra_las_validas(tmp_path: Path) -> None:
    """Cada fila rechazada aparece en la salida de errores con su motivo."""
    libro = Workbook()
    libro.active.append(ENCABEZADOS)
    libro.active.append(("10H1", "Escuela Uno", "IBARRA", "SAGRARIO", "Fiscal", 0.35, -78.12))
    libro.active.append(("10H2", "Escuela Dos", "IBARRA", "SAGRARIO", "Fiscal", None, -78.12))
    libro.active.append(("10H1", "Escuela Uno bis", "IBARRA", "SAGRARIO", "Municipal", 0.35, -78.12))
    libro.save(tmp_path / "i.xlsx")

    salida, errores = importar(tmp_path / "i.xlsx")

    assert salida == (
        "Instituciones PAE registradas: 1 (Fiscal 1)\nFilas omitidas por no ser PAE: 0\nFilas rechazadas: 2\n"
    )
    assert errores == (
        "Fila 3: coordenadas inválidas (None, -78.12)\nFila 4: AMIE '10H1' duplicado (ya está en la fila 2)\n"
    )
    assert [e.amie for e in RepositorioEscuelasPostgres().listar()] == ["10H1"]


def prueba_falla_sin_registrar_nada_si_faltan_columnas(tmp_path: Path) -> None:
    """Un Excel sin las columnas requeridas no importa ninguna fila."""
    libro = Workbook()
    libro.active.append(("AMIE", "Sostenimiento"))
    libro.active.append(("10H1", "Fiscal"))
    libro.save(tmp_path / "i.xlsx")

    with pytest.raises(CommandError, match="^Faltan columnas en el Excel: Nombre de la Institución, Cantón, Parroquia"):
        importar(tmp_path / "i.xlsx")
    assert RepositorioEscuelasPostgres().listar() == ()
