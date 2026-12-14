"""Solver tests: feasibility, optimality on known cases, determinism."""

from vrp.instances import (benchmark_instances, demo_instance,
                           line_instance, small_instance)
from vrp.model import Instance, Stop, evaluate_route
from vrp.solvers import (brute_force, genetic_algorithm,
                         nearest_neighbour, simulated_annealing,
                         solve_all, two_opt, two_opt_route)


def _served_all(inst, sol):
    return sorted(sol.served_ids()) == sorted(s.stop_id for s in inst.stops)


def test_nearest_neighbour_serves_everything_feasibly():
    inst = demo_instance()
    sol = nearest_neighbour(inst)
    assert sol.is_feasible(inst)
    assert _served_all(inst, sol)
    assert sol.unserved == []


def test_two_opt_never_worsens():
    for inst in benchmark_instances():
        nn = nearest_neighbour(inst)
        for route in nn.routes:
            before = evaluate_route(inst, route).distance
            after = evaluate_route(inst, two_opt_route(inst, route)).distance
            assert after <= before + 1e-9


def test_two_opt_solution_not_worse_than_nn():
    inst = demo_instance()
    nn = nearest_neighbour(inst)
    improved = two_opt(inst, nn)
    assert improved.total_distance(inst) <= nn.total_distance(inst) + 1e-9
    assert improved.is_feasible(inst)


def test_brute_force_line_optimum():
    inst = line_instance()
    opt = brute_force(inst)
    assert opt is not None
    assert opt.total_distance(inst) == 120.0
    assert opt.is_feasible(inst)


def test_nn_two_opt_matches_line_optimum():
    inst = line_instance()
    sol = two_opt(inst, nearest_neighbour(inst))
    assert sol.total_distance(inst) == 120.0


def test_brute_force_lower_bounds_solvers_on_small():
    inst = small_instance()
    opt = brute_force(inst)
    assert opt is not None
    for sol in solve_all(inst).values():
        assert opt.total_distance(inst) <= sol.total_distance(inst) + 1e-9


def test_brute_force_refuses_large_instances():
    assert brute_force(demo_instance()) is None


def test_simulated_annealing_beats_or_matches_baseline():
    inst = demo_instance()
    baseline = two_opt(inst, nearest_neighbour(inst))
    sa = simulated_annealing(inst)
    assert sa.is_feasible(inst)
    assert _served_all(inst, sa)
    assert sa.total_distance(inst) <= baseline.total_distance(inst) + 1e-9


def test_genetic_beats_or_matches_baseline():
    inst = demo_instance()
    baseline = two_opt(inst, nearest_neighbour(inst))
    ga = genetic_algorithm(inst)
    assert ga.is_feasible(inst)
    assert _served_all(inst, ga)
    assert ga.total_distance(inst) <= baseline.total_distance(inst) + 1e-9


def test_solvers_are_deterministic():
    inst = demo_instance()
    assert simulated_annealing(inst, seed=9).routes == \
        simulated_annealing(inst, seed=9).routes
    assert genetic_algorithm(inst, seed=9).routes == \
        genetic_algorithm(inst, seed=9).routes


def test_unservable_stop_is_reported_with_reason():
    stops = (
        Stop("OK", 10.0, 0.0, demand=1, ready=0.0, due=480.0),
        Stop("BIG", 20.0, 0.0, demand=99, ready=0.0, due=480.0),
    )
    inst = Instance("t", 0.0, 0.0, stops, capacity=10)
    sol = nearest_neighbour(inst)
    assert sol.served_ids() == ["OK"]
    assert len(sol.unserved) == 1
    sid, reason = sol.unserved[0]
    assert sid == "BIG" and "capacity" in reason
    assert sol.is_feasible(inst)


def test_all_solvers_feasible_on_benchmark_instances():
    for inst in benchmark_instances():
        for sol in solve_all(inst).values():
            assert sol.is_feasible(inst)
            assert _served_all(inst, sol)
            assert sol.unserved == []
