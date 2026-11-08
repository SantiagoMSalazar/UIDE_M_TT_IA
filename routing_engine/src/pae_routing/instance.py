"""Immutable problem instance and the command that builds the real one.

Node 0 is the depot and nodes 1..N are schools. ``dist`` (metres) and ``time``
(seconds) are asymmetric ``(N+1) x (N+1)`` matrices where ``inf`` marks an
unreachable pair. Clock values are seconds from midnight.

Run ``uv run python -m pae_routing.instance --config config/base_scenario.toml``
to build the base scenario and print its summary.
"""

from __future__ import annotations

import argparse
import logging
import math
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any

import numpy as np

from .config import format_clock, load_config
from .data import DataValidationError, load_schools
from .evaluation import is_route_feasible, route_schedule
from .matrix import OsrmError, get_matrices

logger = logging.getLogger(__name__)

DEPOT = 0


def _frozen_matrix(values: Any, label: str) -> np.ndarray:
    array = np.array(values, dtype=float)  # always a private copy
    if array.ndim != 2 or array.shape[0] != array.shape[1]:
        raise ValueError(f"{label} matrix must be square, got shape {array.shape}")
    if np.isnan(array).any():
        raise ValueError(f"{label} matrix contains NaN; use inf for unreachable pairs")
    if (array < 0).any():
        raise ValueError(f"{label} matrix contains negative values")
    array.setflags(write=False)
    return array


@dataclass(frozen=True, eq=False)
class Instance:
    dist: np.ndarray  # metres
    time: np.ndarray  # seconds
    service_time: float  # seconds per school
    max_stops: int  # Q, schools per route
    vehicles: int  # K
    working_days: int  # D
    departure: float  # leave the depot, seconds from midnight
    window_start: float  # earliest service start
    window_end: float  # latest service end (the return leg is not constrained)
    node_ids: tuple[str, ...]  # "DEPOT" then AMIE codes
    names: tuple[str, ...]
    cantons: tuple[str, ...]
    parishes: tuple[str, ...]
    lat: np.ndarray
    lon: np.ndarray
    name: str = "instance"
    metadata: Mapping[str, Any] = field(default_factory=dict)
    # Nested tuples of the matrices for fast scalar lookups in pure-Python loops.
    dist_rows: tuple[tuple[float, ...], ...] = field(init=False, repr=False)
    time_rows: tuple[tuple[float, ...], ...] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        dist = _frozen_matrix(self.dist, "distance")
        time = _frozen_matrix(self.time, "time")
        if dist.shape != time.shape:
            raise ValueError(f"distance {dist.shape} and time {time.shape} matrices differ in shape")
        n = dist.shape[0]
        if n < 1:
            raise ValueError("an instance needs at least the depot node")
        set_ = object.__setattr__
        set_(self, "dist", dist)
        set_(self, "time", time)
        for label in ("node_ids", "names", "cantons", "parishes"):
            values = tuple(str(v) for v in getattr(self, label))
            if len(values) != n:
                raise ValueError(f"{label} has {len(values)} entries, expected {n}")
            set_(self, label, values)
        for label in ("lat", "lon"):
            values = np.array(getattr(self, label), dtype=float)
            if values.shape != (n,):
                raise ValueError(f"{label} has shape {values.shape}, expected ({n},)")
            values.setflags(write=False)
            set_(self, label, values)
        if self.max_stops < 1 or self.vehicles < 1 or self.working_days < 1:
            raise ValueError("max_stops, vehicles and working_days must be at least 1")
        if self.service_time < 0:
            raise ValueError("service_time must be non-negative")
        if self.window_start > self.window_end:
            raise ValueError("window_start must not be after window_end")
        set_(self, "metadata", MappingProxyType(dict(self.metadata)))
        set_(self, "dist_rows", tuple(tuple(row) for row in dist.tolist()))
        set_(self, "time_rows", tuple(tuple(row) for row in time.tolist()))

    @property
    def n_nodes(self) -> int:
        return self.dist.shape[0]

    @property
    def n_schools(self) -> int:
        return self.n_nodes - 1

    @property
    def schools(self) -> range:
        return range(1, self.n_nodes)

    @property
    def max_routes(self) -> int:
        return self.vehicles * self.working_days

    @classmethod
    def from_matrices(
        cls,
        dist: Any,
        time: Any,
        *,
        service_time: float,
        max_stops: int,
        vehicles: int,
        working_days: int,
        departure: float,
        window_start: float,
        window_end: float,
        node_ids: Sequence[str] | None = None,
        names: Sequence[str] | None = None,
        cantons: Sequence[str] | None = None,
        parishes: Sequence[str] | None = None,
        lat: Sequence[float] | None = None,
        lon: Sequence[float] | None = None,
        name: str = "synthetic",
        metadata: Mapping[str, Any] | None = None,
    ) -> Instance:
        """Build an instance from raw matrices (synthetic instances and tests)."""
        n = np.shape(dist)[0]
        ids = tuple(node_ids) if node_ids is not None else ("DEPOT", *(f"S{i}" for i in range(1, n)))
        return cls(
            dist=dist,
            time=time,
            service_time=float(service_time),
            max_stops=int(max_stops),
            vehicles=int(vehicles),
            working_days=int(working_days),
            departure=float(departure),
            window_start=float(window_start),
            window_end=float(window_end),
            node_ids=ids,
            names=tuple(names) if names is not None else ids,
            cantons=tuple(cantons) if cantons is not None else ("",) * n,
            parishes=tuple(parishes) if parishes is not None else ("",) * n,
            lat=lat if lat is not None else np.full(n, np.nan),
            lon=lon if lon is not None else np.full(n, np.nan),
            name=name,
            metadata=metadata or {},
        )


