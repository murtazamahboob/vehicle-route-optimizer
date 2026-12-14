"""Benchmark, report, SVG and CLI tests."""

import os

from vrp.benchmark import run_benchmark
from vrp.cli import main
from vrp.instances import demo_instance
from vrp.report import comparison_report, solution_report, to_svg
from vrp.solvers import solve_all


def test_benchmark_all_pass():
    checks = run_benchmark()
    failed = [(n, d) for n, p, d in checks if not p]
    assert not failed, failed


def test_solution_report_mentions_totals_and_unserved():
    inst = demo_instance()
    results = solve_all(inst)
    report = solution_report(inst, results["nn+2opt"])
    assert "Total distance:" in report
    assert "Unserved stops: none" in report
    assert "Route 1:" in report


def test_comparison_report_lists_every_solver():
    inst = demo_instance()
    report = comparison_report(inst, solve_all(inst))
    for name in ("nearest-neighbour", "nn+2opt",
                 "simulated-annealing", "genetic"):
        assert name in report


def test_svg_is_well_formed_enough():
    inst = demo_instance()
    svg = to_svg(inst, solve_all(inst)["nn+2opt"])
    assert svg.startswith("<svg")
    assert svg.rstrip().endswith("</svg>")
    assert "<polyline" in svg
    assert "depot" in svg
    for stop in inst.stops:
        assert stop.stop_id in svg


def test_cli_demo_writes_outputs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["demo"]) == 0
    assert os.path.exists("outputs/demo_report.txt")
    assert os.path.exists("outputs/route_map.svg")


def test_cli_benchmark_passes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["benchmark"]) == 0
    with open("outputs/benchmark_report.txt", encoding="utf-8") as fh:
        assert "ALL PASS" in fh.read()


def test_cli_solve_line(capsys):
    assert main(["solve", "--instance", "line"]) == 0
    out = capsys.readouterr().out
    assert "120.00" in out
