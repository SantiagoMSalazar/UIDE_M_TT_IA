import json
from collections import Counter

import numpy as np
import pytest
import requests

from fake_osrm import FakeClock, FakeOsrm, FakeResponse, default_distance
from pae_routing.matrix import (
    OsrmError,
    OsrmSettings,
    TravelMatrices,
    build_table_url,
    coordinates_hash,
    fetch_matrices,
    get_matrices,
    load_cache,
    plan_chunks,
    sanitize_matrices,
    save_cache,
)

BASE_URL = "https://osrm.invalid"


def coords(n: int) -> list[tuple[float, float]]:
    return [(0.30 + 0.001 * i, -78.20 + 0.002 * i) for i in range(n)]


def settings(**overrides) -> OsrmSettings:
    params = {"base_url": BASE_URL, "profile": "driving", "block_size": 3, "backoff_base_s": 1.0}
    params.update(overrides)
    return OsrmSettings(**params)


def expected_distance(n: int) -> np.ndarray:
    return np.array([[default_distance(i, j) for j in range(n)] for i in range(n)])


# --- chunk plan --------------------------------------------------------------


@pytest.mark.parametrize("n,block", [(230, 50), (7, 3), (1, 50), (100, 50), (101, 50)])
def test_chunk_plan_covers_every_pair_exactly_once(n, block):
    counter = Counter()
    for sources, destinations in plan_chunks(n, block):
        assert len(set(sources) | set(destinations)) <= 2 * block
        for s in sources:
            for d in destinations:
                counter[(s, d)] += 1
    assert len(counter) == n * n
    assert set(counter.values()) == {1}


def test_settings_reject_blocks_above_the_coordinate_limit():
    with pytest.raises(ValueError):
        OsrmSettings(base_url=BASE_URL, profile="driving", block_size=60)


def test_table_url_uses_lon_lat_order_and_index_lists():
    url = build_table_url(BASE_URL, "driving", [(0.35, -78.12), (0.4, -78.0)], [0], [1])
    assert url == (
        f"{BASE_URL}/table/v1/driving/-78.120000,0.350000;-78.000000,0.400000"
        "?sources=0&destinations=1&annotations=distance,duration"
    )


def test_coordinates_hash_is_stable_and_sensitive():
    assert coordinates_hash(coords(5)) == coordinates_hash(list(coords(5)))
    moved = coords(5)
    moved[2] = (moved[2][0] + 0.0001, moved[2][1])
    assert coordinates_hash(moved) != coordinates_hash(coords(5))


# --- fetching ------------------------------------------------------------------


def test_fetch_assembles_full_matrix_and_maps_nulls_to_inf():
    points = coords(7)
    clock = FakeClock()
    server = FakeOsrm(points, null_pairs=[(2, 5)], clock=clock)
    result = fetch_matrices(points, settings(), session=server, sleep=clock.sleep, clock=clock.monotonic)

    expected = expected_distance(7)
    expected[2, 5] = np.inf
    np.testing.assert_array_equal(result.distance, expected)
    np.testing.assert_allclose(result.duration, expected * 0.1)
    assert result.unreachable_pairs() == [(2, 5)]
    assert len(server.calls) == 9  # 3 x 3 blocks
    assert all(call["n_coordinates"] <= 6 for call in server.calls)
    np.testing.assert_allclose(result.snap_distance, 1.5 * np.arange(7))
    assert result.metadata["requests"] == 9
    assert result.metadata["unreachable_pairs"] == 1


def test_fetch_throttles_and_sends_generic_user_agent():
    points = coords(7)
    clock = FakeClock()
    server = FakeOsrm(points, clock=clock)
    fetch_matrices(points, settings(min_interval_s=1.0), session=server, sleep=clock.sleep, clock=clock.monotonic)
    times = [call["time"] for call in server.calls]
    assert all(later - earlier >= 1.0 for earlier, later in zip(times, times[1:]))
    for call in server.calls:
        assert call["headers"] == {"User-Agent": "pae-routing-thesis/0.1"}
        assert call["timeout"] == settings().timeout_s


def test_fetch_retries_rate_limits_server_errors_and_timeouts():
    points = coords(2)
    clock = FakeClock()
    failures = [FakeResponse(429, headers={"Retry-After": "7"}), FakeResponse(503), requests.Timeout("slow")]
    server = FakeOsrm(points, failures=failures, clock=clock)
    result = fetch_matrices(points, settings(), session=server, sleep=clock.sleep, clock=clock.monotonic)
    assert len(server.calls) == 4
    assert 7.0 in clock.sleeps  # Retry-After is honoured
    np.testing.assert_array_equal(result.distance, expected_distance(2))


def test_fetch_gives_up_after_max_retries():
    points = coords(2)
    clock = FakeClock()
    server = FakeOsrm(points, failures=[FakeResponse(429)] * 3, clock=clock)
    with pytest.raises(OsrmError, match="429"):
        fetch_matrices(points, settings(max_retries=2), session=server, sleep=clock.sleep, clock=clock.monotonic)
    assert len(server.calls) == 3


