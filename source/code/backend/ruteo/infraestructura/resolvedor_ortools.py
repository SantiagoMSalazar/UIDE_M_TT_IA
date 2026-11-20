"""Adaptador del resolvedor de referencia con OR-Tools Routing: K × D vehículos virtuales, carga en kits y hora límite de servicio.

El vehículo virtual i es el turno i (día 1 vehículos 1..K, día 2…) y su capacidad de carga es la del vehículo real de ese turno.

Las escuelas que no se pueden atender ni solas, por tiempo o por kits, quedan fuera del modelo y se agregan como rutas propias para que
`evaluar` las reporte. Los tiempos se redondean hacia arriba, así lo factible para OR-Tools lo es para `evaluar`.

El tiempo se cuenta desde la hora de la bodega. Si alguna escuela se alcanzaría antes del inicio de las visitas, cada vehículo sale libre desde
esa hora y cada escuela tiene como mínimo el inicio, sin holgura entre nodos: la ruta sale más tarde en lugar de esperar.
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
        """Resuelve con PATH_CHEAPEST_ARC y GUIDED_LOCAL_SEARCH y agrega sola cada escuela inalcanzable o que no cabe en el camión."""
        escenario = instancia.escenario
        limite = escenario.hora_limite_servicio_s - escenario.hora_salida_s - escenario.tiempo_servicio_s
        inicio = escenario.hora_inicio_visita_s - escenario.hora_salida_s
        tiempos = [[math.ceil(valor) for valor in fila] for fila in instancia.tiempos_s]
        kits = (0, *instancia.kits)
        escuelas = range(1, len(instancia.escuelas) + 1)
        cabe = {nodo: max(tiempos[0][nodo], inicio) <= limite and kits[nodo] <= escenario.capacidad_camion for nodo in escuelas}
        nodos = [0, *(nodo for nodo in escuelas if cabe[nodo])]
        inalcanzables = tuple((nodo,) for nodo in escuelas if not cabe[nodo])
        gestor = pywrapcp.RoutingIndexManager(len(nodos), escenario.max_rutas, 0)
        modelo = pywrapcp.RoutingModel(gestor)
        distancia = modelo.RegisterTransitMatrix([[round(instancia.distancias_m[i][j]) for j in nodos] for i in nodos])
        modelo.SetArcCostEvaluatorOfAllVehicles(distancia)
        carga = modelo.RegisterUnaryTransitVector([kits[nodo] for nodo in nodos])
        topes = [escenario.capacidad_turno(turno) for turno in range(escenario.max_rutas)]
        modelo.AddDimensionWithVehicleCapacity(carga, 0, topes, True, "carga")
        servicio = [0] + [escenario.tiempo_servicio_s] * (len(nodos) - 1)
        transito = modelo.RegisterTransitMatrix([[tiempos[i][j] + servicio[a] for j in nodos] for a, i in enumerate(nodos)])
        retrasa = any(tiempos[0][nodo] < inicio for nodo in nodos[1:])
        modelo.AddDimension(transito, 0, 10**9, not retrasa, "tiempo")
        for indice in range(1, len(nodos)):
            hora = modelo.GetDimensionOrDie("tiempo").CumulVar(gestor.NodeToIndex(indice))
            hora.SetMax(limite)
            if retrasa:
                hora.SetMin(inicio)
        parametros = pywrapcp.DefaultRoutingSearchParameters()
        parametros.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        parametros.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        parametros.time_limit.FromSeconds(self._limite_segundos)
        solucion = modelo.SolveWithParameters(parametros)
        if solucion is None:
            raise ErrorResolvedorReferencia(
                f"OR-Tools no encontró solución en {self._limite_segundos} s con {escenario.max_rutas} rutas "
                f"de hasta {escenario.capacidad_camion} kits"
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
