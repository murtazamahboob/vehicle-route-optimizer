"""Vehicle Route Optimizer: delivery routing from scratch.

Capacity- and time-window-constrained vehicle routing with
nearest-neighbour + 2-opt, simulated annealing, a genetic algorithm,
and an exact brute-force solver for tiny instances. Standard library
only, fully offline, fictional instances only.
"""

from .instances import (benchmark_instances, demo_instance, line_instance,
                        make_instance, small_instance)
from .model import (Instance, Solution, Stop, evaluate_route,
                    infeasible_reason)
from .report import comparison_report, solution_report, to_svg
from .solvers import (brute_force, genetic_algorithm, nearest_neighbour,
                      simulated_annealing, solve_all, two_opt)

__version__ = "1.0.0"

__all__ = [
    "Instance",
    "Solution",
    "Stop",
    "benchmark_instances",
    "brute_force",
    "comparison_report",
    "demo_instance",
    "evaluate_route",
    "genetic_algorithm",
    "infeasible_reason",
    "line_instance",
    "make_instance",
    "nearest_neighbour",
    "simulated_annealing",
    "small_instance",
    "solution_report",
    "solve_all",
    "to_svg",
    "two_opt",
]
