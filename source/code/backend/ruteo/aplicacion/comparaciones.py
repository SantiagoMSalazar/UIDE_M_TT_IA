"""Caso de uso: consulta las comparaciones guardadas, traza la mejor corrida de un algoritmo y publica su ACO como configuración vigente."""
from ruteo.aplicacion.comparar_algoritmos import corridas_de, mejor_corrida
from ruteo.aplicacion.configuracion import GestionarConfiguracion
from ruteo.aplicacion.puertos import Comparacion, FuenteGeometria, RepositorioComparaciones, ResumenComparacion
from ruteo.aplicacion.trazar_geometrias import Geometria, trazar_rutas
from ruteo.aplicacion.vias import AplicarVelocidades
from ruteo.dominio.configuracion import Configuracion


class ComparacionInexistente(Exception):
    pass


class ConsultarComparaciones:
    def __init__(
        self, comparaciones: RepositorioComparaciones, configuracion: GestionarConfiguracion, fuente: FuenteGeometria,
        velocidades: AplicarVelocidades,
    ) -> None:
        """Recibe el repositorio de comparaciones, la configuración vigente, la fuente de geometrías y la aplicación de velocidades."""
        self._comparaciones = comparaciones
        self._configuracion = configuracion
        self._fuente = fuente
        self._velocidades = velocidades

    def listar(self) -> tuple[ResumenComparacion, ...]:
        """Resume las comparaciones guardadas de la más nueva a la más vieja."""
        return self._comparaciones.listar()

    def obtener(self, identificador: int) -> Comparacion:
        """Devuelve la comparación o lanza ComparacionInexistente."""
        comparacion = self._comparaciones.obtener(identificador)
        if comparacion is None:
            raise ComparacionInexistente(f"No existe la comparación {identificador}.")
        return comparacion

    def publicada(self) -> int | None:
        """Id de la comparación cuyo ACO es la configuración vigente, o None si no se publicó ninguna."""
        return self._configuracion.obtener().comparacion

    def publicar(self, identificador: int) -> Configuracion:
        """Publica hormigas, iteraciones, alfa, beta, rho y p_mejor de la comparación como configuración vigente y la devuelve."""
        return self._configuracion.publicar_aco(self.obtener(identificador).parametros, identificador)

    def trazar(self, identificador: int, clave: str) -> tuple[Geometria, ...]:
        """Con las velocidades vigentes aplicadas, traza cada ruta de la mejor corrida del algoritmo desde el depósito de la comparación."""
        comparacion = self.obtener(identificador)
        rutas = mejor_corrida(corridas_de(comparacion, clave)).rutas_programadas
        with self._velocidades.aplicadas():
            return trazar_rutas(self._fuente, comparacion.deposito, rutas)
