import math

import numpy as np
import pytest

from pae_routing.evaluation import (
    ViolationKind,
    check_route,
    evaluate_solution,
    is_route_feasible,
    is_route_time_feasible,
    route_distance,
    route_schedule,
    route_travel_time,
)
from synthetic import H7, WIDE_WINDOW_END, make_tiny_instance, tiny_dist


@pytest.fixture
def tiny():
    return make_tiny_instance()


def kinds(result):
    return [v.kind for v in result.violations]


# --- route level -----------------------------------------------------------


def test_route_distance_includes_both_depot_legs(tiny):
    assert route_distance(tiny, [1, 2]) == pytest.approx(1000 + 1500 + 2100)


def test_route_distance_is_asymmetric(tiny):
    assert route_distance(tiny, [2, 1]) == pytest.approx(2000 + 1600 + 1100)


def test_empty_route_costs_nothing(tiny):
    assert route_distance(tiny, []) == 0.0
    assert route_travel_time(tiny, []) == 0.0


def test_route_travel_time_includes_return_leg(tiny):
    assert route_travel_time(tiny, [1, 2]) == pytest.approx(100 + 150 + 210)


def test_route_schedule_without_waiting(tiny):
    schedule = route_schedule(tiny, [1, 2])
    assert schedule.nodes == (1, 2)
    assert schedule.arrival == pytest.approx((H7 + 100, H7 + 850))
    assert schedule.start == pytest.approx((H7 + 100, H7 + 850))
    assert schedule.end == pytest.approx((H7 + 700, H7 + 1450))
    assert schedule.return_arrival == pytest.approx(H7 + 1660)
    assert schedule.distance == pytest.approx(4600)
    assert schedule.travel_time == pytest.approx(460)
    assert schedule.feasible


def test_route_schedule_waits_for_window_start():
    inst = make_tiny_instance(departure=float(H7 - 3600))
    schedule = route_schedule(inst, [1, 2])
    assert schedule.arrival[0] == pytest.approx(H7 - 3500)
    assert schedule.start[0] == pytest.approx(H7)
    assert schedule.end[0] == pytest.approx(H7 + 600)
    assert schedule.arrival[1] == pytest.approx(H7 + 750)


def test_return_leg_is_not_time_constrained(tiny):
    schedule = route_schedule(tiny, [3, 4])
    assert schedule.end[-1] <= tiny.window_end
    assert schedule.return_arrival > tiny.window_end
    assert schedule.feasible
    assert is_route_feasible(tiny, [3, 4])


def test_service_ending_exactly_at_window_end_is_feasible():
    inst = make_tiny_instance(window_end=float(H7 + 900))
    assert is_route_time_feasible(inst, [3])  # ends exactly at 07:15
    assert not is_route_time_feasible(inst, [4])  # ends at 07:16:40


def test_time_feasibility_checks(tiny):
    assert is_route_time_feasible(tiny, [3, 4])
    assert not is_route_time_feasible(tiny, [1, 2, 3])
    assert is_route_time_feasible(tiny, [])


def test_route_feasibility_combines_capacity_time_and_reachability():
    wide = make_tiny_instance(window_end=float(WIDE_WINDOW_END))
    assert is_route_feasible(wide, [1, 2, 3])
    assert not is_route_feasible(wide, [1, 2, 3, 4])  # Q = 3

    dist = tiny_dist()
    dist[4, 0] = np.inf
    no_return = make_tiny_instance(dist=dist, window_end=float(WIDE_WINDOW_END))
    assert not is_route_feasible(no_return, [4])
    assert is_route_feasible(no_return, [3])


def test_check_route_reports_capacity_and_time():
    inst = make_tiny_instance()
    violations = check_route(inst, [1, 2, 3, 4], route_index=5)
    assert [v.kind for v in violations] == [
        ViolationKind.CAPACITY_EXCEEDED,
        ViolationKind.TIME_WINDOW,
    ]
    assert all(v.route == 5 for v in violations)
    assert violations[1].node == 3


# --- solution level --------------------------------------------------------


def test_feasible_solution(tiny):
    result = evaluate_solution(tiny, [[1, 2], [3, 4]])
    assert result.feasible
    assert result.violations == ()
    assert result.total_distance == pytest.approx(4600 + 8100)
    assert result.total_distance_km == pytest.approx(12.7)
    assert result.total_travel_time == pytest.approx(460 + 810)
    assert result.routes_used == 2
    assert result.route_distances == pytest.approx((4600, 8100))


