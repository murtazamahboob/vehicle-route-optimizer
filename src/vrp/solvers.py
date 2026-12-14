"""Solvers for the Vehicle Route Optimizer, all from scratch.

- ``nearest_neighbour``: greedy construction that only appends a stop
  when the route stays feasible (capacity, time windows, depot close).
- ``two_opt``: intra-route improvement; a reversal is accepted only
  when the route gets shorter *and* stays feasible, so it can never
  worsen its input.
- ``simulated_annealing``: relocate / swap / 2-opt moves over a whole
  solution, deterministic for a given seed, always returns the best
  feasible solution it saw.
- ``genetic_algorithm``: permutation chromosomes decoded by a greedy
  split into routes; tournament selection, order crossover, swap
  mutation, elitism. Deterministic for a given seed.
- ``brute_force``: exact optimum for tiny single-vehicle instances
  (<= 9 stops), used as the benchmark's lower bound.

Stops that can never be served (see ``infeasible_reason``) are
reported in ``Solution.unserved`` with a reason — never silently
dropped.
"""

from __future__ import annotations

import itertools
import math
import random

from .model import Instance, Solution, evaluate_route, infeasible_reason


def _partition(instance: Instance) -> tuple[list[str], list[tuple[str, str]]]:
    """Split stops into servable ids and (id, reason) unservable ones."""
    servable: list[str] = []
    unserved: list[tuple[str, str]] = []
    for stop in instance.stops:
        reason = infeasible_reason(instance, stop)
        if reason is None:
            servable.append(stop.stop_id)
        else:
            unserved.append((stop.stop_id, reason))
    return servable, unserved


def nearest_neighbour(instance: Instance) -> Solution:
    """Greedy nearest-neighbour construction, feasibility-first.

    Builds one route at a time: from the current position, append the
    nearest unvisited stop that keeps the route feasible; when none
    fits, close the route and start a new one from the depot.
    """
    servable, unserved = _partition(instance)
    remaining = list(servable)
    routes: list[list[str]] = []
    by_id = {s.stop_id: s for s in instance.stops}

    while remaining:
        route: list[str] = []
        cur_x, cur_y = instance.depot_x, instance.depot_y
        while True:
            best_id: str | None = None
            best_d = math.inf
            for sid in remaining:
                stop = by_id[sid]
                d = math.hypot(stop.x - cur_x, stop.y - cur_y)
                if d < best_d and evaluate_route(
                    instance, route + [sid]
                ).feasible:
                    best_d = d
                    best_id = sid
            if best_id is None:
                break
            route.append(best_id)
            remaining.remove(best_id)
            stop = by_id[best_id]
            cur_x, cur_y = stop.x, stop.y
        if not route:  # pragma: no cover - servable stops fit solo
            sid = remaining.pop(0)
            unserved.append((sid, "no feasible route found"))
            continue
        routes.append(route)
    return Solution(routes=routes, unserved=unserved)


def two_opt_route(instance: Instance, route: list[str]) -> list[str]:
    """Improve one route with 2-opt; never returns a worse route."""
    best = list(route)
    best_ev = evaluate_route(instance, best)
    if not best_ev.feasible:
        return best
    improved = True
    while improved:
        improved = False
        for i in range(len(best) - 1):
            for j in range(i + 1, len(best)):
                candidate = best[:i] + best[i : j + 1][::-1] + best[j + 1 :]
                ev = evaluate_route(instance, candidate)
                if ev.feasible and ev.distance < best_ev.distance - 1e-9:
                    best, best_ev = candidate, ev
                    improved = True
        # loop again until a full pass makes no improvement
    return best


def two_opt(instance: Instance, solution: Solution) -> Solution:
    """Apply 2-opt to every route of a solution."""
    return Solution(
        routes=[two_opt_route(instance, r) for r in solution.routes],
        unserved=list(solution.unserved),
    )


def _copy_routes(routes: list[list[str]]) -> list[list[str]]:
    return [list(r) for r in routes if r]


def simulated_annealing(instance: Instance, seed: int = 42,
                        iterations: int = 4000) -> Solution:
    """Simulated annealing over relocate / swap / 2-opt moves.

    Starts from the nearest-neighbour solution (2-opt polished) and
    only ever moves to feasible solutions, so the result is always
    feasible and never worse than its start.
    """
    rng = random.Random(seed)
    start = two_opt(instance, nearest_neighbour(instance))
    current = _copy_routes(start.routes)
    current_cost = Solution(routes=current).total_distance(instance)
    best = _copy_routes(current)
    best_cost = current_cost

    if not current:
        return start

    for step in range(iterations):
        temperature = 8.0 * (1.0 - step / max(1, iterations)) + 0.05
        candidate = _copy_routes(current)
        move = rng.random()
        if move < 0.45:
            # relocate one stop to a random position in a random route
            src = rng.randrange(len(candidate))
            if not candidate[src]:
                continue
            idx = rng.randrange(len(candidate[src]))
            sid = candidate[src].pop(idx)
            dst = rng.randrange(len(candidate))
            pos = rng.randrange(len(candidate[dst]) + 1)
            candidate[dst].insert(pos, sid)
        elif move < 0.8:
            # swap two stops (possibly across routes)
            flat = [(r, i) for r, route in enumerate(candidate)
                    for i in range(len(route))]
            if len(flat) < 2:
                continue
            (r1, i1), (r2, i2) = rng.sample(flat, 2)
            candidate[r1][i1], candidate[r2][i2] = (
                candidate[r2][i2],
                candidate[r1][i1],
            )
        else:
            # 2-opt reversal inside one route
            r = rng.randrange(len(candidate))
            if len(candidate[r]) < 2:
                continue
            i, j = sorted(rng.sample(range(len(candidate[r])), 2))
            candidate[r][i : j + 1] = candidate[r][i : j + 1][::-1]
        candidate = [r for r in candidate if r]
        sol = Solution(routes=candidate)
        if not sol.is_feasible(instance):
            continue
        cost = sol.total_distance(instance)
        delta = cost - current_cost
        if delta <= 0 or rng.random() < math.exp(-delta / temperature):
            current, current_cost = candidate, cost
            if cost < best_cost:
                best, best_cost = _copy_routes(candidate), cost
    return Solution(routes=best, unserved=list(start.unserved))


