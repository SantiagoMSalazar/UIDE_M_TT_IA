"""Adaptador que deja las velocidades en el volumen compartido con OSRM y espera a que el servicio las aplique."""
from collections.abc import Callable, Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from time import monotonic, sleep

import httpx
from django.db import connections

from ruteo.aplicacion.puertos import AplicadorVelocidades, ErrorFuenteMatriz
from ruteo.dominio.vias import Fila, csv_velocidades

CLAVE_CERROJO = 911


@contextmanager
def cerrojo_postgres(alias: str = "default") -> Iterator[None]:
    """Toma el cerrojo consultivo de PostgreSQL que serializa las aplicaciones de velocidades y lo suelta al salir."""
    with connections[alias].cursor() as cursor:
        cursor.execute("SELECT pg_advisory_lock(%s)", [CLAVE_CERROJO])
        try:
            yield
        finally:
            cursor.execute("SELECT pg_advisory_unlock(%s)", [CLAVE_CERROJO])


class AplicadorVelocidadesArchivo(AplicadorVelocidades):
    def __init__(
        self, directorio: Path, aplicada: Path, cliente: httpx.Client, espera_s: float,
        cerrojo: Callable[[], AbstractContextManager] = cerrojo_postgres, intervalo_s: float = 1.0,
        dormir: Callable[[float], None] = sleep,
    ) -> None:
        """Recibe el volumen compartido, el archivo de la versión aplicada por OSRM, su cliente, la espera máxima, el cerrojo y el sondeo."""
        self._directorio = directorio
        self._aplicada = aplicada
        self._cliente = cliente
        self._espera_s = espera_s
        self._cerrojo = cerrojo
        self._intervalo_s = intervalo_s
        self._dormir = dormir

    @contextmanager
    def aplicar(self, filas: Sequence[Fila], version: str) -> Iterator[None]:
        """Con el cerrojo tomado escribe el CSV y la versión pedida, espera a que OSRM la aplique y responda, y cede."""
        with self._cerrojo():
            self._escribir("velocidades.csv", csv_velocidades(filas))
            self._escribir("version", version)
            limite = monotonic() + self._espera_s
            while not (self._version_aplicada() == version and self._responde()):
                if monotonic() >= limite:
                    raise ErrorFuenteMatriz(
                        f"OSRM no aplicó las velocidades de las vías en {self._espera_s:g} s; revise el servicio osrm"
                    )
                self._dormir(self._intervalo_s)
            yield

    def _escribir(self, nombre: str, texto: str) -> None:
        """Escribe el archivo de forma atómica: primero un temporal oculto y luego lo renombra."""
        temporal = self._directorio / f".{nombre}.tmp"
        temporal.write_bytes(texto.encode())
        temporal.replace(self._directorio / nombre)

    def _version_aplicada(self) -> str:
        """Lee la versión que OSRM aplicó; sin archivo rige la base vacía."""
        return self._aplicada.read_text().strip() if self._aplicada.exists() else ""

    def _responde(self) -> bool:
        """Indica si osrm-routed atiende peticiones, con cualquier código HTTP."""
        try:
            self._cliente.get("/")
        except httpx.HTTPError:
            return False
        return True
