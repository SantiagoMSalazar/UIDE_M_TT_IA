"""Adaptador del resolvedor de referencia con OR-Tools Routing: K × D vehículos virtuales, Q escuelas y hora límite de servicio.

Las escuelas que no se pueden atender ni solas quedan fuera del modelo y se agregan como rutas propias para que
`evaluar` las reporte. Los tiempos se redondean hacia arriba, así lo factible para OR-Tools lo es para `evaluar`.
"""
import math

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from ruteo.aplicacion.puertos import ErrorResolvedorReferencia, ResolvedorReferencia
from ruteo.dominio.modelo import Instancia, Ruta


class ResolvedorOrTools(ResolvedorReferencia):
    def __init__(self, limite_segundos: int) -> None:
        """Recibe el tiempo máximo de búsqueda en segundos."""
        self._limite_segundos = limite_segundos

    def resolver(self, instancia: Instancia) -> tuple[Ruta, ...]:
        """Resuelve con PATH_CHEAPEST_ARC y GUIDED_LOCAL_SEARCH y agrega sola cada escuela inalcanzable."""
        escenario = instancia.escenario
        limite = escenario.hora_limite_servicio_s - escenario.hora_salida_s - escenario.tiempo_servicio_s
        tiempos = [[math.ceil(valor) for valor in fila] for fila in instancia.tiempos_s]
        escuelas = range(1, len(instancia.escuelas) + 1)
        nodos = [0, *(nodo for nodo in escuelas if tiempos[0][nodo] <= limite)]
        inalcanzables = tuple((nodo,) for nodo in escuelas if tiempos[0][nodo] > limite)
        gestor = pywrapcp.RoutingIndexManager(len(nodos), escenario.max_rutas, 0)
        modelo = pywrapcp.RoutingModel(gestor)
        distancia = modelo.RegisterTransitMatrix([[round(instancia.distancias_m[i][j]) for j in nodos] for i in nodos])
        modelo.SetArcCostEvaluatorOfAllVehicles(distancia)
        conteo = modelo.RegisterUnaryTransitVector([0] + [1] * (len(nodos) - 1))
        modelo.AddDimension(conteo, 0, escenario.max_escuelas_por_ruta, True, "conteo")
        servicio = [0] + [escenario.tiempo_servicio_s] * (len(nodos) - 1)
        transito = modelo.RegisterTransitMatrix([[tiempos[i][j] + servicio[a] for j in nodos] for a, i in enumerate(nodos)])
        modelo.AddDimension(transito, 0, 10**9, True, "tiempo")
        for indice in range(1, len(nodos)):
            modelo.GetDimensionOrDie("tiempo").CumulVar(gestor.NodeToIndex(indice)).SetMax(limite)
        parametros = pywrapcp.DefaultRoutingSearchParameters()
        parametros.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        parametros.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        parametros.time_limit.FromSeconds(self._limite_segundos)
        solucion = modelo.SolveWithParameters(parametros)
        if solucion is None:
            raise ErrorResolvedorReferencia(
                f"OR-Tools no encontró solución en {self._limite_segundos} s con {escenario.max_rutas} rutas "
                f"de hasta {escenario.max_escuelas_por_ruta} escuelas"
            )
        rutas = (_recorrer(modelo, gestor, solucion, vehiculo, nodos) for vehiculo in range(escenario.max_rutas))
        return tuple(ruta for ruta in rutas if ruta) + inalcanzables


def _recorrer(
    modelo: pywrapcp.RoutingModel, gestor: pywrapcp.RoutingIndexManager, solucion, vehiculo: int, nodos: list[int]
) -> Ruta:
    """Devuelve las escuelas que visita el vehículo, en orden y con su número de nodo en la instancia."""
    ruta, indice = [], solucion.Value(modelo.NextVar(modelo.Start(vehiculo)))
    while not modelo.IsEnd(indice):
        ruta.append(nodos[gestor.IndexToNode(indice)])
        indice = solucion.Value(modelo.NextVar(indice))
    return tuple(ruta)