def _split(instance: Instance, order: list[str]) -> list[list[str]]:
    """Greedily split a permutation into feasible routes, in order."""
    routes: list[list[str]] = []
    current: list[str] = []
    for sid in order:
        if current and not evaluate_route(instance, current + [sid]).feasible:
            routes.append(current)
            current = [sid]
        else:
            current.append(sid)
    if current:
        routes.append(current)
    return routes


def _order_crossover(rng: random.Random, a: list[str],
                     b: list[str]) -> list[str]:
    """Order crossover (OX): keep a slice of ``a``, fill from ``b``."""
    n = len(a)
    if n < 2:
        return list(a)
    i, j = sorted(rng.sample(range(n), 2))
    child: list[str | None] = [None] * n
    child[i : j + 1] = a[i : j + 1]
    kept = set(a[i : j + 1])
    fill = [sid for sid in b if sid not in kept]
    pos = 0
    for k in range(n):
        if child[k] is None:
            child[k] = fill[pos]
            pos += 1
    return [sid for sid in child if sid is not None]


def genetic_algorithm(instance: Instance, seed: int = 42,
                      population_size: int = 40,
                      generations: int = 60) -> Solution:
    """Genetic algorithm over stop permutations with a greedy split.

    Fitness is total route distance of the split decoding (lower is
    better). The nearest-neighbour order seeds the population, and
    elitism keeps the best individual, so the result is never worse
    than nearest-neighbour + 2-opt.
    """
    rng = random.Random(seed)
    servable, unserved = _partition(instance)
    if not servable:
        return Solution(routes=[], unserved=unserved)

    nn = nearest_neighbour(instance)
    nn_order = nn.served_ids()
    baseline = two_opt(instance, nn)
    baseline_cost = baseline.total_distance(instance)

    _fitness_cache: dict[tuple[str, ...], float] = {}

    def fitness(order: list[str]) -> float:
        key = tuple(order)
        if key not in _fitness_cache:
            _fitness_cache[key] = Solution(
                routes=_split(instance, order)
            ).total_distance(instance)
        return _fitness_cache[key]

    population: list[list[str]] = [list(nn_order)]
    while len(population) < population_size:
        perm = list(servable)
        rng.shuffle(perm)
        population.append(perm)

    best_order = list(nn_order)
    best_cost = fitness(nn_order)
    for _ in range(generations):
        scored = sorted(population, key=fitness)
        if fitness(scored[0]) < best_cost:
            best_order, best_cost = list(scored[0]), fitness(scored[0])
        elites = scored[: max(2, population_size // 10)]
        children: list[list[str]] = [list(e) for e in elites]
        while len(children) < population_size:
            def tournament() -> list[str]:
                picks = rng.sample(scored, min(3, len(scored)))
                return min(picks, key=fitness)

            child = _order_crossover(rng, tournament(), tournament())
            if len(child) >= 2 and rng.random() < 0.3:
                i, j = rng.sample(range(len(child)), 2)
                child[i], child[j] = child[j], child[i]
            children.append(child)
        population = children

    ga_routes = _split(instance, best_order)
    ga_routes = [two_opt_route(instance, r) for r in ga_routes]
    ga_cost = Solution(routes=ga_routes).total_distance(instance)
    if ga_cost <= baseline_cost:
        return Solution(routes=ga_routes, unserved=unserved)
    return baseline


def brute_force(instance: Instance) -> Solution | None:
    """Exact single-vehicle optimum for instances with <= 9 stops.

    Returns ``None`` when the instance is too large or no single
    feasible tour serves every stop.
    """
    if len(instance.stops) > 9:
        return None
    servable, unserved = _partition(instance)
    if unserved:
        return None
    best_route: list[str] | None = None
    best_cost = math.inf
    for perm in itertools.permutations(servable):
        ev = evaluate_route(instance, list(perm))
        if ev.feasible and ev.distance < best_cost:
            best_cost = ev.distance
            best_route = list(perm)
    if best_route is None:
        return None
    return Solution(routes=[best_route], unserved=[])


def solve_all(instance: Instance) -> dict[str, Solution]:
    """Run every solver and return them by name."""
    nn = nearest_neighbour(instance)
    return {
        "nearest-neighbour": nn,
        "nn+2opt": two_opt(instance, nn),
        "simulated-annealing": simulated_annealing(instance),
        "genetic": genetic_algorithm(instance),
    }
