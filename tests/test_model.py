"""Model tests: route evaluation, feasibility, infeasibility reasons."""

from vrp.instances import demo_instance, line_instance
from vrp.model import (Instance, Stop, evaluate_route, infeasible_reason)


def test_line_route_distance_by_hand():
    inst = line_instance()
    ev = evaluate_route(inst, ["L1", "L2", "L3", "L4", "L5", "L6"])
    assert ev.distance == 120.0  # 10+10+10+10+10+10 out, 60 back
    assert ev.feasible
    assert ev.load == 6
    assert ev.return_time == 120.0


def test_reverse_line_route_is_longer():
    inst = line_instance()
    ev = evaluate_route(inst, ["L6", "L5", "L4", "L3", "L2", "L1"])
    # 60 out to L6, 50 back across the stops, 10 home = 120 too on a line,
    # so use a scrambled order instead: out-and-back jumps cost more.
    scrambled = evaluate_route(inst, ["L2", "L5", "L1", "L6", "L3", "L4"])
    assert scrambled.distance > ev.distance


def test_waiting_before_ready_is_allowed():
    stop = Stop("A", 10.0, 0.0, demand=1, ready=100.0, due=200.0,
                service=5.0)
    inst = Instance("t", 0.0, 0.0, (stop,), capacity=10)
    ev = evaluate_route(inst, ["A"])
    assert ev.feasible
    assert ev.arrivals == [10.0]
    assert ev.return_time == 115.0  # wait until 100, serve 5, drive 10 back


def test_late_arrival_is_infeasible():
    stop = Stop("A", 100.0, 0.0, demand=1, ready=0.0, due=50.0,
                service=5.0)
    inst = Instance("t", 0.0, 0.0, (stop,), capacity=10)
    ev = evaluate_route(inst, ["A"])
    assert not ev.feasible
    assert any("after due" in p for p in ev.problems)


def test_over_capacity_is_infeasible():
    stops = (
        Stop("A", 10.0, 0.0, demand=8, ready=0.0, due=480.0),
        Stop("B", 20.0, 0.0, demand=8, ready=0.0, due=480.0),
    )
    inst = Instance("t", 0.0, 0.0, stops, capacity=10)
    ev = evaluate_route(inst, ["A", "B"])
    assert not ev.feasible
    assert any("exceeds capacity" in p for p in ev.problems)


def test_depot_close_is_enforced():
    stop = Stop("A", 200.0, 0.0, demand=1, ready=0.0, due=480.0,
                service=0.0)
    inst = Instance("t", 0.0, 0.0, (stop,), capacity=10, depot_close=300.0)
    ev = evaluate_route(inst, ["A"])
    assert not ev.feasible
    assert any("depot close" in p for p in ev.problems)


def test_infeasible_reason_for_oversized_demand():
    stop = Stop("BIG", 10.0, 0.0, demand=99, ready=0.0, due=480.0)
    inst = Instance("t", 0.0, 0.0, (stop,), capacity=10)
    reason = infeasible_reason(inst, stop)
    assert reason is not None and "exceeds vehicle capacity" in reason


def test_infeasible_reason_none_for_normal_stop():
    inst = demo_instance()
    for stop in inst.stops:
        assert infeasible_reason(inst, stop) is None
