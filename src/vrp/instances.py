"""Seeded fictional instances with known ground truth.

Every instance is generated in code from a fixed seed — no downloads,
no real addresses. The small ``line`` instance has a hand-checkable
optimum, which the benchmark uses to prove the solvers can find a
provably optimal tour.
"""

from __future__ import annotations

import random

from .model import Instance, Stop


def line_instance() -> Instance:
    """Six stops on a line east of the depot: the optimum is obvious.

    Depot at (0, 0), stops at x = 10, 20, ..., 60 on the x-axis, wide
    time windows, one vehicle can carry everything. The optimal tour
    drives out monotonically and comes straight back: 120 units.
    """
    stops = tuple(
        Stop(
            stop_id=f"L{i}",
            x=10.0 * i,
            y=0.0,
            demand=1,
            ready=0.0,
            due=480.0,
            service=0.0,
        )
        for i in range(1, 7)
    )
    return Instance(
        name="line-6",
        depot_x=0.0,
        depot_y=0.0,
        stops=stops,
        capacity=100,
        depot_close=480.0,
    )


def make_instance(name: str, n_stops: int, seed: int,
                  capacity: int = 40) -> Instance:
    """Generate a seeded fictional city instance.

    Stops sit on a 0-100 grid around a central depot. Time windows are
    generated wide enough that every stop is feasible on its own
    (checked by construction: the window always covers a solo trip),
    so a solver that leaves a stop unserved has a bug, not an excuse.
    """
    rng = random.Random(seed)
    depot_x, depot_y = 50.0, 50.0
    stops: list[Stop] = []
    for i in range(n_stops):
        x = round(rng.uniform(0.0, 100.0), 2)
        y = round(rng.uniform(0.0, 100.0), 2)
        demand = rng.randint(1, 10)
        service = 5.0
        solo_travel = 2.0 * ((x - depot_x) ** 2 + (y - depot_y) ** 2) ** 0.5
        ready = round(rng.uniform(0.0, 180.0), 1)
        # Due time must allow: drive there, wait until ready if early,
        # serve, drive back before the depot closes.
        earliest_finish = max(ready, solo_travel / 2.0) + service + solo_travel / 2.0
        due = round(min(470.0, max(ready + 150.0, earliest_finish)), 1)
        if due < ready:
            due = ready
        stops.append(
            Stop(
                stop_id=f"S{i:02d}",
                x=x,
                y=y,
                demand=demand,
                ready=ready,
                due=due,
                service=service,
            )
        )
    instance = Instance(
        name=name,
        depot_x=depot_x,
        depot_y=depot_y,
        stops=tuple(stops),
        capacity=capacity,
        depot_close=480.0,
    )
    # Sanity: every generated stop must be solo-feasible.
    from .model import infeasible_reason

    for stop in instance.stops:
        reason = infeasible_reason(instance, stop)
        if reason is not None:  # pragma: no cover - construction guard
            raise AssertionError(f"{stop.stop_id} infeasible: {reason}")
    return instance


def demo_instance() -> Instance:
    """The 20-stop instance used by the demo."""
    return make_instance("demo-city-20", 20, seed=20261214)


def benchmark_instances() -> list[Instance]:
    """Instances used by the benchmark: 20, 50 and 100 stops."""
    return [
        make_instance("bench-20", 20, seed=11),
        make_instance("bench-50", 50, seed=22),
        make_instance("bench-100", 100, seed=33),
    ]


def small_instance() -> Instance:
    """An 8-stop instance small enough for brute-force optimum.

    Wide time windows and a large capacity, so a single vehicle can
    serve every stop and the brute-force optimum is a true lower
    bound for any multi-route solution.
    """
    base = make_instance("small-8", 8, seed=7, capacity=1000)
    stops = tuple(
        Stop(
            stop_id=s.stop_id,
            x=s.x,
            y=s.y,
            demand=s.demand,
            ready=0.0,
            due=480.0,
            service=s.service,
        )
        for s in base.stops
    )
    return Instance(
        name="small-8",
        depot_x=base.depot_x,
        depot_y=base.depot_y,
        stops=stops,
        capacity=1000,
        depot_close=480.0,
    )
