"""Text reports and an SVG route map for a solution."""

from __future__ import annotations

from .model import Instance, Solution

_ROUTE_COLOURS = [
    "#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
    "#42d4f4", "#f032e6", "#bfef45", "#469990", "#9a6324",
]


def solution_report(instance: Instance, solution: Solution,
                    title: str = "Solution") -> str:
    """A plain-text report: per-route timeline plus totals."""
    lines = [
        f"{title} — instance {instance.name} "
        f"({len(instance.stops)} stops, capacity {instance.capacity})",
        "",
    ]
    for idx, ev in enumerate(solution.evaluations(instance), start=1):
        lines.append(
            f"Route {idx}: distance {ev.distance:.2f}, load {ev.load}/"
            f"{instance.capacity}, back at depot {ev.return_time:.1f}, "
            f"feasible={ev.feasible}"
        )
        for sid, arrival in zip(ev.stop_ids, ev.arrivals):
            stop = instance.stop_by_id(sid)
            wait = max(0.0, stop.ready - arrival)
            lines.append(
                f"  {sid}: arrive {arrival:.1f} "
                f"(window {stop.ready:.0f}-{stop.due:.0f}, wait {wait:.1f}, "
                f"demand {stop.demand})"
            )
        for problem in ev.problems:
            lines.append(f"  PROBLEM: {problem}")
    lines.append("")
    lines.append(
        f"Total distance: {solution.total_distance(instance):.2f} | "
        f"routes: {len(solution.routes)} | "
        f"makespan: {solution.makespan(instance):.1f} | "
        f"feasible: {solution.is_feasible(instance)}"
    )
    if solution.unserved:
        lines.append("Unserved stops (with reasons, never dropped silently):")
        for sid, reason in solution.unserved:
            lines.append(f"  {sid}: {reason}")
    else:
        lines.append("Unserved stops: none")
    return "\n".join(lines) + "\n"


def comparison_report(instance: Instance,
                      results: dict[str, Solution]) -> str:
    """Compare solvers on one instance, best first."""
    lines = [
        f"Solver comparison — {instance.name} "
        f"({len(instance.stops)} stops)",
        "",
        f"{'solver':<22} {'distance':>10} {'routes':>7} "
        f"{'makespan':>9} {'feasible':>9} {'unserved':>9}",
    ]
    ordered = sorted(
        results.items(), key=lambda kv: kv[1].total_distance(instance)
    )
    for name, sol in ordered:
        lines.append(
            f"{name:<22} {sol.total_distance(instance):>10.2f} "
            f"{len(sol.routes):>7} {sol.makespan(instance):>9.1f} "
            f"{str(sol.is_feasible(instance)):>9} {len(sol.unserved):>9}"
        )
    return "\n".join(lines) + "\n"


def to_svg(instance: Instance, solution: Solution, size: int = 640) -> str:
    """Render routes as an SVG map (depot = square, stops = circles)."""
    pad = 30
    span = float(size - 2 * pad)

    def px(x: float) -> float:
        return pad + (x / 100.0) * span

    def py(y: float) -> float:
        return pad + (1.0 - y / 100.0) * span

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" '
        f'height="{size}" viewBox="0 0 {size} {size}">',
        f'<rect width="{size}" height="{size}" fill="#ffffff"/>',
        f'<text x="{pad}" y="20" font-family="monospace" font-size="13">'
        f"{instance.name}: {len(solution.routes)} routes, "
        f"distance {solution.total_distance(instance):.1f}</text>",
    ]
    by_id = {s.stop_id: s for s in instance.stops}
    for idx, route in enumerate(solution.routes):
        colour = _ROUTE_COLOURS[idx % len(_ROUTE_COLOURS)]
        points = [(instance.depot_x, instance.depot_y)]
        points += [(by_id[sid].x, by_id[sid].y) for sid in route]
        points.append((instance.depot_x, instance.depot_y))
        pts = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in points)
        parts.append(
            f'<polyline points="{pts}" fill="none" stroke="{colour}" '
            f'stroke-width="2"/>'
        )
    for stop in instance.stops:
        parts.append(
            f'<circle cx="{px(stop.x):.1f}" cy="{py(stop.y):.1f}" r="4" '
            f'fill="#222222"><title>{stop.stop_id}</title></circle>'
        )
        parts.append(
            f'<text x="{px(stop.x) + 6:.1f}" y="{py(stop.y) - 4:.1f}" '
            f'font-family="monospace" font-size="9">{stop.stop_id}</text>'
        )
    parts.append(
        f'<rect x="{px(instance.depot_x) - 6:.1f}" '
        f'y="{py(instance.depot_y) - 6:.1f}" width="12" height="12" '
        f'fill="#000000"><title>depot</title></rect>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"
