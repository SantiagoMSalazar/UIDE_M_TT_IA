"""Caso de uso que importa las instituciones educativas PAE leídas de un Excel."""
import unicodedata
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from ruteo.aplicacion.puertos import Institucion, RepositorioEscuelas
from ruteo.dominio.modelo import Escuela, Punto

SOSTENIMIENTOS_PAE = ("Fiscal", "Fiscomisional", "Municipal")
SOSTENIMIENTOS_NO_PAE = ("Particular",)
COLUMNAS = {
    "amie": "AMIE",
    "nombre": "Nombre de la Institución",
    "canton": "Cantón",
    "parroquia": "Parroquia",
    "sostenimiento": "Sostenimiento",
    "latitud": "Latitud",
    "longitud": "Longitud",
}
LATITUDES_ECUADOR = (-5.1, 1.7)
LONGITUDES_ECUADOR = (-92.1, -75.1)


class ErrorImportacion(Exception):
    pass


@dataclass(frozen=True, slots=True)
class ResultadoImportacion:
    registradas: dict[str, int]
    omitidas_no_pae: int
    problemas: tuple[str, ...]


def normalizar(texto: object) -> str:
    """Pasa a minúsculas, quita tildes y colapsa los espacios para comparar textos."""
    descompuesto = unicodedata.normalize("NFKD", str(texto or ""))
    return " ".join("".join(c for c in descompuesto if not unicodedata.combining(c)).lower().split())


def leer_coordenada(valor: object, rango: tuple[float, float]) -> float | None:
    """Convierte el valor en número y lo devuelve solo si cae dentro del rango."""
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return numero if rango[0] <= numero <= rango[1] else None


class ImportarInstituciones:
    def __init__(self, repositorio: RepositorioEscuelas) -> None:
        """Recibe el repositorio donde se registran las escuelas."""
        self._repositorio = repositorio

    def ejecutar(self, filas: Iterable[Mapping[str, object]]) -> ResultadoImportacion:
        """Valida cada fila, registra las PAE válidas y reporta cada fila rechazada."""
        registradas: Counter[str] = Counter()
        primera_fila_por_amie: dict[str, int] = {}
        problemas: list[str] = []
        omitidas = 0
        for fila in filas:
            sostenimiento = self._sostenimiento(fila["sostenimiento"])
            if sostenimiento in SOSTENIMIENTOS_NO_PAE:
                omitidas += 1
                continue
            problema = self._validar(fila, sostenimiento, primera_fila_por_amie)
            if problema:
                problemas.append(f"Fila {fila['numero']}: {problema}")
                continue
            amie = str(fila["amie"]).strip()
            primera_fila_por_amie[amie] = fila["numero"]
            ubicacion = Punto(float(fila["latitud"]), float(fila["longitud"]))
            escuela = Escuela(amie, str(fila["nombre"]).strip(), ubicacion)
            canton, parroquia = str(fila["canton"]).strip(), str(fila["parroquia"]).strip()
            self._repositorio.registrar(Institucion(escuela, canton, parroquia, sostenimiento))
            registradas[sostenimiento] += 1
        return ResultadoImportacion(dict(registradas), omitidas, tuple(problemas))

    @staticmethod
    def _sostenimiento(valor: object) -> str | None:
        """Devuelve el nombre canónico del sostenimiento o None si no se reconoce."""
        conocidos = {normalizar(nombre): nombre for nombre in SOSTENIMIENTOS_PAE + SOSTENIMIENTOS_NO_PAE}
        return conocidos.get(normalizar(valor))

    @staticmethod
    def _validar(fila: Mapping[str, object], sostenimiento: str | None, primeras: dict[str, int]) -> str | None:
        """Devuelve el motivo por el que la fila no se puede registrar, o None si es válida."""
        vacios = [COLUMNAS[c] for c in ("amie", "nombre", "canton", "parroquia") if not str(fila[c] or "").strip()]
        if vacios:
            return f"faltan valores en {', '.join(vacios)}"
        if sostenimiento is None:
            return f"sostenimiento desconocido {fila['sostenimiento']!r}"
        latitud = leer_coordenada(fila["latitud"], LATITUDES_ECUADOR)
        longitud = leer_coordenada(fila["longitud"], LONGITUDES_ECUADOR)
        if latitud is None or longitud is None:
            return f"coordenadas inválidas ({fila['latitud']!r}, {fila['longitud']!r})"
        amie = str(fila["amie"]).strip()
        if amie in primeras:
            return f"AMIE {amie!r} duplicado (ya está en la fila {primeras[amie]})"
        return None
