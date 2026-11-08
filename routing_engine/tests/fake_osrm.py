"""In-memory stand-in for the OSRM table service (no network)."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from urllib.parse import parse_qs, urlsplit


class FakeResponse:
    def __init__(self, status_code: int, payload: dict | None = None, headers: dict | None = None):
        self.status_code = status_code
        self._payload = payload
        self.headers = headers or {}
        self.text = json.dumps(payload) if payload is not None else ""

    def json(self) -> dict:
        if self._payload is None:
            raise ValueError("response has no JSON body")
        return self._payload


def default_distance(i: int, j: int) -> float:
    return 0.0 if i == j else float(100 * i + j + 1)


class FakeOsrm:
    """Answers table requests from a node-level function and records each call.

    ``failures`` are emitted (returned or raised) before any real answer, one per
    call, to exercise the retry logic. ``null_pairs`` are (source, destination)
    node pairs answered with ``null`` as OSRM does for unroutable pairs.
    """

    def __init__(
        self,
        coordinates: list[tuple[float, float]],
        distance_fn: Callable[[int, int], float] = default_distance,
        null_pairs: Iterable[tuple[int, int]] = (),
        failures: Iterable[object] = (),
        clock=None,
    ):
        self.index = {f"{lon:.6f},{lat:.6f}": i for i, (lat, lon) in enumerate(coordinates)}
        self.distance_fn = distance_fn
        self.null_pairs = set(null_pairs)
        self.failures = list(failures)
        self.clock = clock
        self.calls: list[dict] = []

    def get(self, url, headers=None, timeout=None):
        parsed = urlsplit(url)
        nodes = [self.index[c] for c in parsed.path.rsplit("/", 1)[-1].split(";")]
        query = parse_qs(parsed.query)
        self.calls.append(
            {
                "url": url,
                "headers": dict(headers or {}),
                "timeout": timeout,
                "n_coordinates": len(nodes),
                "time": self.clock.now if self.clock else None,
            }
        )
        if self.failures:
            failure = self.failures.pop(0)
            if isinstance(failure, BaseException):
                raise failure
            return failure
        assert query["annotations"] == ["distance,duration"]
        sources = [nodes[int(k)] for k in query["sources"][0].split(";")]
        destinations = [nodes[int(k)] for k in query["destinations"][0].split(";")]

        def value(s: int, d: int, scale: float):
            if (s, d) in self.null_pairs:
                return None
            return self.distance_fn(s, d) * scale

        return FakeResponse(
            200,
            {
                "code": "Ok",
                "distances": [[value(s, d, 1.0) for d in destinations] for s in sources],
                "durations": [[value(s, d, 0.1) for d in destinations] for s in sources],
                "sources": [{"distance": 1.5 * s} for s in sources],
                "destinations": [{"distance": 1.5 * d} for d in destinations],
            },
        )


class FakeClock:
    """Monotonic clock whose ``sleep`` advances time instantly."""

    def __init__(self):
        self.now = 0.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds
