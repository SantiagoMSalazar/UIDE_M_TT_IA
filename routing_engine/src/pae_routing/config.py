"""Scenario configuration (TOML) and clock-time helpers."""

from __future__ import annotations

import math
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .matrix import OsrmSettings

_CLOCK_RE = re.compile(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?$")


def parse_clock(text: str) -> int:
    """``"HH:MM"`` or ``"HH:MM:SS"`` to seconds from midnight."""
    match = _CLOCK_RE.match(str(text).strip())
    if not match:
        raise ValueError(f"invalid clock time {text!r}; expected HH:MM or HH:MM:SS")
    hours, minutes, seconds = int(match[1]), int(match[2]), int(match[3] or 0)
    if hours > 23 or minutes > 59 or seconds > 59:
        raise ValueError(f"invalid clock time {text!r}")
    return hours * 3600 + minutes * 60 + seconds


def format_clock(seconds: float, *, precise: bool = False) -> str:
    """Seconds from midnight to ``HH:MM`` (floored), or ``HH:MM:SS`` when precise."""
    if not math.isfinite(seconds):
        return "inf"
    whole = int(math.floor(seconds))
    hours, rest = divmod(whole, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}" if precise else f"{hours:02d}:{minutes:02d}"


@dataclass(frozen=True)
class DepotConfig:
    name: str
    lat: float
    lon: float
    hypothetical: bool


@dataclass(frozen=True)
class ScenarioConfig:
    name: str
    source_path: Path
    institutions_file: Path
    sheet: str
    pae_sostenimiento: tuple[str, ...]
    expected_schools: int | None
    depot: DepotConfig
    vehicles: int  # K
    working_days: int  # D
    max_stops_per_route: int  # Q
    service_time_s: int
    departure_s: int
    window_start_s: int
    window_end_s: int
    osrm: OsrmSettings
    cache_dir: Path

    @property
    def max_routes(self) -> int:
        return self.vehicles * self.working_days


def _section(raw: dict[str, Any], name: str) -> dict[str, Any]:
    value = raw.get(name)
    if not isinstance(value, dict):
        raise ValueError(f"config is missing the [{name}] section")
    return value


def _require(section: dict[str, Any], key: str, section_name: str) -> Any:
    if key not in section:
        raise ValueError(f"config is missing '{key}' in [{section_name}]")
    return section[key]


def _osrm_settings(section: dict[str, Any]) -> OsrmSettings:
    keys = {
        "base_url": "base_url",
        "profile": "profile",
        "block_size": "block_size",
        "max_coordinates_per_request": "max_coordinates_per_request",
        "min_interval_seconds": "min_interval_s",
        "timeout_seconds": "timeout_s",
        "max_retries": "max_retries",
        "backoff_base_seconds": "backoff_base_s",
        "backoff_max_seconds": "backoff_max_s",
    }
    unknown = set(section) - set(keys)
    if unknown:
        raise ValueError(f"unknown key(s) in [osrm]: {', '.join(sorted(unknown))}")
    return OsrmSettings(**{keys[key]: value for key, value in section.items()})


def load_config(path: str | Path, project_dir: str | Path | None = None) -> ScenarioConfig:
    """Load a scenario TOML file.

    ``[paths]`` entries are resolved against ``project_dir``, which defaults to
    the parent of the config file's directory (``routing_engine/``). The
    institutions file is resolved against ``paths.repo_root``.
    """
    path = Path(path).resolve()
    with path.open("rb") as handle:
        raw = tomllib.load(handle)
    base = Path(project_dir).resolve() if project_dir is not None else path.parent.parent
    paths = raw.get("paths", {})
    repo_root = (base / paths.get("repo_root", "..")).resolve()
    cache_dir = (base / paths.get("cache_dir", "data")).resolve()

    data = _section(raw, "data")
    depot = _section(raw, "depot")
    fleet = _section(raw, "fleet")
    clock = _section(raw, "time")
    expected = data.get("expected_schools")

    return ScenarioConfig(
        name=str(raw.get("name", path.stem)),
        source_path=path,
        institutions_file=(repo_root / _require(data, "institutions_file", "data")).resolve(),
        sheet=str(_require(data, "sheet", "data")),
        pae_sostenimiento=tuple(_require(data, "pae_sostenimiento", "data")),
        expected_schools=int(expected) if expected is not None else None,
        depot=DepotConfig(
            name=str(depot.get("name", "Depot")),
            lat=float(_require(depot, "lat", "depot")),
            lon=float(_require(depot, "lon", "depot")),
            hypothetical=bool(depot.get("hypothetical", False)),
        ),
        vehicles=int(_require(fleet, "vehicles", "fleet")),
        working_days=int(_require(fleet, "working_days", "fleet")),
        max_stops_per_route=int(_require(fleet, "max_stops_per_route", "fleet")),
        service_time_s=round(float(_require(clock, "service_minutes", "time")) * 60),
        departure_s=parse_clock(_require(clock, "departure", "time")),
        window_start_s=parse_clock(_require(clock, "window_start", "time")),
        window_end_s=parse_clock(_require(clock, "window_end", "time")),
        osrm=_osrm_settings(raw.get("osrm", {})),
        cache_dir=cache_dir,
    )
