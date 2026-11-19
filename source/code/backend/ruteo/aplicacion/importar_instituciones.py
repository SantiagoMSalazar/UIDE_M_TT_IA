"""Caso de uso que importa las instituciones educativas PAE leídas de la hoja Nodos de un Excel."""
import unicodedata
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from ruteo.aplicacion.puertos import Institucion, RepositorioEscuelas
from ruteo.dominio.modelo import Escuela, Punto

HOJA = "Nodos"
TIPO_INSTITUCION = "institucion"
SOSTENIMIENTOS = ("Fiscal", "Fiscomisional", "Municipal", "Particular")
VALORES_VERDADEROS = ("true", "verdadero", "si", "1")
COLUMNAS = {
    "tipo_nodo": "tipo_nodo",
    "amie": "AMIE",
    "nombre": "nombre",
    "canton": "canton",
    "parroquia": "parroquia",
    "sostenimiento": "sostenimiento",
    "latitud": "lat",
    "longitud": "lon",
    "estudiantes": "estudiantes",
    "atendida_pae": "atendida_pae",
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


def leer_estudiantes(valor: object) -> int | None:
    """Devuelve el valor como entero mayor o igual a cero, o None si no lo es."""
    if isinstance(valor, bool):
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return int(numero) if numero.is_integer() and numero >= 0 else None


def es_verdadero(valor: object) -> bool:
    """Indica si la celda marca verdadero, como booleano o como texto."""
    return valor is True or normalizar(valor) in VALORES_VERDADEROS


class ImportarInstituciones:
    def __init__(self, repositorio: RepositorioEscuelas) -> None:
        """Recibe el repositorio donde se registran las escuelas."""
        self._repositorio = repositorio

    def ejecutar(self, filas: Iterable[Mapping[str, object]]) -> ResultadoImportacion:
        """Toma las instituciones de las filas, registra las atendidas por el PAE válidas y reporta cada fila rechazada."""
        registradas: Counter[str] = Counter()
        primera_fila_por_amie: dict[str, int] = {}
        problemas: list[str] = []
        omitidas = 0
        for fila in filas:
            if normalizar(fila["tipo_nodo"]) != TIPO_INSTITUCION:
                continue
            if not es_verdadero(fila["atendida_pae"]):
                omitidas += 1
                continue
            sostenimiento = self._sostenimiento(fila["sostenimiento"])
            problema = self._validar(fila, sostenimiento, primera_fila_por_amie)
            if problema:
                problemas.append(f"Fila {fila['numero']}: {problema}")
                continue
            amie = str(fila["amie"]).strip()
            primera_fila_por_amie[amie] = fila["numero"]
            ubicacion = Punto(float(fila["latitud"]), float(fila["longitud"]))
            escuela = Escuela(amie, str(fila["nombre"]).strip(), ubicacion)
            canton, parroquia = str(fila["canton"]).strip(), str(fila["parroquia"]).strip()
            estudiantes = leer_estudiantes(fila["estudiantes"])
            self._repositorio.registrar(Institucion(escuela, canton, parroquia, sostenimiento, estudiantes))
            registradas[sostenimiento] += 1
        return ResultadoImportacion(dict(registradas), omitidas, tuple(problemas))

    @staticmethod
    def _sostenimiento(valor: object) -> str | None:
        """Devuelve el nombre canónico del sostenimiento o None si no se reconoce."""
        conocidos = {normalizar(nombre): nombre for nombre in SOSTENIMIENTOS}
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
        if leer_estudiantes(fila["estudiantes"]) is None:
            return f"estudiantes inválidos {fila['estudiantes']!r}"
        return None
