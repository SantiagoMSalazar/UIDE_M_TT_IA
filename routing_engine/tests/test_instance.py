import dataclasses
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fake_osrm import FakeOsrm
from pae_routing.instance import (
    Instance,
    build_instance,
    infeasible_single_stop_schools,
    summarize_instance,
)
from synthetic import H7, make_tiny_instance, tiny_dist


def test_from_matrices_defaults():
    inst = make_tiny_instance(vehicles=3, working_days=10)
    assert inst.n_nodes == 5
    assert inst.n_schools == 4
    assert list(inst.schools) == [1, 2, 3, 4]
    assert inst.max_routes == 30
    assert inst.node_ids == ("DEPOT", "S1", "S2", "S3", "S4")


def test_instance_is_immutable():
    inst = make_tiny_instance()
    with pytest.raises(dataclasses.FrozenInstanceError):
        inst.max_stops = 5
    with pytest.raises(ValueError):
        inst.dist[0, 1] = 5.0
    with pytest.raises(ValueError):
        inst.time[0, 1] = 5.0


def test_instance_copies_input_matrices():
    dist = tiny_dist()
    inst = make_tiny_instance(dist=dist)
    dist[0, 1] = 123456.0
    assert inst.dist[0, 1] == 1000.0


@pytest.mark.parametrize(
    "dist,time",
    [
        (np.zeros((3, 4)), np.zeros((3, 4))),  # not square
        (np.zeros((3, 3)), np.zeros((4, 4))),  # shapes differ
        (np.full((3, 3), np.nan), np.zeros((3, 3))),  # NaN instead of inf
        (-np.ones((3, 3)), np.zeros((3, 3))),  # negative distance
    ],
)
def test_invalid_matrices_are_rejected(dist, time):
    with pytest.raises(ValueError):
        make_tiny_instance(dist=dist, time=time)


def test_invalid_parameters_are_rejected():
    with pytest.raises(ValueError):
        make_tiny_instance(max_stops=0)
    with pytest.raises(ValueError):
        make_tiny_instance(window_start=float(H7 + 10), window_end=float(H7))


def test_infeasible_single_stop_schools():
    inst = make_tiny_instance(window_end=float(H7 + 900))
    assert infeasible_single_stop_schools(inst) == [4]

    dist = tiny_dist()
    dist[0, 2] = np.inf
    unreachable = make_tiny_instance(dist=dist)
    assert infeasible_single_stop_schools(unreachable) == [2]


def test_summary_mentions_key_figures():
    text = summarize_instance(make_tiny_instance(window_end=float(H7 + 900)))
    assert "4 schools" in text
    assert "Unreachable pairs: 0" in text
    assert "S4" in text


def write_scenario(tmp_path: Path, schools: pd.DataFrame) -> Path:
    with pd.ExcelWriter(tmp_path / "schools.xlsx") as writer:
        schools.to_excel(writer, sheet_name="Schools", index=False)
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    path = config_dir / "scenario.toml"
    path.write_text(
        """
name = "tiny-scenario"

[paths]
repo_root = "."
cache_dir = "cache"

[data]
institutions_file = "schools.xlsx"
sheet = "Schools"
pae_sostenimiento = ["Fiscal", "Fiscomisional", "Municipal"]
expected_schools = 2

[depot]
name = "Test depot"
lat = 0.3517
lon = -78.1222
hypothetical = true

[fleet]
vehicles = 2
working_days = 3
max_stops_per_route = 4

[time]
service_minutes = 20
departure = "07:00"
window_start = "07:00"
window_end = "16:00"

[osrm]
base_url = "https://osrm.invalid"
profile = "driving"
min_interval_seconds = 0.0
""",
        encoding="utf-8",
    )
    return path


def test_build_instance_end_to_end_without_network(tmp_path):
    schools = pd.DataFrame(
        {
            "AMIE": ["10H00002", "10H00001", "10H00009"],
            "Nombre de la Institución": ["B", "A", "Private"],
            "Cantón": ["IBARRA", "OTAVALO", "IBARRA"],
            "Parroquia": ["X", "Y", "Z"],
            "Sostenimiento": ["Fiscal", "Municipal", "Particular"],
            "Latitud": [0.36, 0.23, 0.35],
            "Longitud": [-78.13, -78.26, -78.12],
            "Precisión": ["Alta", "Alta", "Alta"],
        }
    )
    config_path = write_scenario(tmp_path, schools)
    points = [(0.3517, -78.1222), (0.23, -78.26), (0.36, -78.13)]
    server = FakeOsrm(points)

    inst = build_instance(config_path, session=server)
    assert isinstance(inst, Instance)
    assert inst.node_ids == ("DEPOT", "10H00001", "10H00002")
    assert inst.names[1] == "A"
    assert inst.max_routes == 6
    assert inst.max_stops == 4
    assert inst.service_time == 1200
    assert inst.window_end == 16 * 3600
    assert inst.dist[1, 2] == 100 * 1 + 2 + 1
    assert math.isclose(inst.time[1, 2], 10.3)
    assert len(server.calls) == 1

    cached = build_instance(config_path, session=None)  # must not touch the network
    np.testing.assert_array_equal(cached.dist, inst.dist)
    assert cached.metadata["matrix"]["from_cache"] is True
