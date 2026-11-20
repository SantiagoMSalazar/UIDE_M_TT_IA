"""Caso de uso: la configuración vigente de la planificación que fija el especialista TI y usan las ejecuciones."""
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext

from ruteo.aplicacion.puertos import RepositorioConfiguracion
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import Configuracion, con_aco_publicado, con_cambios


class GestionarConfiguracion:
    def __init__(
        self, repositorio: RepositorioConfiguracion, en_exclusiva: Callable[[], AbstractContextManager] = nullcontext,
    ) -> None:
        """Recibe el repositorio y la unidad de trabajo exclusiva que hace atómico cada cambio."""
        self._repositorio = repositorio
        self._en_exclusiva = en_exclusiva

    def obtener(self) -> Configuracion:
        """Devuelve la configuración guardada o, si no hay, la de 15 días hábiles, horario 07:30–16:00 y los ParametrosAco por defecto."""
        return self._repositorio.obtener() or Configuracion()

    def cambiar(
        self, dias_habiles: int | None = None, hora_inicio_visita_s: int | None = None, hora_fin_visita_s: int | None = None,
    ) -> Configuracion:
        """Valida y guarda los días hábiles y el horario de visita dados, combinados con la vigente, sin tocar ACO ni la comparación; devuelve la configuración vigente."""
        with self._en_exclusiva():
            configuracion = con_cambios(self.obtener(), dias_habiles, hora_inicio_visita_s, hora_fin_visita_s)
            self._repositorio.guardar(configuracion)
            return configuracion

    def publicar_aco(self, parametros: ParametrosAco, comparacion_id: int) -> Configuracion:
        """Publica los parámetros de ACO de la comparación como vigentes, con semilla 0, sin tocar los días; devuelve la configuración vigente."""
        with self._en_exclusiva():
            configuracion = con_aco_publicado(self.obtener(), parametros, comparacion_id)
            self._repositorio.guardar(configuracion)
            return configuracion
