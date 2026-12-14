"""Core model for the Vehicle Route Optimizer.

A vehicle routing problem (VRP) with capacity and time windows, solved
from scratch with the standard library only. Travel time equals
Euclidean distance (1 distance unit = 1 minute), which keeps every
number in the demo checkable by hand.

Times are minutes from the start of the working day (depot opens at
minute 0). No wall-clock or calendar code is used anywhere, so every
run is deterministic.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Stop:
    """One delivery stop."""

    stop_id: str
    x: float
    y: float
    demand: int
    ready: float  # earliest arrival (minutes); waiting is allowed
    due: float  # latest arrival (minutes)
    service: float = 5.0  # minutes spent at the stop


@dataclass(frozen=True)
class Instance:
    """A complete routing instance: one depot plus its stops."""

    name: str
    depot_x: float
    depot_y: float
    stops: tuple[Stop, ...]
    capacity: int
    depot_close: float = 480.0  # vehicles must be back by this minute

    def stop_by_id(self, stop_id: str) -> Stop:
        for stop in self.stops:
            if stop.stop_id == stop_id:
                return stop
        raise KeyError(stop_id)


def distance(ax: float, ay: float, bx: float, by: float) -> float:
    """Euclidean distance between two points."""
    return math.hypot(ax - bx, ay - by)


def depot_distance(instance: Instance, stop: Stop) -> float:
    return distance(instance.depot_x, instance.depot_y, stop.x, stop.y)


def stop_distance(a: Stop, b: Stop) -> float:
    return distance(a.x, a.y, b.x, b.y)


@dataclass
class RouteEvaluation:
    """The checked facts about one route (an ordered list of stop ids)."""

    stop_ids: list[str]
    distance: float
    load: int
    arrivals: list[float]  # arrival minute at each stop, in order
    return_time: float  # minute the vehicle is back at the depot
    feasible: bool
    problems: list[str] = field(default_factory=list)


def evaluate_route(instance: Instance, stop_ids: list[str]) -> RouteEvaluation:
    """Evaluate one route: distance, load, timing, and feasibility.

    A route is feasible when the load fits the vehicle capacity, every
    stop is reached inside its time window (waiting before ``ready``
    is allowed), and the vehicle returns to the depot by
    ``depot_close``. Every violation is listed in ``problems``.
    """
    stops = [instance.stop_by_id(sid) for sid in stop_ids]
    load = sum(s.demand for s in stops)
    problems: list[str] = []
    if load > instance.capacity:
        problems.append(
            f"load {load} exceeds capacity {instance.capacity}"
        )

    total = 0.0
    clock = 0.0
    arrivals: list[float] = []
    prev_x, prev_y = instance.depot_x, instance.depot_y
    for stop in stops:
        leg = distance(prev_x, prev_y, stop.x, stop.y)
        total += leg
        clock += leg
        arrivals.append(clock)
        if clock > stop.due:
            problems.append(
                f"{stop.stop_id} reached at {clock:.1f} after due {stop.due:.1f}"
            )
        if clock < stop.ready:
            clock = stop.ready  # wait at the stop
        clock += stop.service
        prev_x, prev_y = stop.x, stop.y
    back = distance(prev_x, prev_y, instance.depot_x, instance.depot_y)
    total += back
    clock += back
    if clock > instance.depot_close:
        problems.append(
            f"returns at {clock:.1f} after depot close {instance.depot_close:.1f}"
        )
    return RouteEvaluation(
        stop_ids=list(stop_ids),
        distance=total,
        load=load,
        arrivals=arrivals,
        return_time=clock,
        feasible=not problems,
        problems=problems,
    )


@dataclass
class Solution:
    """A full solution: a list of routes plus any unserved stops."""

    routes: list[list[str]]
    unserved: list[tuple[str, str]] = field(default_factory=list)
    # unserved entries are (stop_id, reason) — never silently dropped

    def evaluations(self, instance: Instance) -> list[RouteEvaluation]:
        return [evaluate_route(instance, r) for r in self.routes if r]

    def total_distance(self, instance: Instance) -> float:
        return sum(ev.distance for ev in self.evaluations(instance))

    def makespan(self, instance: Instance) -> float:
        evs = self.evaluations(instance)
        return max((ev.return_time for ev in evs), default=0.0)

    def is_feasible(self, instance: Instance) -> bool:
        return all(ev.feasible for ev in self.evaluations(instance))

    def served_ids(self) -> list[str]:
        return [sid for route in self.routes for sid in route]


def infeasible_reason(instance: Instance, stop: Stop) -> str | None:
    """Why a stop can never be served, even alone in its own route.

    Returns ``None`` when a solo route depot -> stop -> depot is
    feasible, otherwise a plain-English reason.
    """
    if stop.demand > instance.capacity:
        return (
            f"demand {stop.demand} exceeds vehicle capacity "
            f"{instance.capacity}"
        )
    solo = evaluate_route(instance, [stop.stop_id])
    if solo.feasible:
        return None
    return "; ".join(solo.problems)
