"""Hand-built synthetic instance shared by the tests.

Node 0 is the depot and nodes 1..4 are schools. Distances are asymmetric and
travel times are distance / 10 (a constant 10 m/s), so every expected value in
the tests can be checked by hand.
"""

from __future__ import annotations

import numpy as np

from pae_routing.instance import Instance

H7 = 7 * 3600  # 07:00 in seconds from midnight

TINY_DIST = (
    (0, 1000, 2000, 3000, 4000),
    (1100, 0, 1500, 2500, 3500),
    (2100, 1600, 0, 1200, 2200),
    (3100, 2600, 1300, 0, 1000),
    (4100, 3600, 2300, 1100, 0),
)

WIDE_WINDOW_END = H7 + 9 * 3600  # 16:00, wide enough for any tiny route


def tiny_dist() -> np.ndarray:
    return np.array(TINY_DIST, dtype=float)


def make_tiny_instance(**overrides) -> Instance:
    """Build the tiny instance; keyword overrides replace any parameter.

    Defaults: service 10 min, Q=3, K=1, D=2 (max 2 routes), departure and window
    start at 07:00, window end at 07:30.
    """
    dist = overrides.pop("dist", tiny_dist())
    time = overrides.pop("time", dist / 10.0)
    params = {
        "service_time": 600.0,
        "max_stops": 3,
        "vehicles": 1,
        "working_days": 2,
        "departure": float(H7),
        "window_start": float(H7),
        "window_end": float(H7 + 1800),
    }
    params.update(overrides)
    return Instance.from_matrices(dist, time, **params)
