"""Adaptador del repositorio de corredores viales sobre las funciones almacenadas de PostgreSQL."""
import json
from collections.abc import Sequence

from django.db import connections

from ruteo.aplicacion.puertos import Coordenadas, CorredorVial, EstadoOficialVia, RepositorioVias
from ruteo.dominio.modelo import Punto
from ruteo.dominio.vias import PROVINCIA_IMBABURA, Par


class RepositorioViasPostgres(RepositorioVias):
    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a usar."""
        self._alias = alias

    def _consultar(self, sql: str, parametros: Sequence = ()) -> list[tuple]:
        """Ejecuta la consulta y devuelve todas sus filas."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchall()

    def centroide_parroquia(self, canton: str, parroquia: str) -> Punto | None:
        """Lee el centro de las escuelas de la parroquia con fn_centroide_parroquia."""
        latitud, longitud = self._consultar("SELECT * FROM fn_centroide_parroquia(%s, %s)", [canton, parroquia])[0]
        return None if latitud is None else Punto(latitud, longitud)

    def registrar(
        self, id_ecu911: str, descripcion: str, geometria: Coordenadas, pares: Sequence[Par],
        nodos: Sequence[tuple[int, Punto]] = (), poblados: Sequence[Punto] = (), provincia: str = PROVINCIA_IMBABURA,
    ) -> None:
        """Invoca fn_registrar_corredor_vial_provincia con la geometría, los pares, los nodos y los pueblos en JSON y la provincia."""
        self._consultar("SELECT fn_registrar_corredor_vial_provincia(%s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s)", [
            id_ecu911, descripcion, json.dumps(geometria), json.dumps(pares),
            json.dumps([(n, p.latitud, p.longitud) for n, p in nodos]), json.dumps([(p.latitud, p.longitud) for p in poblados]),
            provincia,
        ])

    def guardar_consulta(self, estados: Sequence[EstadoOficialVia]) -> None:
        """Invoca fn_guardar_consulta_vias con el estado oficial de cada corredor en JSON."""
        documento = [{"id": e.id_ecu911, "estado": e.estado, "observaciones": e.observaciones} for e in estados]
        self._consultar("SELECT fn_guardar_consulta_vias(%s::jsonb)", [json.dumps(documento)])

    def listar(self) -> tuple[CorredorVial, ...]:
        """Lee los corredores con su provincia con fn_listar_corredores_viales_provincia."""
        filas = self._consultar("SELECT * FROM fn_listar_corredores_viales_provincia()")
        return tuple(
            CorredorVial(*fila[:-2], tuple(tuple(c) for c in json.loads(fila[-2])), fila[-1]) for fila in filas
        )

    def forzar(self, id_ecu911: str, estado: str | None) -> bool:
        """Invoca fn_forzar_estado_corredor y devuelve si el corredor existe."""
        return self._consultar("SELECT fn_forzar_estado_corredor(%s, %s)", [id_ecu911, estado])[0][0]

    def tramos(self) -> tuple[tuple[str, int, int, Punto | None, Punto | None], ...]:
        """Lee los pares de nodos de los corredores y sus coordenadas con fn_listar_tramos_corredores_coordenadas."""
        return tuple(
            (i, desde, hasta, None if a is None else Punto(a, b), None if c is None else Punto(c, d))
            for i, desde, hasta, a, b, c, d in self._consultar("SELECT * FROM fn_listar_tramos_corredores_coordenadas()")
        )

    def poblados(self) -> tuple[tuple[str, Punto], ...]:
        """Lee los pueblos de paso de los corredores con fn_listar_poblados_corredores."""
        return tuple((i, Punto(latitud, longitud)) for i, latitud, longitud in self._consultar("SELECT * FROM fn_listar_poblados_corredores()"))
