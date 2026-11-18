"""Prueba de osrm/servir.sh con osrm-customize y osrm-routed simulados: sigue sirviendo si falla el recalculo y revive osrm-routed."""
import os
import shutil
import signal
import subprocess
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "osrm" / "servir.sh"

pytestmark = [
    pytest.mark.integracion,
    pytest.mark.skipif(
        os.name == "nt" or shutil.which("sh") is None or not SCRIPT.exists(),
        reason="requiere sh de POSIX, /proc y source/code/osrm/servir.sh",
    ),
]

ROUTED = '#!/bin/sh\necho $$ >> "$PRUEBA/routed.pids"\nexec sleep 600\n'
CUSTOMIZE = """#!/bin/sh
velocidades=$(cat "$3" 2>/dev/null | tr '\\n' ' ')
echo "$(cat "$1.geometry")|${velocidades:-base}" >> "$PRUEBA/customize.log"
case "$velocidades" in *9,9,0*) exit 1;; esac
echo modificada > "$1.geometry"
"""


def esperar(condicion, segundos: float = 30) -> None:
    """Sondea la condición hasta que se cumpla o falla al agotar el tiempo."""
    limite = time.monotonic() + segundos
    while not condicion():
        assert time.monotonic() < limite, "se agotó la espera"
        time.sleep(0.2)


def leer(ruta: Path) -> str:
    """Devuelve el texto del archivo o vacío si no existe."""
    return ruta.read_text() if ruta.exists() else ""


def vivo(pid: int) -> bool:
    """Indica si el proceso existe y no es un zombi."""
    estado = Path(f"/proc/{pid}/stat")
    return estado.exists() and estado.read_text().rsplit(")", 1)[1].split()[0] != "Z"


@pytest.fixture
def servicio(tmp_path):
    """Arranca servir.sh con los binarios simulados y lo detiene junto con sus osrm-routed al terminar."""
    for nombre, texto in (("osrm-routed", ROUTED), ("osrm-customize", CUSTOMIZE)):
        binario = tmp_path / "bin" / nombre
        binario.parent.mkdir(exist_ok=True)
        binario.write_text(texto)
        binario.chmod(0o755)
    (tmp_path / "datos").mkdir()
    (tmp_path / "velocidades").mkdir()
    (tmp_path / "datos" / "ecuador.osrm.geometry").write_text("base\n")
    entorno = os.environ | {
        "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}", "PRUEBA": str(tmp_path),
        "OSRM_DATOS": str(tmp_path / "datos"), "OSRM_VELOCIDADES": str(tmp_path / "velocidades"),
    }
    proceso = subprocess.Popen(["sh", str(SCRIPT)], env=entorno)
    try:
        yield tmp_path
    finally:
        proceso.terminate()
        proceso.wait(timeout=10)
        for pid in leer(tmp_path / "routed.pids").split():
            if vivo(int(pid)):
                os.kill(int(pid), signal.SIGKILL)


def pedir(directorio: Path, csv: str, version: str) -> None:
    """Deja en el volumen compartido el archivo de velocidades y la versión pedida, como el backend."""
    (directorio / "velocidades" / "velocidades.csv").write_text(csv)
    (directorio / "velocidades" / "version").write_text(version)


def pids(directorio: Path) -> list[int]:
    """Devuelve los pid de cada osrm-routed arrancado, en orden."""
    return [int(pid) for pid in leer(directorio / "routed.pids").split()]


def prueba_si_falla_osrm_customize_vuelve_a_las_ultimas_velocidades_y_sigue_sirviendo(servicio) -> None:
    """Restaura la geometría base, recustomiza con la última versión aplicada, reinicia osrm-routed y no marca la versión fallida."""
    aplicada, registro = servicio / "datos" / "velocidades_aplicadas", servicio / "customize.log"
    esperar(lambda: len(pids(servicio)) == 1)
    pedir(servicio, "1,2,0\n", "buena")
    esperar(lambda: leer(aplicada) == "buena" and len(pids(servicio)) == 2)

    pedir(servicio, "9,9,0\n", "mala")
    esperar(lambda: len(pids(servicio)) == 3)
    time.sleep(5)

    assert leer(aplicada) == "buena"
    assert leer(registro).splitlines() == ["base|1,2,0 ", "base|9,9,0 ", "base|1,2,0 "]
    assert [vivo(pid) for pid in pids(servicio)] == [False, False, True]


def prueba_reinicia_osrm_routed_si_deja_de_correr(servicio) -> None:
    """Si osrm-routed muere solo, el bucle lo vuelve a arrancar."""
    esperar(lambda: len(pids(servicio)) == 1)

    os.kill(pids(servicio)[0], signal.SIGKILL)
    esperar(lambda: len(pids(servicio)) == 2)

    assert vivo(pids(servicio)[1])
