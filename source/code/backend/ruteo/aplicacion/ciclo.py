"""Caso de uso: el ciclo de entregas del proveedor, con los kits entregados por parada y el inicio de un ciclo nuevo."""
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext

from ruteo.aplicacion.puertos import Parada, RepositorioCiclos, RepositorioEjecuciones, RepositorioEscuelas
from ruteo.aplicacion.trazar_geometrias import obtener_visible
from ruteo.dominio.ciclo import CICLO_CERRADO, Ciclo, ResumenCiclo, avance, validar_kits


class ParadaInexistente(Exception):
    pass


class CicloCerrado(Exception):
    pass


class GestionarCiclo:
    def __init__(
        self, ciclos: RepositorioCiclos, ejecuciones: RepositorioEjecuciones, escuelas: RepositorioEscuelas,
        en_exclusiva: Callable[[int], AbstractContextManager] = lambda usuario_id: nullcontext(),
    ) -> None:
        """Recibe los repositorios de ciclos, ejecuciones y escuelas y la unidad de trabajo exclusiva por proveedor que hace atómico cada cambio."""
        self._ciclos = ciclos
        self._ejecuciones = ejecuciones
        self._escuelas = escuelas
        self._en_exclusiva = en_exclusiva

    def resumen(self, usuario_id: int) -> ResumenCiclo:
        """Devuelve el ciclo vigente del proveedor (crea el primero si no tiene) con el avance de cada escuela."""
        return self._resumir(self._ciclos.vigente(usuario_id))

    def iniciar(self, usuario_id: int) -> ResumenCiclo:
        """Inicia un ciclo nuevo del proveedor, con toda la demanda por entregar, y lo devuelve resumido."""
        with self._en_exclusiva(usuario_id):
            return self._resumir(self._ciclos.iniciar(usuario_id))

    def registrar(self, usuario_id: int, ejecucion_id: int, numero: int, orden: int, kits: int) -> ResumenCiclo:
        """Fija los kits entregados en la parada de la ejecución del proveedor, reemplazando lo anterior; lanza EjecucionInexistente si la ejecución no es suya, ParadaInexistente, CicloCerrado si es de un ciclo anterior o EntregaInvalida si pasa de lo que le falta a la escuela sin contar lo que ya tenía la parada."""
        with self._en_exclusiva(usuario_id):
            ejecucion = obtener_visible(self._ejecuciones, ejecucion_id, usuario_id)
            parada = self._parada(ejecucion.rutas, numero, orden)
            ciclo = self._ciclos.vigente(usuario_id)
            if ejecucion.ciclo_id != ciclo.id:
                raise CicloCerrado(CICLO_CERRADO)
            entregadas = self._ciclos.entregadas(ciclo.id)
            demanda = next((e.demanda for e in self._escuelas.listar() if e.amie == parada.escuela.amie), 0)
            otras = entregadas.get(parada.escuela.amie, 0) - (parada.entregados or 0)
            self._ciclos.registrar(ejecucion_id, numero, orden, validar_kits(kits, max(demanda - otras, 0)))
            return self._resumir(ciclo)

    def _resumir(self, ciclo: Ciclo) -> ResumenCiclo:
        """Resume el ciclo con el avance de cada escuela registrada."""
        return ResumenCiclo(ciclo, avance(self._escuelas.listar(), self._ciclos.entregadas(ciclo.id)))

    @staticmethod
    def _parada(rutas, numero: int, orden: int) -> Parada:
        """Devuelve la parada de ese orden (desde 1) en la ruta de ese número o lanza ParadaInexistente."""
        for ruta in rutas:
            if ruta.numero == numero and 1 <= orden <= len(ruta.paradas):
                return ruta.paradas[orden - 1]
        raise ParadaInexistente(f"no existe la parada {orden} de la ruta {numero}")