def test_numpy_routes_are_accepted(tiny):
    result = evaluate_solution(tiny, [np.array([1, 2]), np.array([3, 4])])
    assert result.feasible
    assert result.total_distance == pytest.approx(12700)


def test_empty_routes_are_not_counted(tiny):
    result = evaluate_solution(tiny, [[1, 2], [], [3, 4], []])
    assert result.feasible
    assert result.routes_used == 2


def test_time_window_violation_reports_offending_stop(tiny):
    result = evaluate_solution(tiny, [[1, 2, 3], [4]])
    assert not result.feasible
    assert kinds(result) == [ViolationKind.TIME_WINDOW]
    violation = result.violations[0]
    assert violation.route == 0
    assert violation.node == 3
    assert "S3" in violation.message


def test_capacity_exceeded():
    inst = make_tiny_instance(window_end=float(WIDE_WINDOW_END))
    result = evaluate_solution(inst, [[1, 2, 3, 4]])
    assert not result.feasible
    assert kinds(result) == [ViolationKind.CAPACITY_EXCEEDED]
    assert result.violations[0].route == 0


def test_missing_school(tiny):
    result = evaluate_solution(tiny, [[1, 2], [3]])
    assert not result.feasible
    assert kinds(result) == [ViolationKind.MISSING_SCHOOL]
    assert result.violations[0].node == 4


def test_duplicate_school():
    inst = make_tiny_instance(window_end=float(WIDE_WINDOW_END))
    result = evaluate_solution(inst, [[1, 2], [3, 4, 2]])
    assert not result.feasible
    assert kinds(result) == [ViolationKind.DUPLICATE_SCHOOL]
    assert result.violations[0].node == 2


def test_duplicate_within_one_route():
    inst = make_tiny_instance(window_end=float(WIDE_WINDOW_END))
    result = evaluate_solution(inst, [[1, 1], [2, 3, 4]])
    assert kinds(result) == [ViolationKind.DUPLICATE_SCHOOL]


@pytest.mark.parametrize("bad", [0, 5, -1, 99])
def test_unknown_node(bad):
    inst = make_tiny_instance(window_end=float(WIDE_WINDOW_END))
    result = evaluate_solution(inst, [[1, 2], [3, 4, bad]])
    assert not result.feasible
    unknown = [v for v in result.violations if v.kind is ViolationKind.UNKNOWN_NODE]
    assert len(unknown) == 1
    assert unknown[0].node == bad
    assert unknown[0].route == 1


def test_non_integer_node_is_unknown():
    inst = make_tiny_instance(window_end=float(WIDE_WINDOW_END))
    result = evaluate_solution(inst, [[1, 2], [3, 4, 1.5]])
    unknown = [v for v in result.violations if v.kind is ViolationKind.UNKNOWN_NODE]
    assert len(unknown) == 1
    assert unknown[0].node is None


def test_too_many_routes(tiny):
    result = evaluate_solution(tiny, [[1], [2], [3, 4]])  # max_routes = 1 x 2
    assert not result.feasible
    assert kinds(result) == [ViolationKind.TOO_MANY_ROUTES]
    assert result.routes_used == 3


def test_unreachable_arc_is_reported_once():
    dist = tiny_dist()
    dist[2, 3] = np.inf
    inst = make_tiny_instance(dist=dist, window_end=float(WIDE_WINDOW_END))
    result = evaluate_solution(inst, [[1, 2, 3], [4]])
    assert not result.feasible
    assert kinds(result) == [ViolationKind.UNREACHABLE_ARC]
    assert result.violations[0].arc == (2, 3)
    assert result.violations[0].route == 0
    assert math.isinf(result.total_distance)


def test_time_violation_before_unreachable_arc_is_still_reported():
    dist = tiny_dist()
    dist[3, 0] = np.inf
    inst = make_tiny_instance(dist=dist)
    result = evaluate_solution(inst, [[1, 2, 3], [4]])
    assert sorted(kinds(result)) == sorted(
        [ViolationKind.TIME_WINDOW, ViolationKind.UNREACHABLE_ARC]
    )


def test_empty_solution_reports_every_school_missing(tiny):
    result = evaluate_solution(tiny, [])
    assert not result.feasible
    assert result.routes_used == 0
    assert [v.node for v in result.violations] == [1, 2, 3, 4]
    assert result.total_distance == 0.0