def infeasible_single_stop_schools(instance: Instance) -> list[int]:
    """Schools that cannot be served even by a route visiting only them."""
    return [node for node in instance.schools if not is_route_feasible(instance, [node])]


def build_instance(config_path: str | Path, *, refresh: bool = False, session: Any = None) -> Instance:
    """Load the scenario, the PAE schools and the (cached) OSRM matrices."""
    cfg = load_config(config_path)
    schools = load_schools(cfg.institutions_file, cfg.sheet, cfg.pae_sostenimiento, cfg.expected_schools)
    coordinates = [(cfg.depot.lat, cfg.depot.lon)]
    coordinates += [(float(lat), float(lon)) for lat, lon in zip(schools["lat"], schools["lon"])]
    labels = ["DEPOT", *schools["amie"]]
    matrices = get_matrices(coordinates, cfg.osrm, cfg.cache_dir, labels=labels, refresh=refresh, session=session)

    snap = matrices.snap_distance
    largest_snaps = []
    if snap is not None:
        order = np.argsort(np.nan_to_num(snap, nan=-1.0))[::-1][:5]
        largest_snaps = [(labels[i], round(float(snap[i]), 1)) for i in order if np.isfinite(snap[i])]
    metadata = {
        "scenario": cfg.name,
        "config_path": str(cfg.source_path),
        "institutions_file": cfg.institutions_file.name,
        "depot": {
            "name": cfg.depot.name,
            "lat": cfg.depot.lat,
            "lon": cfg.depot.lon,
            "hypothetical": cfg.depot.hypothetical,
        },
        "matrix": {
            "source_url": matrices.metadata.get("source_url"),
            "profile": matrices.metadata.get("profile"),
            "fetched_at": matrices.metadata.get("fetched_at"),
            "coordinate_hash": matrices.metadata.get("coordinate_hash"),
            "attribution": matrices.metadata.get("attribution"),
            "from_cache": matrices.from_cache,
            "largest_snap_distances_m": largest_snaps,
            "clamped_negative_entries": [
                {**entry, "from_id": labels[entry["from"]], "to_id": labels[entry["to"]]}
                for entry in matrices.metadata.get("clamped_negative_entries", [])
            ],
        },
    }
    return Instance(
        dist=matrices.distance,
        time=matrices.duration,
        service_time=float(cfg.service_time_s),
        max_stops=cfg.max_stops_per_route,
        vehicles=cfg.vehicles,
        working_days=cfg.working_days,
        departure=float(cfg.departure_s),
        window_start=float(cfg.window_start_s),
        window_end=float(cfg.window_end_s),
        node_ids=tuple(labels),
        names=(cfg.depot.name, *schools["name"]),
        cantons=("", *schools["canton"]),
        parishes=("", *schools["parish"]),
        lat=np.array([c[0] for c in coordinates]),
        lon=np.array([c[1] for c in coordinates]),
        name=cfg.name,
        metadata=metadata,
    )


