"""Adaptador del repositorio de la configuración vigente sobre las funciones almacenadas de PostgreSQL."""
from collections.abc import Iterator, Sequence
from contextlib import contextmanager

from django.db import connections, transaction

from ruteo.aplicacion.puertos import RepositorioConfiguracion
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import Configuracion


class RepositorioConfiguracionPostgres(RepositorioConfiguracion):
    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a usar."""
        self._alias = alias

    def _consultar(self, sql: str, parametros: Sequence = ()) -> list[tuple]:
        """Ejecuta la consulta y devuelve todas sus filas."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchall()

    @contextmanager
    def en_exclusiva(self) -> Iterator[None]:
        """Abre una transacción con el cerrojo de la configuración (fn_bloquear_configuracion_ruteo): sus cambios simultáneos esperan turno."""
        with transaction.atomic(using=self._alias):
            self._consultar("SELECT fn_bloquear_configuracion_ruteo()")
            yield

    def obtener(self) -> Configuracion | None:
        """Lee la configuración con su horario de visita, velocidad segura y margen con fn_obtener_configuracion_ruteo_velocidad, o None si no hay fila."""
        filas = self._consultar("SELECT * FROM fn_obtener_configuracion_ruteo_velocidad()")
        if not filas:
            return None
        dias, *aco, comparacion, inicio, fin, velocidad, margen = filas[0]
        return Configuracion(dias, ParametrosAco(*aco), comparacion, inicio, fin, velocidad, margen)

    def guardar(self, configuracion: Configuracion) -> None:
        """Invoca fn_guardar_configuracion_ruteo_velocidad con los días, los parámetros de ACO, la semilla, la comparación, el horario de visita, la velocidad segura y el margen."""
        aco = configuracion.aco
        self._consultar("SELECT fn_guardar_configuracion_ruteo_velocidad(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", [
            configuracion.dias_habiles, aco.hormigas, aco.iteraciones, aco.alfa, aco.beta, aco.rho, aco.p_mejor, aco.semilla,
            configuracion.comparacion, configuracion.hora_inicio_visita_s, configuracion.hora_fin_visita_s,
            configuracion.velocidad_segura_kmh, configuracion.margen_contratiempos_pct,
        ])
