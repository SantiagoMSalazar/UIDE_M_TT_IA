"""Shared solution evaluator: the single source of truth for every algorithm.

A solution is a sequence of routes. A route is a sequence of school node
indices (1..N); the depot (node 0) is implicit at its start and end and must
not appear inside it. Every non-empty route is one vehicle-day.

Time model (clock values in seconds from midnight):

- the vehicle leaves the depot at ``instance.departure``;
- arrival at a stop = previous service end (or the departure) + travel time;
- service start = max(arrival, window start); service end = start + service time;
- a route is time-feasible when every service end <= window end;
- the return leg to the depot is not time constrained, but its distance counts.

Functions on single routes assume valid school indices; ``evaluate_solution``
validates everything and lists each violation explicitly. All hot paths use the
instance's nested-tuple matrices (``dist_rows``/``time_rows``), not pandas.
"""

from __future__ import annotations

import operator
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from .config import format_clock

if TYPE_CHECKING:
    from .instance import Instance

DEPOT = 0
INF = float("inf")
TIME_EPS = 1e-6  # seconds of tolerance on the window end

Route = Sequence[int]
Solution = Iterable[Route]


class ViolationKind(StrEnum):
    MISSING_SCHOOL = "missing_school"
    DUPLICATE_SCHOOL = "duplicate_school"
    UNKNOWN_NODE = "unknown_node"
    CAPACITY_EXCEEDED = "capacity_exceeded"
    TIME_WINDOW = "time_window"
    TOO_MANY_ROUTES = "too_many_routes"
    UNREACHABLE_ARC = "unreachable_arc"


@dataclass(frozen=True)
class Violation:
    kind: ViolationKind
    message: str
    route: int | None = None  # index of the route in the solution
    node: int | None = None  # offending node index
    arc: tuple[int, int] | None = None  # offending (from, to) arc


@dataclass(frozen=True)
class RouteSchedule:
    nodes: tuple[int, ...]
    arrival: tuple[float, ...]
    start: tuple[float, ...]
    end: tuple[float, ...]
    return_arrival: float  # back at the depot (not time constrained)
    distance: float  # metres, depot legs included
    travel_time: float  # seconds of driving, return leg included
    feasible: bool  # every service end <= window end


@dataclass(frozen=True)
class EvaluationResult:
    total_distance: float  # metres
    total_travel_time: float  # seconds of driving (service and waiting excluded)
    routes_used: int  # non-empty routes
    feasible: bool
    violations: tuple[Violation, ...]
    route_distances: tuple[float, ...]  # one per input route, empty routes = 0

    @property
    def total_distance_km(self) -> float:
        return self.total_distance / 1000.0

    def violation_counts(self) -> dict[ViolationKind, int]:
        counts: dict[ViolationKind, int] = {}
        for violation in self.violations:
            counts[violation.kind] = counts.get(violation.kind, 0) + 1
        return counts


# --- single routes -----------------------------------------------------------------


def route_distance(instance: Instance, route: Route) -> float:
    """Road distance in metres, including the legs from and back to the depot."""
    d = instance.dist_rows
    prev = DEPOT
    total = 0.0
    for node in route:
        total += d[prev][node]
        prev = node
    return total + d[prev][DEPOT] if prev != DEPOT else 0.0  # empty route costs 0


def route_travel_time(instance: Instance, route: Route) -> float:
    """Driving time in seconds, including the legs from and back to the depot."""
    t = instance.time_rows
    prev = DEPOT
    total = 0.0
    for node in route:
        total += t[prev][node]
        prev = node
    return total + t[prev][DEPOT] if prev != DEPOT else 0.0


def route_schedule(instance: Instance, route: Route) -> RouteSchedule:
    """Arrival, service start and service end at every stop."""
    nodes = tuple(operator.index(x) for x in route)
    d, t = instance.dist_rows, instance.time_rows
    window_start, service = instance.window_start, instance.service_time
    clock = instance.departure
    prev = DEPOT
    arrival: list[float] = []
    start: list[float] = []
    end: list[float] = []
    distance = travel = 0.0
    for node in nodes:
        leg = t[prev][node]
        distance += d[prev][node]
        travel += leg
        arrive = clock + leg
        begin = arrive if arrive > window_start else window_start
        clock = begin + service
        arrival.append(arrive)
        start.append(begin)
        end.append(clock)
        prev = node
    if nodes:
        distance += d[prev][DEPOT]
        travel += t[prev][DEPOT]
        clock += t[prev][DEPOT]
    limit = instance.window_end + TIME_EPS
    return RouteSchedule(
        nodes=nodes,
        arrival=tuple(arrival),
        start=tuple(start),
        end=tuple(end),
        return_arrival=clock,
        distance=distance,
        travel_time=travel,
        feasible=all(e <= limit for e in end),
    )


def is_route_time_feasible(instance: Instance, route: Route) -> bool:
    """True when every service on the route ends by the window end."""
    t = instance.time_rows
    window_start, service = instance.window_start, instance.service_time
    limit = instance.window_end + TIME_EPS
    clock = instance.departure
    prev = DEPOT
    for node in route:
        arrive = clock + t[prev][node]
        clock = (arrive if arrive > window_start else window_start) + service
        if clock > limit:  # also catches inf from an unreachable arc
            return False
        prev = node
    return True


def is_route_feasible(instance: Instance, route: Route) -> bool:
    """Q respected, time windows respected and every arc (return included) reachable."""
    if len(route) > instance.max_stops:
        return False
    if not is_route_time_feasible(instance, route):
        return False
    if len(route) == 0:
        return True
    # Forward travel times were checked above; the return time and all distances remain.
    return instance.time_rows[route[-1]][DEPOT] < INF and route_distance(instance, route) < INF


