"""Adaptador del repositorio de ciclos de entregas sobre las funciones almacenadas de PostgreSQL."""
from collections.abc import Iterator, Sequence
from contextlib import contextmanager

from django.db import connections, transaction

from ruteo.aplicacion.puertos import RepositorioCiclos
from ruteo.dominio.ciclo import Ciclo


class RepositorioCiclosPostgres(RepositorioCiclos):
    def __init__(self, alias: str = "default") -> None:
        """Recibe el alias de la conexión de Django a usar."""
        self._alias = alias

    def _consultar(self, sql: str, parametros: Sequence = ()) -> list[tuple]:
        """Ejecuta la consulta y devuelve todas sus filas."""
        with connections[self._alias].cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchall()

    @contextmanager
    def en_exclusiva(self, usuario_id: int) -> Iterator[None]:
        """Abre una transacción con el cerrojo del ciclo del usuario (fn_bloquear_ciclo_usuario): sus registros y su nuevo ciclo esperan turno."""
        with transaction.atomic(using=self._alias):
            self._consultar("SELECT fn_bloquear_ciclo_usuario(%s)", [usuario_id])
            yield

    def vigente(self, usuario_id: int) -> Ciclo:
        """Lee o crea el ciclo vigente con fn_obtener_ciclo_vigente."""
        return Ciclo(*self._consultar("SELECT * FROM fn_obtener_ciclo_vigente(%s)", [usuario_id])[0])

    def iniciar(self, usuario_id: int) -> Ciclo:
        """Crea el ciclo siguiente con fn_iniciar_ciclo_entrega."""
        return Ciclo(*self._consultar("SELECT * FROM fn_iniciar_ciclo_entrega(%s)", [usuario_id])[0])

    def entregadas(self, ciclo_id: int) -> dict[str, int]:
        """Lee los kits entregados por AMIE del ciclo con fn_listar_entregas_ciclo."""
        return {amie: int(kits) for amie, kits in self._consultar("SELECT * FROM fn_listar_entregas_ciclo(%s)", [ciclo_id])}

    def registrar(self, ejecucion_id: int, numero: int, orden: int, kits: int) -> None:
        """Invoca fn_registrar_entrega_parada."""
        self._consultar("SELECT fn_registrar_entrega_parada(%s, %s, %s, %s)", [ejecucion_id, numero, orden, kits])