def test_fetch_does_not_retry_client_errors():
    points = coords(2)
    clock = FakeClock()
    too_big = FakeResponse(400, {"code": "TooBig", "message": "Too many table coordinates"})
    server = FakeOsrm(points, failures=[too_big], clock=clock)
    with pytest.raises(OsrmError, match="TooBig"):
        fetch_matrices(points, settings(), session=server, sleep=clock.sleep, clock=clock.monotonic)
    assert len(server.calls) == 1


def test_fetch_rejects_non_ok_code():
    points = coords(2)
    clock = FakeClock()
    server = FakeOsrm(points, failures=[FakeResponse(200, {"code": "NoTable", "message": "x"})], clock=clock)
    with pytest.raises(OsrmError, match="NoTable"):
        fetch_matrices(points, settings(), session=server, sleep=clock.sleep, clock=clock.monotonic)


# --- cache -------------------------------------------------------------------


def make_matrices(points) -> TravelMatrices:
    n = len(points)
    distance = expected_distance(n)
    distance[1, 0] = np.inf
    return TravelMatrices(
        distance=distance,
        duration=distance / 10,
        snap_distance=np.arange(n, dtype=float),
        metadata={
            "coordinate_hash": coordinates_hash(points),
            "profile": "driving",
            "base_url": BASE_URL,
            "n_nodes": n,
        },
    )


def test_cache_round_trip_preserves_inf(tmp_path):
    points = coords(4)
    original = make_matrices(points)
    npz_path, json_path = save_cache(original, tmp_path, points)
    assert npz_path.exists() and json_path.exists()

    loaded = load_cache(tmp_path, points, settings())
    assert loaded is not None and loaded.from_cache
    np.testing.assert_array_equal(loaded.distance, original.distance)
    np.testing.assert_array_equal(loaded.duration, original.duration)
    np.testing.assert_array_equal(loaded.snap_distance, original.snap_distance)
    assert loaded.unreachable_pairs() == [(1, 0)]


def test_cache_misses_on_different_coordinates_or_profile(tmp_path):
    points = coords(4)
    save_cache(make_matrices(points), tmp_path, points)
    assert load_cache(tmp_path, coords(5), settings()) is None
    assert load_cache(tmp_path, points, settings(profile="foot")) is None


def test_get_matrices_fetches_once_then_reuses_cache(tmp_path):
    points = coords(5)
    clock = FakeClock()
    server = FakeOsrm(points, clock=clock)
    kwargs = {"sleep": clock.sleep, "clock": clock.monotonic}
    labels = ["DEPOT", "A", "B", "C", "D"]

    first = get_matrices(points, settings(), tmp_path, labels=labels, session=server, **kwargs)
    assert not first.from_cache
    fetched_calls = len(server.calls)
    assert fetched_calls > 0

    second = get_matrices(points, settings(), tmp_path, labels=labels, session=server, **kwargs)
    assert second.from_cache
    assert len(server.calls) == fetched_calls
    np.testing.assert_array_equal(second.distance, first.distance)

    metadata_files = list(tmp_path.glob("*.json"))
    assert len(metadata_files) == 1
    metadata = json.loads(metadata_files[0].read_text(encoding="utf-8"))
    assert metadata["coordinate_hash"] == coordinates_hash(points)
    assert metadata["source_url"] == f"{BASE_URL}/table/v1/driving"
    assert metadata["profile"] == "driving"
    assert metadata["fetched_at"]
    assert "OpenStreetMap" in metadata["attribution"]
    assert metadata["labels"] == labels

    refreshed = get_matrices(points, settings(), tmp_path, session=server, refresh=True, **kwargs)
    assert not refreshed.from_cache
    assert len(server.calls) == 2 * fetched_calls


# --- sanitizing ------------------------------------------------------------------


def test_sanitize_clamps_tiny_negative_snapping_artifacts():
    points = coords(3)
    raw = make_matrices(points)
    raw.distance[0, 2] = -0.5  # OSRM artifact when two points snap to the same spot
    clean = sanitize_matrices(raw)
    assert clean.distance[0, 2] == 0.0
    assert raw.distance[0, 2] == -0.5  # input left untouched
    assert clean.metadata["clamped_negative_entries"] == [{"from": 0, "to": 2, "distance": -0.5, "duration": 0.3}]


def test_sanitize_rejects_large_negative_values():
    points = coords(3)
    raw = make_matrices(points)
    raw.duration[1, 2] = -30.0
    with pytest.raises(OsrmError, match="negative"):
        sanitize_matrices(raw)


def test_get_matrices_returns_sanitized_matrices(tmp_path):
    points = coords(3)
    clock = FakeClock()
    server = FakeOsrm(points, distance_fn=lambda i, j: -0.5 if (i, j) == (1, 2) else default_distance(i, j))
    result = get_matrices(points, settings(), tmp_path, session=server, sleep=clock.sleep, clock=clock.monotonic)
    assert result.distance[1, 2] == 0.0
    cached = get_matrices(points, settings(), tmp_path, session=None)
    assert cached.from_cache and cached.distance[1, 2] == 0.0
