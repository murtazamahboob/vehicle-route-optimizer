# Vehicle Route Optimizer — Delivery Routing from Scratch

A vehicle routing optimizer built from scratch in pure Python (standard
library only, no dependencies, no API key, fully offline): plan delivery
routes from one depot to many stops under **vehicle capacity** and
**time-window** constraints, with four solvers — nearest-neighbour +
2-opt, simulated annealing, a genetic algorithm, and an exact
brute-force solver for tiny instances — plus per-route timelines, an
SVG route map, and a seeded ground-truth benchmark.

Every instance in this project is **fictional and generated in code**
from a fixed seed. No real addresses, customers, or road networks are
used. The demo and benchmark prove the solvers are feasible and find
known optima on synthetic data — that is a statement about the code,
not about real-world routing accuracy.

## Why this project is different

- **Feasibility is never faked.** Every route is checked for capacity,
  time windows (waiting before a stop's ready time is allowed), and
  the depot closing time. A stop that can never be served — for
  example a demand larger than the vehicle — is reported in an
  `unserved` list **with a plain-English reason**, never silently
  dropped.
- **2-opt that can never worsen its input.** A segment reversal is
  accepted only when the route gets shorter *and* stays feasible.
  The benchmark re-checks this on every route of every instance.
- **An exact optimum to measure against.** For instances with at most
  9 stops, `brute_force` enumerates every tour. On the bundled
  8-stop instance the best heuristic matches the brute-force optimum
  exactly (207.34), and on the hand-checkable 6-stop line instance
  every solver finds the provable optimum of 120 units.
- **Deterministic metaheuristics.** Simulated annealing (relocate /
  swap / 2-opt moves) and the genetic algorithm (permutation
  chromosomes, greedy split decoding, order crossover, elitism) are
  seeded, so the same input always produces the same routes. Both
  are seeded from / compared against the nearest-neighbour baseline
  and never return anything worse than it.

## Quick start

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # pytest only; runtime is stdlib
.venv/bin/python -m pytest                  # run the test suite (27 tests)
python examples/demo.py                     # run the demo
```

Or use the CLI directly (after `pip install -e .`, or with `src` on
`PYTHONPATH`):

```bash
vrp demo                        # 20-stop demo: all solvers compared,
                                # best routes + SVG map in outputs/
vrp benchmark                   # seeded ground-truth benchmark
vrp solve --instance line       # 6-stop line instance (optimum 120)
vrp solve --instance demo       # 20-stop demo instance
vrp solve --instance 2          # 100-stop benchmark instance
```

## Example output

Demo instance (`demo-city-20`, 20 stops, capacity 40):

```text
solver                   distance  routes  makespan  feasible  unserved
simulated-annealing        533.96       4     305.6      True         0
genetic                    578.82       3     342.7      True         0
nn+2opt                    668.33       4     306.7      True         0
nearest-neighbour          686.61       4     306.7      True         0
```

Simulated annealing cuts 22.2% off the greedy distance while keeping
every route feasible. The demo also writes `outputs/demo_report.txt`
(per-stop arrival times, waits, and loads) and `outputs/route_map.svg`
(coloured routes on a map).

## What's inside

| Module | What it does |
| --- | --- |
| `src/vrp/model.py` | `Stop` / `Instance` / `Solution`, route evaluation (distance, load, arrivals, waiting, feasibility with named problems), solo-infeasibility reasons |
| `src/vrp/instances.py` | Seeded fictional instances: hand-checkable 6-stop line, 20-stop demo, 20/50/100-stop benchmarks, 8-stop brute-force instance |
| `src/vrp/solvers.py` | Nearest-neighbour construction, feasibility-safe 2-opt, simulated annealing, genetic algorithm with greedy split decoding, exact brute force (≤ 9 stops) |
| `src/vrp/report.py` | Per-route timeline reports, solver comparison table, SVG route map |
| `src/vrp/benchmark.py` | Ground-truth benchmark: known optima, 2-opt monotonicity, feasibility on 20/50/100 stops, determinism |
| `src/vrp/cli.py` | Command-line interface (`demo`, `benchmark`, `solve`) |

## Benchmark (seeded ground truth)

`vrp benchmark` checks, on fictional instances only:

- The 6-stop line instance: brute-force optimum is exactly 120, and
  nearest-neighbour + 2-opt matches it.
- The 8-stop instance: brute force lower-bounds every solver, and the
  best solver matches the optimum (207.34).
- 2-opt never worsens any route on any benchmark instance.
- On 20 / 50 / 100-stop instances every solver is feasible, serves
  every stop, and simulated annealing / genetic never lose to the
  nn+2opt baseline (bench-100: genetic 1978.4 vs nn+2opt 2203.6).
- Seeded solvers are deterministic: same seed, identical routes.

Honest caveat: because every instance is generated in code, a passing
benchmark proves the implementations are correct against known
answers. It says nothing about accuracy on real road networks, traffic,
or customer data, which this project never touches. Travel time is
modelled as Euclidean distance (1 unit = 1 minute) so every number
can be checked by hand.

## Topics

vehicle-routing, vrp, route-optimization, operations-research,
simulated-annealing, genetic-algorithm, two-opt, time-windows,
logistics, python

## License

MIT — see `LICENSE`.