def _label(instance: Instance, node: int) -> str:
    return f"{node} ({instance.node_ids[node]})"


def _scan_route(
    instance: Instance, nodes: Sequence[int], route_index: int | None, violations: list[Violation]
) -> tuple[float, float]:
    """One pass: distance, travel time, unreachable arcs and the first late stop."""
    if not nodes:
        return 0.0, 0.0
    d, t = instance.dist_rows, instance.time_rows
    window_start, service = instance.window_start, instance.service_time
    limit = instance.window_end + TIME_EPS
    clock = instance.departure
    prev = DEPOT
    distance = travel = 0.0
    timing = True  # stops after the first late stop or an unreachable forward arc
    for position, node in enumerate(nodes):
        arc_d, arc_t = d[prev][node], t[prev][node]
        distance += arc_d
        travel += arc_t
        if arc_d == INF or arc_t == INF:
            violations.append(_unreachable(instance, route_index, prev, node))
            timing = False
        elif timing:
            arrive = clock + arc_t
            begin = arrive if arrive > window_start else window_start
            clock = begin + service
            if clock > limit:
                late = len(nodes) - position
                violations.append(
                    Violation(
                        ViolationKind.TIME_WINDOW,
                        f"route {route_index}: service at node {_label(instance, node)} (stop {position + 1}) "
                        f"ends at {format_clock(clock, precise=True)}, after the window end "
                        f"{format_clock(instance.window_end, precise=True)}; {late} stop(s) end late",
                        route=route_index,
                        node=node,
                    )
                )
                timing = False
        prev = node
    arc_d, arc_t = d[prev][DEPOT], t[prev][DEPOT]
    distance += arc_d
    travel += arc_t
    if arc_d == INF or arc_t == INF:
        violations.append(_unreachable(instance, route_index, prev, DEPOT))
    return distance, travel


def _unreachable(instance: Instance, route_index: int | None, origin: int, target: int) -> Violation:
    return Violation(
        ViolationKind.UNREACHABLE_ARC,
        f"route {route_index}: no road connection from node {_label(instance, origin)} "
        f"to node {_label(instance, target)}",
        route=route_index,
        node=origin,
        arc=(origin, target),
    )


def _capacity(instance: Instance, route_index: int | None, stops: int) -> Violation:
    return Violation(
        ViolationKind.CAPACITY_EXCEEDED,
        f"route {route_index}: {stops} stops exceed Q={instance.max_stops}",
        route=route_index,
    )


def check_route(instance: Instance, route: Route, route_index: int | None = None) -> list[Violation]:
    """Capacity, reachability and time-window violations of one valid route."""
    nodes = [operator.index(x) for x in route]
    violations: list[Violation] = []
    if len(nodes) > instance.max_stops:
        violations.append(_capacity(instance, route_index, len(nodes)))
    _scan_route(instance, nodes, route_index, violations)
    return violations


# --- whole solutions ---------------------------------------------------------------


def _as_node(item: Any) -> int | None:
    if isinstance(item, bool):
        return None
    try:
        return operator.index(item)
    except TypeError:
        return None


def evaluate_solution(instance: Instance, solution: Solution) -> EvaluationResult:
    """Cost and validate a full solution, listing every violation."""
    n_nodes = instance.n_nodes
    violations: list[Violation] = []
    visits: dict[int, list[int]] = {}
    route_distances: list[float] = []
    total_distance = total_time = 0.0
    routes_used = 0

    for r, route in enumerate(solution):
        raw = list(route)
        if raw:
            routes_used += 1
        nodes: list[int] = []
        for item in raw:
            node = _as_node(item)
            if node is None or not 1 <= node < n_nodes:
                if node is None:
                    reason = f"{item!r} is not an integer node index"
                elif node == DEPOT:
                    reason = "the depot (node 0) must not appear inside a route"
                else:
                    reason = f"node {node} is not a school index (valid: 1..{n_nodes - 1})"
                violations.append(Violation(ViolationKind.UNKNOWN_NODE, f"route {r}: {reason}", route=r, node=node))
                continue
            nodes.append(node)
            visits.setdefault(node, []).append(r)
        if len(raw) > instance.max_stops:
            violations.append(_capacity(instance, r, len(raw)))
        distance, travel = _scan_route(instance, nodes, r, violations)
        route_distances.append(distance)
        total_distance += distance
        total_time += travel

    for node in sorted(visits):
        routes = visits[node]
        if len(routes) > 1:
            violations.append(
                Violation(
                    ViolationKind.DUPLICATE_SCHOOL,
                    f"node {_label(instance, node)} is visited {len(routes)} times (routes {routes})",
                    node=node,
                )
            )
    for node in range(1, n_nodes):
        if node not in visits:
            violations.append(
                Violation(ViolationKind.MISSING_SCHOOL, f"node {_label(instance, node)} is never visited", node=node)
            )
    if routes_used > instance.max_routes:
        violations.append(
            Violation(
                ViolationKind.TOO_MANY_ROUTES,
                f"{routes_used} routes exceed the maximum of {instance.max_routes} "
                f"(K={instance.vehicles} x D={instance.working_days})",
            )
        )

    return EvaluationResult(
        total_distance=total_distance,
        total_travel_time=total_time,
        routes_used=routes_used,
        feasible=not violations,
        violations=tuple(violations),
        route_distances=tuple(route_distances),
    )
