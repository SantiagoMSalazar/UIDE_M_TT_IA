# PAE algorithm comparison (option A: full-horizon plan)

Locator: `odd/tasks/pae-algorithm-comparison.md` · Engram mirror: `odd/pae-algorithm-comparison/tasks`

## Objective

Run ACO (proposed), GWO, Clarke-Wright (baseline) and OR-Tools (reference) on the same instance, the 229 PAE schools of Imbabura, and produce comparable, statistically tested results for the thesis.

## Problem and why

The thesis claims that ACO beats the baseline, but no algorithm has been implemented yet. The user chose option A: plan the whole delivery horizon upfront. If any school can receive on any day and each vehicle runs one route per day, option A is the same VRP with a virtual fleet of vehicles × working days. Routes are then assigned to days to build the schedule (cronograma).

## Scope

- In: data loading, OSRM matrices, the instance model, feasibility checks, the four algorithms, day assignment, the experiment runner, statistics, plots, and one full run of the base scenario.
- Out: the web app, parameter tuning with irace, sensitivity scenarios beyond the base, CVRPLIB validation, and edits to the thesis documents.

## Constraints (rules from the regulations)

| Rule | Source |
|---|---|
| Each PAE school is visited exactly once in the horizon, door to door | SERCOP pliego RE-SERCOP-2024-0142, sec. 9.1, p. 25 |
| Service at each school ends between 07:00 and 16:00, Monday to Friday | Pliego, p. 25 and cl. 11.20 |
| Every stop includes unloading (service time) | Pliego, p. 25 |
| Routes start and end at the provider warehouse | VRP definition |
| At most Q schools per vehicle per day | Design decision (replaces ration capacity) |
| At most K × D routes, where D is the working days in the 15-calendar-day deadline | Pliego, p. 25 |

## Base scenario (assumptions, all configurable)

| Parameter | Value | Status |
|---|---|---|
| Universe | Fiscal, Fiscomisional and Municipal schools in `instituciones_educativas_imbabura_coordenadas ajustado.xlsx` (expected 229) | Real |
| Depot | Hypothetical central warehouse in Ibarra, (0.3517, -78.1222) | Assumed |
| Vehicles K | 3 | Assumed |
| Working days D | 10 | Derived (15 calendar days contain at least 10 weekdays) |
| Max schools per vehicle per day Q | 12 | Assumed |
| Service time | 20 min per school | Assumed |
| Departure time | 07:00; service must end by 16:00; the return leg may end later | Assumed |
| Distances and times | OSRM public demo server, car profile, asymmetric, cached locally | Derived |
| Objective | Minimize total road distance (km) | Thesis |

## Experimental protocol

- ACO (MMAS + 2-opt) and GWO (random keys + Split + 2-opt): 30 runs, seeds 0–29, equal evaluation budget.
- Clarke-Wright (parallel, oriented savings, deterministic tie-break by AMIE) + 2-opt: one run.
- OR-Tools Routing (guided local search): one run, 60 s time limit.
- Report best, mean, median, SD, IQR, worst, CPU time, routes used, days used, and gap % against the best known value.
- Tests: one-sample Wilcoxon of ACO against the CW value and against the OR-Tools value; Mann-Whitney U and Vargha-Delaney A12 for ACO against GWO; α = 0.05.

## Code location

`routing_engine/` (Python, uv, package `pae_routing`, pytest).

## Tasks

| ID | Task | Route | Status |
|---|---|---|---|
| T1 | Scaffold, data loading, OSRM matrix with cache, instance model, feasibility evaluator, tests | Delegated writer (2+ non-trivial files) | [ ] |
| T2 | Clarke-Wright + 2-opt + day assignment (cronograma), tests | Delegated writer | [ ] |
| T3 | ACO (MMAS + 2-opt), tests | Delegated writer | [ ] |
| T4 | GWO (random keys + Split + 2-opt), tests | Delegated writer | [ ] |
| T5 | OR-Tools solver, tests | Delegated writer | [ ] |
| T6 | Experiment runner, statistics, plots, CLI; full run of the base scenario | Delegated writer | [ ] |

## Acceptance criteria

- Every algorithm returns a solution that the shared evaluator validates: every school exactly once, Q respected, time window respected, at most K × D routes. Any infeasibility is reported, never hidden.
- All algorithms consume the same cached instance.
- Results are written to `routing_engine/results/` as CSV files, a summary table and plots.
- `uv run pytest` passes.

## Checks

- `uv run pytest` inside `routing_engine/` for each task.
- A smoke run of each algorithm on the real instance.
- T6: the full experiment run and its summary.

## Delivery

- Branch: `feat/pae-algorithm-comparison`. Work-unit commits use Conventional Commits with no AI attribution, per the user's global rule.
- Forecast: about 1,500 authored lines.
- Strategy: `exception-ok`. The repository has no remote and no commits on `main`, so PR slicing does not apply yet.

## Progress

- 2026-11-08: Document created. Distance source chosen by the user: OSRM public demo.

## Next step

T1.
