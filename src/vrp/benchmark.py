"""Ground-truth benchmark: checks the solvers against known answers.

Honest caveat: every instance is generated in code, so passing this
benchmark proves the implementations are correct and feasible on
synthetic data with known optima — it says nothing about performance
on real road networks, which this project never touches.
"""

from __future__ import annotations

from .instances import (benchmark_instances, line_instance,
                        small_instance)
from .model import Solution, evaluate_route
from .solvers import (brute_force, genetic_algorithm, nearest_neighbour,
                      simulated_annealing, solve_all, two_opt,
                      two_opt_route)


def run_benchmark() -> list[tuple[str, bool, str]]:
    """Return (check name, passed, detail) for every benchmark check."""
    checks: list[tuple[str, bool, str]] = []

    # 1. Line instance: hand-computed optimum is 120 units.
    line = line_instance()
    optimum = brute_force(line)
    checks.append((
        "line-6 brute-force optimum is 120",
        optimum is not None
        and abs(optimum.total_distance(line) - 120.0) < 1e-9,
        f"optimum={optimum.total_distance(line) if optimum else None}",
    ))
    nn_line = two_opt(line, nearest_neighbour(line))
    checks.append((
        "line-6 nn+2opt matches the optimum",
        abs(nn_line.total_distance(line) - 120.0) < 1e-9
        and nn_line.is_feasible(line),
        f"nn+2opt={nn_line.total_distance(line):.2f}",
    ))

    # 2. Small instance: brute force is a lower bound; report the gap.
    small = small_instance()
    small_opt = brute_force(small)
    small_results = solve_all(small)
    best_small = min(
        s.total_distance(small) for s in small_results.values()
    )
    checks.append((
        "small-8 brute force lower-bounds every solver",
        small_opt is not None
        and small_opt.total_distance(small) <= best_small + 1e-9,
        f"optimum={small_opt.total_distance(small) if small_opt else None} "
        f"best_solver={best_small:.2f}",
    ))

    # 3. 2-opt never worsens its input, on every benchmark instance.
    worsened = []
    for inst in benchmark_instances():
        nn = nearest_neighbour(inst)
        for route in nn.routes:
            before = evaluate_route(inst, route).distance
            after = evaluate_route(inst, two_opt_route(inst, route)).distance
            if after > before + 1e-9:
                worsened.append(inst.name)
    checks.append((
        "2-opt never worsens a route",
        not worsened,
        f"worsened on: {worsened or 'none'}",
    ))

    # 4. Every solver: feasible, serves every stop, SA/GA <= NN+2opt.
    for inst in benchmark_instances():
        results = solve_all(inst)
        baseline = results["nn+2opt"].total_distance(inst)
        all_ok = True
        details = []
        for name, sol in results.items():
            served = sorted(sol.served_ids())
            expected = sorted(s.stop_id for s in inst.stops)
            ok = (
                sol.is_feasible(inst)
                and served == expected
                and not sol.unserved
            )
            if name in ("simulated-annealing", "genetic"):
                ok = ok and sol.total_distance(inst) <= baseline + 1e-9
            all_ok = all_ok and ok
            details.append(f"{name}={sol.total_distance(inst):.1f}")
        checks.append((
            f"{inst.name}: all solvers feasible, all stops served",
            all_ok,
            " ".join(details),
        ))

    # 5. Determinism: same seed, same answer, twice.
    inst = benchmark_instances()[0]
    sa1 = simulated_annealing(inst, seed=123)
    sa2 = simulated_annealing(inst, seed=123)
    ga1 = genetic_algorithm(inst, seed=123)
    ga2 = genetic_algorithm(inst, seed=123)
    checks.append((
        "seeded solvers are deterministic",
        sa1.routes == sa2.routes and ga1.routes == ga2.routes,
        f"sa={sa1.total_distance(inst):.2f} ga={ga1.total_distance(inst):.2f}",
    ))
    return checks


def benchmark_report() -> str:
    checks = run_benchmark()
    lines = ["Vehicle Route Optimizer — benchmark (seeded ground truth)", ""]
    for name, passed, detail in checks:
        lines.append(f"{'PASS' if passed else 'FAIL'}  {name}  [{detail}]")
    lines.append("")
    lines.append(
        "ALL PASS" if all(p for _, p, _ in checks) else "SOME CHECKS FAILED"
    )
    lines.append(
        "Caveat: synthetic instances only — this proves correctness "
        "against known answers, not real-world routing accuracy."
    )
    return "\n".join(lines) + "\n"
