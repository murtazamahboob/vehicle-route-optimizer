"""Command-line interface: ``vrp demo``, ``vrp benchmark``, ``vrp solve``."""

from __future__ import annotations

import argparse
import os
import sys

from .benchmark import benchmark_report
from .instances import benchmark_instances, demo_instance, line_instance
from .report import comparison_report, solution_report, to_svg
from .solvers import solve_all


def _cmd_demo(_args: argparse.Namespace) -> int:
    instance = demo_instance()
    results = solve_all(instance)
    best_name = min(results, key=lambda n: results[n].total_distance(instance))
    best = results[best_name]
    print(comparison_report(instance, results))
    print(solution_report(instance, best, title=f"Best ({best_name})"))
    os.makedirs("outputs", exist_ok=True)
    with open("outputs/demo_report.txt", "w", encoding="utf-8") as fh:
        fh.write(comparison_report(instance, results))
        fh.write(solution_report(instance, best, title=f"Best ({best_name})"))
    with open("outputs/route_map.svg", "w", encoding="utf-8") as fh:
        fh.write(to_svg(instance, best))
    print("Wrote outputs/demo_report.txt and outputs/route_map.svg")
    return 0


def _cmd_benchmark(_args: argparse.Namespace) -> int:
    report = benchmark_report()
    print(report)
    os.makedirs("outputs", exist_ok=True)
    with open("outputs/benchmark_report.txt", "w", encoding="utf-8") as fh:
        fh.write(report)
    return 0 if "ALL PASS" in report else 1


def _cmd_solve(args: argparse.Namespace) -> int:
    if args.instance == "line":
        instance = line_instance()
    elif args.instance == "demo":
        instance = demo_instance()
    else:
        instance = benchmark_instances()[int(args.instance)]
    results = solve_all(instance)
    print(comparison_report(instance, results))
    best_name = min(results, key=lambda n: results[n].total_distance(instance))
    print(solution_report(instance, results[best_name],
                          title=f"Best ({best_name})"))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="vrp",
        description="Vehicle Route Optimizer: capacity- and "
                    "time-window-constrained delivery routing, "
                    "solved from scratch, offline.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="solve the bundled 20-stop demo instance")
    sub.add_parser("benchmark", help="run the seeded ground-truth benchmark")
    solve = sub.add_parser("solve", help="solve one bundled instance")
    solve.add_argument(
        "--instance",
        choices=["line", "demo", "0", "1", "2"],
        default="demo",
        help="line (6 stops), demo (20), or benchmark 0/1/2 (20/50/100)",
    )
    args = parser.parse_args(argv)
    if args.command == "demo":
        return _cmd_demo(args)
    if args.command == "benchmark":
        return _cmd_benchmark(args)
    return _cmd_solve(args)


if __name__ == "__main__":
    sys.exit(main())
