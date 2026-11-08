"""Road distance and travel time matrices from the OSRM ``table`` service.

The public OSRM demo server limits request size and rate, so the full
``n x n`` matrix is assembled from blocks of at most ``block_size`` sources by
``block_size`` destinations (at most ``2 * block_size`` coordinates per
request), with throttling, retries and a local cache keyed by a hash of the
coordinates. Unroutable pairs (``null`` in the response) are stored as ``inf``.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import requests

logger = logging.getLogger(__name__)

USER_AGENT = "pae-routing-thesis/0.1"
OSRM_ATTRIBUTION = (
    "Road network data (c) OpenStreetMap contributors, available under the Open Database "
    "License (ODbL) 1.0, https://www.openstreetmap.org/copyright. "
    "Routing by OSRM (Open Source Routing Machine), https://project-osrm.org."
)

Coordinate = tuple[float, float]  # (lat, lon)


class OsrmError(RuntimeError):
    """The OSRM service refused a request or returned an unusable answer."""


@dataclass(frozen=True)
class OsrmSettings:
    base_url: str = "https://router.project-osrm.org"
    profile: str = "driving"
    block_size: int = 50
    max_coordinates_per_request: int = 100
    min_interval_s: float = 1.0
    timeout_s: float = 60.0
    max_retries: int = 5
    backoff_base_s: float = 2.0
    backoff_max_s: float = 60.0
    user_agent: str = USER_AGENT

    def __post_init__(self) -> None:
        if self.block_size < 1:
            raise ValueError("block_size must be at least 1")
        if 2 * self.block_size > self.max_coordinates_per_request:
            raise ValueError(
                f"block_size={self.block_size} can produce {2 * self.block_size} coordinates per "
                f"request, above the limit of {self.max_coordinates_per_request}"
            )
        if self.max_retries < 0 or self.min_interval_s < 0 or self.timeout_s <= 0:
            raise ValueError("max_retries and min_interval_s must be >= 0 and timeout_s > 0")
        object.__setattr__(self, "base_url", self.base_url.rstrip("/"))

    @property
    def source_url(self) -> str:
        return f"{self.base_url}/table/v1/{self.profile}"

    def backoff(self, attempt: int) -> float:
        return min(self.backoff_base_s * (2**attempt), self.backoff_max_s)


@dataclass(frozen=True, eq=False)
class TravelMatrices:
    """Asymmetric matrices: ``distance`` in metres, ``duration`` in seconds."""

    distance: np.ndarray
    duration: np.ndarray
    snap_distance: np.ndarray | None = None  # metres from each input point to the road
    metadata: dict[str, Any] = field(default_factory=dict)
    from_cache: bool = False

    def unreachable_pairs(self) -> list[tuple[int, int]]:
        """Off-diagonal (origin, destination) pairs without a finite route."""
        bad = ~(np.isfinite(self.distance) & np.isfinite(self.duration))
        np.fill_diagonal(bad, False)
        return [(int(i), int(j)) for i, j in zip(*np.nonzero(bad))]


# --- request planning ----------------------------------------------------------


def plan_chunks(n: int, block_size: int) -> list[tuple[tuple[int, ...], tuple[int, ...]]]:
    """Split the ``n x n`` matrix into (sources, destinations) blocks.

    Every (source, destination) pair is covered by exactly one block.
    """
    blocks = [tuple(range(start, min(start + block_size, n))) for start in range(0, n, block_size)]
    return [(sources, destinations) for sources in blocks for destinations in blocks]


def build_table_url(
    base_url: str,
    profile: str,
    coordinates: Sequence[Coordinate],
    sources: Sequence[int],
    destinations: Sequence[int],
) -> str:
    """Table service URL; OSRM expects ``lon,lat`` order."""
    points = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in coordinates)
    src = ";".join(str(i) for i in sources)
    dst = ";".join(str(i) for i in destinations)
    return (
        f"{base_url.rstrip('/')}/table/v1/{profile}/{points}"
        f"?sources={src}&destinations={dst}&annotations=distance,duration"
    )


def coordinates_hash(coordinates: Sequence[Coordinate]) -> str:
    text = ";".join(f"{float(lat):.6f},{float(lon):.6f}" for lat, lon in coordinates)
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def _request_layout(
    sources: tuple[int, ...], destinations: tuple[int, ...]
) -> tuple[list[int], list[int], list[int]]:
    """Nodes sent in one request plus source and destination positions in it."""
    if sources == destinations:
        positions = list(range(len(sources)))
        return list(sources), positions, positions
    nodes = list(sources) + list(destinations)
    return nodes, list(range(len(sources))), list(range(len(sources), len(nodes)))


# --- HTTP ----------------------------------------------------------------------


class _Throttle:
    def __init__(self, min_interval: float, clock: Callable[[], float], sleep: Callable[[float], None]):
        self._min_interval = min_interval
        self._clock = clock
        self._sleep = sleep
        self._last: float | None = None

    def wait(self) -> None:
        if self._last is not None:
            remaining = self._min_interval - (self._clock() - self._last)
            if remaining > 0:
                self._sleep(remaining)
        self._last = self._clock()


def _retry_after(response: Any) -> float:
    try:
        return max(float(response.headers.get("Retry-After", 0)), 0.0)
    except (TypeError, ValueError):
        return 0.0


def _error_detail(response: Any) -> str:
    try:
        payload = response.json()
        return f"{payload.get('code', '?')}: {payload.get('message', '')}"
    except ValueError:
        return str(getattr(response, "text", ""))[:200]


def _request_json(session: Any, url: str, settings: OsrmSettings, throttle: _Throttle, sleep) -> dict:
    headers = {"User-Agent": settings.user_agent}
    attempts = settings.max_retries + 1
    last_error = "no attempt made"
    for attempt in range(attempts):
        throttle.wait()
        try:
            response = session.get(url, headers=headers, timeout=settings.timeout_s)
        except (requests.Timeout, requests.ConnectionError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            delay = settings.backoff(attempt)
        else:
            status = response.status_code
            if status == 200:
                try:
                    payload = response.json()
                except ValueError as exc:
                    raise OsrmError(f"OSRM returned invalid JSON: {exc}") from exc
                if payload.get("code") != "Ok":
                    raise OsrmError(f"OSRM returned {_error_detail(response)}")
                return payload
            if status == 429 or status >= 500:
                last_error = f"HTTP {status}"
                delay = min(max(_retry_after(response), settings.backoff(attempt)), settings.backoff_max_s)
            else:
                raise OsrmError(f"OSRM request failed with HTTP {status} ({_error_detail(response)})")
        if attempt < attempts - 1:
            logger.warning(
                "OSRM request failed (%s); retrying in %.1f s (attempt %d of %d)",
                last_error, delay, attempt + 1, attempts,
            )
            sleep(delay)
    raise OsrmError(f"OSRM request failed after {attempts} attempts; last error: {last_error}")


def _block(payload: dict, key: str, rows: int, cols: int) -> np.ndarray:
    values = payload.get(key)
    if values is None:
        raise OsrmError(f"OSRM response has no '{key}' annotation")
    block = np.array([[np.inf if v is None else float(v) for v in row] for row in values], dtype=float)
    if block.shape != (rows, cols):
        raise OsrmError(f"OSRM '{key}' block has shape {block.shape}, expected {(rows, cols)}")
    return block


def fetch_matrices(
    coordinates: Sequence[Coordinate],
    settings: OsrmSettings,
    *,
    session: Any = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    labels: Sequence[str] | None = None,
) -> TravelMatrices:
    """Fetch the full matrices from OSRM, block by block."""
    points = [(float(lat), float(lon)) for lat, lon in coordinates]
    n = len(points)
    if n == 0:
        raise ValueError("at least one coordinate is required")
    distance = np.full((n, n), np.nan)
    duration = np.full((n, n), np.nan)
    snap = np.full(n, np.nan)
    chunks = plan_chunks(n, settings.block_size)
    throttle = _Throttle(settings.min_interval_s, clock, sleep)
    own_session = session is None
    if own_session:
        session = requests.Session()
    try:
        for k, (sources, destinations) in enumerate(chunks, start=1):
            nodes, src_pos, dst_pos = _request_layout(sources, destinations)
            url = build_table_url(settings.base_url, settings.profile, [points[i] for i in nodes], src_pos, dst_pos)
            logger.info("OSRM table request %d/%d (%d x %d)", k, len(chunks), len(sources), len(destinations))
            payload = _request_json(session, url, settings, throttle, sleep)
            index = np.ix_(sources, destinations)
            distance[index] = _block(payload, "distances", len(sources), len(destinations))
            duration[index] = _block(payload, "durations", len(sources), len(destinations))
            for position, node in enumerate(sources):
                waypoints = payload.get("sources") or []
                if position < len(waypoints) and waypoints[position].get("distance") is not None:
                    snap[node] = float(waypoints[position]["distance"])
    finally:
        if own_session:
            session.close()
    if np.isnan(distance).any() or np.isnan(duration).any():
        raise OsrmError("OSRM matrices are incomplete after all requests")
    matrices = TravelMatrices(distance=distance, duration=duration, snap_distance=snap)
    unreachable = matrices.unreachable_pairs()
    if unreachable:
        logger.warning("OSRM reported %d unreachable pair(s), stored as inf", len(unreachable))
    matrices.metadata.update(
        {
            "coordinate_hash": coordinates_hash(points),
            "n_nodes": n,
            "source_url": settings.source_url,
            "base_url": settings.base_url,
            "profile": settings.profile,
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "attribution": OSRM_ATTRIBUTION,
            "units": {"distance": "m", "duration": "s", "snap_distance": "m"},
            "requests": len(chunks),
            "block_size": settings.block_size,
            "unreachable_pairs": len(unreachable),
            "labels": list(labels) if labels is not None else None,
        }
    )
    return matrices


# --- sanitizing ------------------------------------------------------------------


def sanitize_matrices(
    matrices: TravelMatrices, tolerance_m: float = 1.0, tolerance_s: float = 1.0
) -> TravelMatrices:
    """Clamp tiny negative entries to zero and record them in the metadata.

    OSRM can return values such as -0.5 m when two input points snap to the
    same spot of the same road segment. Anything more negative than the
    tolerance is treated as an error. The input matrices are not modified.
    """
    distance = matrices.distance.copy()
    duration = matrices.duration.copy()
    beyond = (distance < -tolerance_m) | (duration < -tolerance_s)
    if beyond.any():
        pairs = [(int(i), int(j)) for i, j in zip(*np.nonzero(beyond))]
        raise OsrmError(
            f"OSRM matrices contain {len(pairs)} negative entries beyond the tolerance "
            f"({tolerance_m} m / {tolerance_s} s), e.g. {pairs[:10]}"
        )
    negative = (distance < 0) | (duration < 0)
    clamped = [
        {"from": int(i), "to": int(j), "distance": float(distance[i, j]), "duration": float(duration[i, j])}
        for i, j in zip(*np.nonzero(negative))
    ]
    if clamped:
        logger.warning("Clamped %d tiny negative OSRM entries to 0: %s", len(clamped), clamped)
        np.maximum(distance, 0.0, out=distance)
        np.maximum(duration, 0.0, out=duration)
    metadata = {**matrices.metadata, "clamped_negative_entries": clamped}
    return TravelMatrices(distance, duration, matrices.snap_distance, metadata, matrices.from_cache)


# --- cache -----------------------------------------------------------------------


def cache_paths(cache_dir: str | Path, coordinates: Sequence[Coordinate], profile: str) -> tuple[Path, Path]:
    stem = f"osrm_{profile}_{coordinates_hash(coordinates)[:16]}"
    cache_dir = Path(cache_dir)
    return cache_dir / f"{stem}.npz", cache_dir / f"{stem}.json"


def save_cache(
    matrices: TravelMatrices, cache_dir: str | Path, coordinates: Sequence[Coordinate]
) -> tuple[Path, Path]:
    """Write the matrices (``.npz``) and their metadata (``.json``) atomically."""
    digest = coordinates_hash(coordinates)
    stored = matrices.metadata.get("coordinate_hash")
    if stored is not None and stored != digest:
        raise ValueError("matrix metadata hash does not match the coordinates being cached")
    metadata = {**matrices.metadata, "coordinate_hash": digest}
    npz_path, json_path = cache_paths(cache_dir, coordinates, metadata["profile"])
    npz_path.parent.mkdir(parents=True, exist_ok=True)
    snap = matrices.snap_distance if matrices.snap_distance is not None else np.array([])
    tmp_npz = npz_path.with_suffix(".npz.tmp")
    with tmp_npz.open("wb") as handle:
        np.savez_compressed(
            handle,
            distance=matrices.distance,
            duration=matrices.duration,
            snap_distance=snap,
            coordinates=np.array(coordinates, dtype=float),
        )
    os.replace(tmp_npz, npz_path)
    tmp_json = json_path.with_suffix(".json.tmp")
    tmp_json.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp_json, json_path)
    return npz_path, json_path


def load_cache(
    cache_dir: str | Path, coordinates: Sequence[Coordinate], settings: OsrmSettings
) -> TravelMatrices | None:
    """Return the cached matrices, or ``None`` when absent, stale or unreadable."""
    npz_path, json_path = cache_paths(cache_dir, coordinates, settings.profile)
    if not (npz_path.exists() and json_path.exists()):
        return None
    try:
        metadata = json.loads(json_path.read_text(encoding="utf-8"))
        expected = {
            "coordinate_hash": coordinates_hash(coordinates),
            "profile": settings.profile,
            "base_url": settings.base_url,
        }
        mismatched = [key for key, value in expected.items() if metadata.get(key) != value]
        if mismatched:
            logger.info("Ignoring cache %s: %s differ", json_path.name, ", ".join(mismatched))
            return None
        with np.load(npz_path) as data:
            distance = np.array(data["distance"], dtype=float)
            duration = np.array(data["duration"], dtype=float)
            snap = np.array(data["snap_distance"], dtype=float) if "snap_distance" in data.files else None
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        logger.warning("Ignoring unreadable cache %s: %s", npz_path.name, exc)
        return None
    n = len(coordinates)
    if distance.shape != (n, n) or duration.shape != (n, n):
        logger.warning("Ignoring cache %s: unexpected shape %s", npz_path.name, distance.shape)
        return None
    if snap is not None and snap.shape != (n,):
        snap = None
    return TravelMatrices(distance, duration, snap, metadata, from_cache=True)


def get_matrices(
    coordinates: Sequence[Coordinate],
    settings: OsrmSettings,
    cache_dir: str | Path,
    *,
    labels: Sequence[str] | None = None,
    refresh: bool = False,
    session: Any = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> TravelMatrices:
    """Cached matrices when the coordinate hash matches, otherwise fetch and cache.

    The returned matrices are sanitized (see ``sanitize_matrices``).
    """
    points = [(float(lat), float(lon)) for lat, lon in coordinates]
    if not refresh:
        cached = load_cache(cache_dir, points, settings)
        if cached is not None:
            logger.info("Using cached OSRM matrices (%s)", cached.metadata.get("fetched_at"))
            return sanitize_matrices(cached)
    matrices = fetch_matrices(points, settings, session=session, sleep=sleep, clock=clock, labels=labels)
    npz_path, _ = save_cache(matrices, cache_dir, points)  # the cache keeps the raw OSRM answer
    logger.info("Cached OSRM matrices in %s", npz_path)
    return sanitize_matrices(matrices)
