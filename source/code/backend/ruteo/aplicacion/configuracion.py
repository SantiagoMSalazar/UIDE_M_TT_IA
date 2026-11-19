"""Caso de uso: la configuración vigente de la planificación que fija el especialista TI y usan las ejecuciones."""
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext

from ruteo.aplicacion.puertos import RepositorioConfiguracion
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import Configuracion, con_aco_publicado, con_dias_habiles


class GestionarConfiguracion:
    def __init__(
        self, repositorio: RepositorioConfiguracion, en_exclusiva: Callable[[], AbstractContextManager] = nullcontext,
    ) -> None:
        """Recibe el repositorio y la unidad de trabajo exclusiva que hace atómico cada cambio."""
        self._repositorio = repositorio
        self._en_exclusiva = en_exclusiva

    def obtener(self) -> Configuracion:
        """Devuelve la configuración guardada o, si no hay, la de 15 días hábiles con los ParametrosAco por defecto."""
        return self._repositorio.obtener() or Configuracion()

    def fijar_dias_habiles(self, dias: int) -> Configuracion:
        """Valida y guarda los días hábiles del ciclo sin tocar ACO ni la comparación; devuelve la configuración vigente."""
        with self._en_exclusiva():
            configuracion = con_dias_habiles(self.obtener(), dias)
            self._repositorio.guardar(configuracion)
            return configuracion

    def publicar_aco(self, parametros: ParametrosAco, comparacion_id: int) -> Configuracion:
        """Publica los parámetros de ACO de la comparación como vigentes, con semilla 0, sin tocar los días; devuelve la configuración vigente."""
        with self._en_exclusiva():
            configuracion = con_aco_publicado(self.obtener(), parametros, comparacion_id)
            self._repositorio.guardar(configuracion)
            return configuracion
