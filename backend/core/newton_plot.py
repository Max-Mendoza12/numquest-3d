import math
import numpy as np


def _all_values_finite(step: dict) -> bool:
    for v in step.values():
        if isinstance(v, (list, tuple)):
            if not all(isinstance(item, (int, float)) and math.isfinite(item) for item in v):
                return False
        elif isinstance(v, (int, float)):
            if not math.isfinite(v):
                return False
        else:
            return False
    return True


def _build_muller_parabola(p0, p1, p2, num_pts: int = 41):
    x0, y0 = float(p0[0]), float(p0[1])
    x1, y1 = float(p1[0]), float(p1[1])
    x2, y2 = float(p2[0]), float(p2[1])

    xs_nodes = sorted([x0, x1, x2])
    span = max(xs_nodes[-1] - xs_nodes[0], 0.5)
    px_min = xs_nodes[0] - span * 0.25
    px_max = xs_nodes[-1] + span * 0.25

    h1 = x1 - x0
    h2 = x2 - x1
    if abs(h1) < 1e-14 or abs(h2) < 1e-14 or abs(h1 + h2) < 1e-14:
        return []

    d1 = (y1 - y0) / h1
    d2 = (y2 - y1) / h2
    a = (d2 - d1) / (h2 + h1)
    b = a * h2 + d2
    c = y2

    pts = []
    for x in np.linspace(px_min, px_max, num_pts):
        dx = float(x) - x2
        y = a * (dx ** 2) + b * dx + c
        if math.isfinite(y):
            pts.append([round(float(x), 6), round(float(y), 6)])
    return pts


def build_newton_plot(f, result, expression, kind="newton"):
    raw_steps = [
        dict(item["geometry"])
        for item in result.get("iterations", [])
        if "geometry" in item
    ]

    if not raw_steps:
        return None

    steps = []
    for step in raw_steps:
        if not _all_values_finite(step):
            return None
        if kind == "muller" and all(k in step for k in ("p0", "p1", "p2")):
            step["parabola"] = _build_muller_parabola(step["p0"], step["p1"], step["p2"])
        steps.append(step)

    positions = [
        value
        for step in steps
        for value in (step["x"], step["next_x"])
    ]

    if kind in ("bisection", "false_position"):
        positions.extend(
            value for step in steps
            for value in (step["a"], step["b"])
        )
        if kind == "false_position":
            positions.extend(step["mid"] for step in steps)

    if kind == "secant":
        positions.extend(step["previous_x"] for step in steps)

    if kind == "steffensen" and "aux_x" in steps[0]:
        positions.extend(step["aux_x"] for step in steps)

    if kind == "muller" and "p0" in steps[0]:
        positions.extend(
            pt[0]
            for step in steps
            for pt in (step["p0"], step["p1"], step["p2"])
        )

    low, high = min(positions), max(positions)
    span = max(high - low, 2.0)
    center = low + (high - low) / 2

    xmin = center - span * 0.7
    xmax = center + span * 0.7

    if not math.isfinite(xmin) or not math.isfinite(xmax) or xmin >= xmax:
        return None

    samples = []
    with np.errstate(all="ignore"):
        for x in np.linspace(xmin, xmax, 241):
            try:
                y = float(f(float(x)))
                if not math.isfinite(y):
                    y = None
            except (ArithmeticError, TypeError, ValueError):
                y = None
            samples.append([float(x), y])

    values = [y for _, y in samples if y is not None]
    if not values:
        return None

    values.extend(step["fx"] for step in steps)

    if kind in ("bisection", "false_position"):
        values.extend(
            value for step in steps
            for value in (step["fa"], step["fb"])
        )
        if kind == "false_position":
            values.extend(step["fmid"] for step in steps)

    if kind == "secant":
        values.extend(step["previous_fx"] for step in steps)

    if kind == "fixed_point":
        values.extend(value for step in steps for value in (step["x"], step["next_x"]))

    if kind == "steffensen" and "aux_fx" in steps[0]:
        values.extend(step["aux_fx"] for step in steps)

    if kind == "muller" and "p0" in steps[0]:
        values.extend(
            pt[1]
            for step in steps
            for pt in (step["p0"], step["p1"], step["p2"])
        )

    values.append(0.0)

    ymin, ymax = min(values), max(values)
    yspan = max(ymax - ymin, 0.1)

    if not math.isfinite(yspan):
        return None

    ymin -= yspan * 0.08
    ymax += yspan * 0.08

    if not all(map(math.isfinite, [ymin, ymax])) or ymax <= ymin:
        return None

    return {
        "kind": kind,
        "expression": expression,
        "domain": [xmin, xmax],
        "range": [ymin, ymax],
        "samples": samples,
        "steps": steps,
        "converged": result.get("converged", False),
        "root": result.get("root"),
    }