def _stats(values: np.ndarray, scale: float, unit: str) -> str:
    finite = values[np.isfinite(values)] / scale
    if finite.size == 0:
        return "no finite values"
    return (
        f"min {finite.min():.1f} / median {np.median(finite):.1f} / "
        f"mean {finite.mean():.1f} / max {finite.max():.1f} {unit}"
    )


def summarize_instance(instance: Instance, max_listed: int = 40) -> str:
    """Human-readable summary of the instance and its obvious infeasibilities."""
    n = instance.n_schools
    lines = [f"Instance: {instance.name}", f"Nodes: {instance.n_nodes} (1 depot + {n} schools)"]
    depot = instance.metadata.get("depot")
    if depot:
        tag = " [hypothetical]" if depot.get("hypothetical") else ""
        lines.append(f"Depot: {depot['name']} ({depot['lat']:.4f}, {depot['lon']:.4f}){tag}")
    lines.append(
        f"Fleet: K={instance.vehicles} vehicles x D={instance.working_days} days = "
        f"{instance.max_routes} routes max; Q={instance.max_stops} schools per route"
    )
    lines.append(f"Routes needed by Q alone: ceil({n}/{instance.max_stops}) = {math.ceil(n / instance.max_stops)}")
    lines.append(
        f"Time: departure {format_clock(instance.departure)}, service window "
        f"{format_clock(instance.window_start)}-{format_clock(instance.window_end)}, "
        f"service {instance.service_time / 60:g} min per school"
    )
    matrix = instance.metadata.get("matrix")
    if matrix:
        lines.append(
            f"Matrices: OSRM {matrix['source_url']} fetched {matrix['fetched_at']} "
            f"(from cache: {'yes' if matrix['from_cache'] else 'no'})"
        )
        if matrix.get("largest_snap_distances_m"):
            snaps = ", ".join(f"{node} {meters:.0f} m" for node, meters in matrix["largest_snap_distances_m"])
            lines.append(f"Largest snap distances to the road network: {snaps}")
        for entry in matrix.get("clamped_negative_entries", []):
            lines.append(
                f"Clamped OSRM artifact: {entry['from_id']} -> {entry['to_id']} "
                f"({entry['distance']} m, {entry['duration']} s) set to 0"
            )

    reachable = np.isfinite(instance.dist) & np.isfinite(instance.time)
    np.fill_diagonal(reachable, True)
    pairs = list(zip(*np.nonzero(~reachable)))
    lines.append(f"Unreachable pairs: {len(pairs)}")
    for i, j in pairs[:max_listed]:
        lines.append(f"  {instance.node_ids[i]} -> {instance.node_ids[j]}")

    lines.append("Depot -> school distance: " + _stats(instance.dist[DEPOT, 1:], 1000.0, "km"))
    lines.append("Depot -> school time:     " + _stats(instance.time[DEPOT, 1:], 60.0, "min"))
    lines.append("School -> depot distance: " + _stats(instance.dist[1:, DEPOT], 1000.0, "km"))
    lines.append("School -> depot time:     " + _stats(instance.time[1:, DEPOT], 60.0, "min"))

    infeasible = infeasible_single_stop_schools(instance)
    lines.append(f"Schools infeasible even as a single-stop route: {len(infeasible)}")
    for node in infeasible[:max_listed]:
        schedule = route_schedule(instance, [node])
        lines.append(
            f"  node {node} {instance.node_ids[node]} {instance.names[node]} ({instance.cantons[node]}): "
            f"depot->school {instance.time[DEPOT, node] / 60:.1f} min, "
            f"service ends {format_clock(schedule.end[0], precise=True)}"
        )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the PAE routing instance and print its summary.")
    parser.add_argument("--config", default="config/base_scenario.toml", help="scenario TOML file")
    parser.add_argument("--refresh", action="store_true", help="ignore the matrix cache and refetch from OSRM")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        instance = build_instance(args.config, refresh=args.refresh)
    except (DataValidationError, OsrmError, FileNotFoundError, ValueError) as exc:
        logger.error("%s", exc)
        return 1
    print(summarize_instance(instance))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
