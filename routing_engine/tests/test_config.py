from pathlib import Path

import pytest

from pae_routing.config import format_clock, load_config, parse_clock

PROJECT_DIR = Path(__file__).resolve().parents[1]
BASE_CONFIG = PROJECT_DIR / "config" / "base_scenario.toml"


def test_parse_and_format_clock():
    assert parse_clock("07:00") == 7 * 3600
    assert parse_clock("16:00:30") == 16 * 3600 + 30
    assert format_clock(7 * 3600) == "07:00"
    assert format_clock(16 * 3600 + 59) == "16:00"
    assert format_clock(float("inf")) == "inf"


@pytest.mark.parametrize("bad", ["7", "25:00", "07:61", "aa:bb"])
def test_parse_clock_rejects_bad_values(bad):
    with pytest.raises(ValueError):
        parse_clock(bad)


def test_base_scenario_values():
    cfg = load_config(BASE_CONFIG)
    assert cfg.vehicles == 3
    assert cfg.working_days == 10
    assert cfg.max_stops_per_route == 12
    assert cfg.max_routes == 30
    assert cfg.service_time_s == 20 * 60
    assert cfg.departure_s == 7 * 3600
    assert cfg.window_start_s == 7 * 3600
    assert cfg.window_end_s == 16 * 3600
    assert (cfg.depot.lat, cfg.depot.lon) == (0.3517, -78.1222)
    assert cfg.depot.hypothetical
    assert cfg.pae_sostenimiento == ("Fiscal", "Fiscomisional", "Municipal")
    assert cfg.sheet == "Instituciones Imbabura"
    assert cfg.institutions_file == PROJECT_DIR.parent / "instituciones_educativas_imbabura_coordenadas ajustado.xlsx"
    assert cfg.cache_dir == PROJECT_DIR / "data"
    assert cfg.osrm.base_url == "https://router.project-osrm.org"
    assert cfg.osrm.profile == "driving"
