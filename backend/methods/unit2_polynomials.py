import cmath
import math
import numpy as np
from .unit1_roots import bairstow_method


def _poly_eval(coeffs: list, x: float) -> float:
    acc = 0.0
    for c in coeffs:
        acc = acc * x + float(c)
    return acc


def _format_poly_expr(coeffs: list) -> str:
    n = len(coeffs) - 1
    terms = []
    for idx, c in enumerate(coeffs):
        val = float(c)
        if abs(val) < 1e-12:
            continue
        power = n - idx
        mag = f"{abs(val):g}"
        if power == 0:
            term = mag
        elif power == 1:
            term = f"{'' if abs(val) == 1 else mag}x"
        else:
            term = f"{'' if abs(val) == 1 else mag}x^{power}"
        if not terms:
            terms.append(f"-{term}" if val < 0 else term)
        else:
            terms.append(f" - {term}" if val < 0 else f" + {term}")
    return "".join(terms) if terms else "0"


def _sample_poly(coeffs: list, xmin: float, xmax: float, num_pts: int = 241):
    samples = []
    for x in np.linspace(xmin, xmax, num_pts):
        y = _poly_eval(coeffs, float(x))
        samples.append([float(x), float(y) if math.isfinite(y) else None])
    return samples


def _build_poly_plot(coeffs: list, steps: list, kind: str, title: str, converged: bool = True, root=None, extra_x=None):
    if not steps:
        return None

    xs = [float(x) for x in (extra_x or []) if math.isfinite(float(x))]
    for s in steps:
        for k in ("x", "next_x", "x0", "x1", "x2"):
            if k in s and isinstance(s[k], (int, float)) and math.isfinite(s[k]):
                xs.append(float(s[k]))
    if not xs:
        xs = [-2.0, 2.0]

    low, high = min(xs), max(xs)
    span = max(high - low, 2.5)
    center = 0.5 * (low + high)
    xmin = center - span * 0.75
    xmax = center + span * 0.75

    samples = _sample_poly(coeffs, xmin, xmax)
    ys = [y for _, y in samples if y is not None]
    for s in steps:
        for k in ("fx", "x", "next_x", "x1", "x2"):
            if k in s and isinstance(s[k], (int, float)) and math.isfinite(s[k]):
                ys.append(float(s[k]))
        if "samples" in s and isinstance(s["samples"], list):
            ys.extend(py for _, py in s["samples"] if py is not None and math.isfinite(py))
    ys.append(0.0)

    ymin, ymax = min(ys), max(ys)
    yspan = max(ymax - ymin, 0.5)
    ymin -= yspan * 0.1
    ymax += yspan * 0.1

    for s in steps:
        if "partial_coeffs" in s:
            s["parabola"] = [
                [px, py]
                for px, py in _sample_poly(s["partial_coeffs"], xmin, xmax, 81)
                if py is not None
            ]
        elif "stage_coeffs" in s:
            s["samples"] = _sample_poly(s["stage_coeffs"], xmin, xmax, 161)

    return {
        "kind": kind,
        "title": title,
        "expression": _format_poly_expr(coeffs),
        "domain": [xmin, xmax],
        "range": [ymin, ymax],
        "samples": samples,
        "steps": steps,
        "converged": converged,
        "root": root,
    }


# ==========================================
# 2. POLINOMIOS Y ACELERACIÓN (5 MÉTODOS)
# ==========================================

def horner_method(coeffs: list, x0: float):
    a = [float(c) for c in coeffs]
    n = len(a) - 1
    if n < 0:
        return {"success": False, "error": "Lista de coeficientes vacía"}

    x0 = float(x0)
    b = [a[0]]
    c = [a[0]]

    steps = [{
        "step": 0,
        "coeff": a[0],
        "b_val": round(a[0], 8),
        "c_val": round(a[0], 8),
    }]

    for i in range(1, n + 1):
        b_next = a[i] + b[-1] * x0
        b.append(b_next)
        if i < n:
            c_next = b_next + c[-1] * x0
            c.append(c_next)
        else:
            c_next = None

        steps.append({
            "step": i,
            "coeff": a[i],
            "b_val": round(b_next, 8),
            "c_val": round(c_next, 8) if c_next is not None else None,
        })

    px0 = b[-1]
    dpx0 = c[-1] if n >= 1 else 0.0
    quotient_coeffs = [round(val, 8) for val in b[:-1]]

    plot_steps = []
    for i in range(len(b)):
        partial_q = b[: max(1, i)] if i > 0 else [b[0]]
        plot_steps.append({
            "label": f"Paso {i}: b_{n - i} = {round(b[i], 6)}",
            "x": x0,
            "fx": float(px0),
            "slope": float(dpx0),
            "next_x": x0,
            "partial_coeffs": partial_q,
        })

    plot = _build_poly_plot(
        a,
        plot_steps,
        kind="horner",
        title=f"Horner: P(x) = {_format_poly_expr(a)} en x₀ = {x0}",
        converged=True,
        root=round(px0, 8),
        extra_x=[x0],
    )

    return {
        "success": True,
        "x0": x0,
        "p_x0": round(px0, 8),
        "dp_x0": round(dpx0, 8),
        "quotient_coeffs": quotient_coeffs,
        "steps": steps,
        "plot": plot,
    }


