# PAE routing engine

Python engine for the thesis algorithm comparison: a multi-day vehicle routing
problem with time windows for the school food programme (PAE) in Imbabura,
Ecuador. It loads the public schools, builds road distance and travel time
matrices, models the instance, and evaluates solutions with one shared
feasibility checker used by every algorithm.

## Problem in one paragraph

One depot, N public schools (Fiscal, Fiscomisional and Municipal; 229 expected).
Each school is visited exactly once over the horizon. A route is one
vehicle-day: it leaves the depot at 07:00, visits at most `Q` schools and
returns to the depot. Service at every school (unloading time included) must
end between 07:00 and 16:00; the return leg is not time constrained. At most
`K x D` routes are allowed (vehicles times working days). The objective is the
total road distance.

## How to run

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer.

```bash
cd routing_engine
uv sync
uv run pytest -q
uv run python -m pae_routing.instance --config config/base_scenario.toml
```

The instance command builds the real instance and prints a summary. The first
run fetches the OSRM matrices (a few dozen throttled requests); later runs reuse
the cache in `data/` while the coordinates are unchanged.

## Layout

| Path | Content |
|---|---|
| `config/base_scenario.toml` | Base scenario parameters (all assumptions are configurable) |
| `src/pae_routing/data.py` | Excel loading, PAE filter and validation |
| `src/pae_routing/matrix.py` | Chunked OSRM `table` requests with throttling, retries and cache |
| `src/pae_routing/instance.py` | Immutable `Instance` model and `build_instance` |
| `src/pae_routing/evaluation.py` | Shared evaluator: distance, schedule, feasibility, violations |
| `data/` | Cached matrices (`.npz`) and their JSON metadata |
| `tests/` | pytest suite (no network access) |

## Data sources

- Schools: `instituciones_educativas_imbabura_coordenadas ajustado.xlsx`
  (repository root), sheet `Instituciones Imbabura`, derived from the Ministry
  of Education administrative records with adjusted coordinates.
- Depot: a hypothetical central warehouse in Ibarra, (0.3517, -78.1222).
- Road distances and travel times: OSRM public demo server
  (`https://router.project-osrm.org`), `driving` profile, asymmetric.

## Attribution

Road network data (c) OpenStreetMap contributors, available under the Open
Database License (ODbL) 1.0, <https://www.openstreetmap.org/copyright>.
Routing computed with OSRM (Open Source Routing Machine),
<https://project-osrm.org>. The public demo server is used at low request rates
for research purposes only, and its results are cached locally.