def newton_horner_method(coeffs: list, x0: float, tol: float = 1e-6, max_iter: int = 100):
    a = [float(c) for c in coeffs]
    iterations = []
    plot_steps = []
    x = float(x0)

    for i in range(1, max_iter + 1):
        res = horner_method(a, x)
        if not res["success"]:
            return {"converged": False, "error": res["error"], "iterations": iterations}

        px = res["p_x0"]
        dpx = res["dp_x0"]

        if abs(dpx) < 1e-14:
            return {"converged": False, "error": "Derivada igual a cero en Newton-Horner", "iterations": iterations}

        x_next = x - px / dpx
        err = abs((x_next - x) / x_next) * 100 if x_next != 0 else abs(x_next - x)

        iterations.append({
            "iter": i,
            "x_prev": round(x, 8),
            "root_approx": round(x_next, 8),
            "px": round(px, 8),
            "dpx": round(dpx, 8),
            "error_pct": round(err, 6),
        })
        plot_steps.append({
            "x": float(x),
            "fx": float(px),
            "slope": float(dpx),
            "next_x": float(x_next),
        })

        if err < tol or abs(px) < 1e-14:
            final_eval = horner_method(a, x_next)
            if not final_eval["success"]:
                return {
                    "converged": False,
                    "error": final_eval["error"],
                    "iterations": iterations,
                }
            plot = _build_poly_plot(
                a,
                plot_steps,
                kind="newton_horner",
                title=f"Newton-Horner: P(x) = {_format_poly_expr(a)}",
                converged=True,
                root=round(x_next, 8),
            )
            return {
                "converged": True,
                "root": x_next,
                "deflated_coeffs": final_eval["quotient_coeffs"],
                "iterations": iterations,
                "plot": plot,
            }
        x = x_next

    return {"converged": False, "error": "Máximo de iteraciones alcanzado", "iterations": iterations}


def polynomial_deflation_method(coeffs: list, x0: float = 0.0, tol: float = 1e-6, max_iter: int = 100):
    orig_coeffs = [float(c) for c in coeffs]
    current_coeffs = list(orig_coeffs)
    roots_found = []
    deflation_stages = []
    plot_steps = []
    stage = 1

    while len(current_coeffs) - 1 >= 3:
        nh = newton_horner_method(current_coeffs, x0, tol=tol, max_iter=max_iter)
        if not nh["converged"]:
            return {
                "converged": False,
                "error": f"No se encontró raíz real en etapa {stage}: {nh['error']}",
                "roots_found": roots_found,
                "stages": deflation_stages,
            }

        root = nh["root"]
        new_coeffs = nh["deflated_coeffs"]

        roots_found.append({"real": round(root, 8), "imag": 0.0})
        deflation_stages.append({
            "stage": stage,
            "degree": len(current_coeffs) - 1,
            "root": round(root, 8),
            "quotient_coeffs": new_coeffs,
            "iterations": nh["iterations"],
        })
        plot_steps.append({
            "label": f"Etapa {stage} (grado {len(current_coeffs) - 1}): r = {round(root, 6)}",
            "x": float(root),
            "fx": 0.0,
            "next_x": float(root),
            "stage_coeffs": list(current_coeffs),
        })

        current_coeffs = new_coeffs
        x0 = root
        stage += 1

    deg = len(current_coeffs) - 1
    if deg == 2:
        a, b, c = current_coeffs[0], current_coeffs[1], current_coeffs[2]
        if abs(a) < 1e-14:
            return {
                "converged": False,
                "error": "Coeficiente líder nulo en el residual de grado 2",
                "roots_found": roots_found,
                "stages": deflation_stages,
            }
        disc = cmath.sqrt(b**2 - 4 * a * c)
        r1 = (-b + disc) / (2 * a)
        r2 = (-b - disc) / (2 * a)
        roots_found.append({"real": round(r1.real, 8), "imag": round(r1.imag, 8)})
        roots_found.append({"real": round(r2.real, 8), "imag": round(r2.imag, 8)})
        deflation_stages.append({
            "stage": stage,
            "degree": 2,
            "note": "Fórmula cuadrática directa sobre polinomio residual",
            "residual_coeffs": [round(x, 8) for x in current_coeffs],
        })
        plot_steps.append({
            "label": f"Residual grado 2: r₁ = {round(r1.real, 4)}, r₂ = {round(r2.real, 4)}",
            "x": float(r1.real),
            "fx": 0.0,
            "next_x": float(r2.real),
            "stage_coeffs": list(current_coeffs),
        })
    elif deg == 1:
        a, b = current_coeffs[0], current_coeffs[1]
        if abs(a) < 1e-14:
            return {
                "converged": False,
                "error": "Coeficiente líder nulo en el residual de grado 1",
                "roots_found": roots_found,
                "stages": deflation_stages,
            }
        r1 = -b / a
        roots_found.append({"real": round(r1, 8), "imag": 0.0})
        deflation_stages.append({
            "stage": stage,
            "degree": 1,
            "note": "Fórmula lineal directa sobre polinomio residual",
            "residual_coeffs": [round(x, 8) for x in current_coeffs],
        })
        plot_steps.append({
            "label": f"Residual grado 1: r = {round(r1, 6)}",
            "x": float(r1),
            "fx": 0.0,
            "next_x": float(r1),
            "stage_coeffs": list(current_coeffs),
        })
    elif deg == 0:
        deflation_stages.append({
            "stage": stage,
            "degree": 0,
            "note": "Residual constante sin raíces adicionales",
            "residual_coeffs": [round(x, 8) for x in current_coeffs],
        })

    real_roots = [r["real"] for r in roots_found]
    plot = _build_poly_plot(
        orig_coeffs,
        plot_steps,
        kind="deflation",
        title=f"Deflación Polinomial: P(x) = {_format_poly_expr(orig_coeffs)}",
        converged=True,
        root=real_roots[0] if real_roots else None,
        extra_x=real_roots,
    )

    return {
        "converged": True,
        "roots": roots_found,
        "stages": deflation_stages,
        "plot": plot,
    }


def aitken_delta2_method(g, x0: float, tol: float = 1e-6, max_iter: int = 100):
    iterations = []
    plot_steps = []
    x = float(x0)

    for i in range(1, max_iter + 1):
        try:
            x1 = float(g(x))
            x2 = float(g(x1))
        except Exception:
            return {"converged": False, "error": "Error al evaluar g(x) en Aitken", "iterations": iterations}

        denom = x2 - 2.0 * x1 + x
        if abs(denom) < 1e-14:
            iterations.append({
                "iter": i,
                "x0": round(x, 8),
                "x1": round(x1, 8),
                "x2": round(x2, 8),
                "root_approx": round(x2, 8),
                "error_pct": 0.0,
            })
            plot_steps.append({
                "x": float(x),
                "fx": float(x1),
                "x1": float(x1),
                "x2": float(x2),
                "next_x": float(x2),
            })
            break

        x_aitken = x - ((x1 - x) ** 2) / denom
        err = abs((x_aitken - x) / x_aitken) * 100 if x_aitken != 0 else abs(x_aitken - x)

        iterations.append({
            "iter": i,
            "x0": round(x, 8),
            "x1": round(x1, 8),
            "x2": round(x2, 8),
            "root_approx": round(x_aitken, 8),
            "error_pct": round(err, 6),
        })
        plot_steps.append({
            "x": float(x),
            "fx": float(x1),
            "x1": float(x1),
            "x2": float(x2),
            "next_x": float(x_aitken),
        })

        if err < tol:
            x = x_aitken
            break

        x = x_aitken

    if not plot_steps:
        return {"converged": False, "error": "Máximo de iteraciones alcanzado", "iterations": iterations}

    xs = [v for s in plot_steps for v in (s["x"], s["x1"], s["x2"], s["next_x"])]
    low, high = min(xs), max(xs)
    span = max(high - low, 1.5)
    center = 0.5 * (low + high)
    xmin, xmax = center - span * 0.75, center + span * 0.75

    samples = []
    for sx in np.linspace(xmin, xmax, 241):
        try:
            sy = float(g(float(sx)))
            samples.append([float(sx), sy if math.isfinite(sy) else None])
        except Exception:
            samples.append([float(sx), None])

    ys = [y for _, y in samples if y is not None] + xs + [0.0]
    ymin, ymax = min(ys), max(ys)
    yspan = max(ymax - ymin, 0.5)
    ymin -= yspan * 0.1
    ymax += yspan * 0.1

    final_root = iterations[-1]["root_approx"]
    converged = iterations[-1]["error_pct"] < tol or len(iterations) < max_iter

    return {
        "converged": converged,
        "root": final_root,
        "iterations": iterations,
        "plot": {
            "kind": "aitken",
            "title": "Aceleración Aitken Δ²",
            "expression": "",
            "domain": [xmin, xmax],
            "range": [ymin, ymax],
            "samples": samples,
            "steps": plot_steps,
            "converged": converged,
            "root": final_root,
        },
    }