import struct
import cmath
import numpy as np

# ==========================================
# 1.1 ARITMÉTICA DE PUNTO FLOTANTE (IEEE 754)
# ==========================================
def analyze_float(number: float):
    packed32 = struct.pack(">f", number)
    bits32 = "".join(f"{b:08b}" for b in packed32)

    packed64 = struct.pack(">d", number)
    bits64 = "".join(f"{b:08b}" for b in packed64)

    return {
        "input": number,
        "ieee754_32": {
            "sign": bits32[0],
            "exponent": bits32[1:9],
            "mantissa": bits32[9:],
            "binary": f"{bits32[0]} | {bits32[1:9]} | {bits32[9:]}",
        },
        "ieee754_64": {
            "sign": bits64[0],
            "exponent": bits64[1:12],
            "mantissa": bits64[12:],
            "binary": f"{bits64[0]} | {bits64[1:12]} | {bits64[12:]}",
        },
        "machine_epsilon_64": float(np.finfo(np.float64).eps),
        "machine_epsilon_32": float(np.finfo(np.float32).eps),
    }


# ==========================================
# 1.2 MÉTODOS CERRADOS (2)
# ==========================================
def bisection_method(f, a: float, b: float, tol: float = 1e-6, max_iter: int = 100):
    fa, fb = float(f(a)), float(f(b))
    if fa * fb >= 0:
        return {"converged": False, "error": "f(a) y f(b) deben tener signos opuestos", "iterations": []}

    iterations = []
    c_old = a
    for i in range(1, max_iter + 1):
        c = (a + b) / 2.0
        fc = float(f(c))
        err = abs((c - c_old) / c) * 100 if (i > 1 and c != 0) else 100.0

        iterations.append({
          "iter": i,
          "a": round(a, 8),
          "b": round(b, 8),
          "root_approx": round(c, 8),
          "fx": round(fc, 8),
          "error_pct": round(err, 6),
          "geometry": {
              "a": float(a),
              "b": float(b),
              "fa": float(fa),
              "fb": float(fb),
              "x": float(c),
              "fx": float(fc),
              "next_x": float(c),
          },
      })

        if abs(fc) < 1e-14 or (i > 1 and err < tol):
            return {"converged": True, "root": c, "iterations": iterations}

        if fa * fc < 0:
            b, fb = c, fc
        else:
            a, fa = c, fc
        c_old = c

    return {"converged": False, "error": "Máximo de iteraciones alcanzado", "iterations": iterations}


def false_position_method(f, a: float, b: float, tol: float = 1e-6, max_iter: int = 100):
    fa, fb = float(f(a)), float(f(b))
    if fa * fb >= 0:
        return {"converged": False, "error": "f(a) y f(b) deben tener signos opuestos", "iterations": []}

    iterations = []
    c_old = a
    for i in range(1, max_iter + 1):
        c = b - (fb * (a - b)) / (fa - fb)
        fc = float(f(c))
        err = abs((c - c_old) / c) * 100 if (i > 1 and c != 0) else 100.0

        iterations.append({
            "iter": i,
            "a": round(a, 8),
            "b": round(b, 8),
            "root_approx": round(c, 8),
            "fx": round(fc, 8),
            "error_pct": round(err, 6),
            "geometry": {
                "x": float(c),
                "fx": float(fc),
                "next_x": float(c),
                "a": float(a),
                "fa": float(fa),
                "b": float(b),
                "fb": float(fb),
                "mid": float(c),
                "fmid": float(fc),
                "slope": float((fb - fa) / (b - a)) if abs(b - a) > 1e-15 else 0.0,
            },
        })

        if abs(fc) < 1e-14 or (i > 1 and err < tol):
            return {"converged": True, "root": c, "iterations": iterations}

        if fa * fc < 0:
            b, fb = c, fc
        else:
            a, fa = c, fc
        c_old = c

    return {"converged": False, "error": "Máximo de iteraciones alcanzado", "iterations": iterations}

# ==========================================
# 1.3 MÉTODOS ABIERTOS (6)
# ==========================================
def fixed_point_method(g, x0: float, tol: float = 1e-6, max_iter: int = 100):
    iterations = []
    x = float(x0)
    for i in range(1, max_iter + 1):
        try:
            x_next = float(g(x))
        except Exception:
            return {"converged": False, "error": "Divergencia numérica en g(x)", "iterations": iterations}

        if abs(x_next) > 1e12:
            return {"converged": False, "error": "El método diverge hacia infinito", "iterations": iterations}

        err = abs((x_next - x) / x_next) * 100 if x_next != 0 else abs(x_next - x)
        iterations.append({
            "iter": i,
            "x_prev": round(x, 8),
            "root_approx": round(x_next, 8),
            "error_pct": round(err, 6),
            "geometry": {
                "x": float(x),
                "fx": float(x_next),
                "next_x": float(x_next),
            },
        })

        if err < tol:
            return {"converged": True, "root": x_next, "iterations": iterations}
        x = x_next

    return {"converged": False, "error": "Máximo de iteraciones alcanzado", "iterations": iterations}


def newton_raphson_method(f, df, x0: float, tol: float = 1e-6, max_iter: int = 100):
    iterations = []
    x = float(x0)
    for i in range(1, max_iter + 1):
        fx = float(f(x))
        dfx = float(df(x))
        if abs(dfx) < 1e-14:
            return {"converged": False, "error": "Derivada igual a cero (tangente horizontal)", "iterations": iterations}

        x_next = x - fx / dfx
        err = abs((x_next - x) / x_next) * 100 if x_next != 0 else abs(x_next - x)

        iterations.append({
            "iter": i,
            "x_prev": round(x, 8),
            "root_approx": round(x_next, 8),
            "fx": round(float(f(x_next)), 8),
            "dfx": round(dfx, 8),
            "error_pct": round(err, 6),
            "geometry": {
                "x": float(x),
                "fx": float(fx),
                "slope": float(dfx),
                "next_x": float(x_next),
            },
        })

        if err < tol:
            return {"converged": True, "root": x_next, "iterations": iterations}
        x = x_next

    return {"converged": False, "error": "Máximo de iteraciones alcanzado", "iterations": iterations}


def newton_multiple_roots_method(f, df, d2f, x0: float, tol: float = 1e-6, max_iter: int = 100):
    """
    Newton-Raphson modificado para raíces múltiples:
    x_{i+1} = x_i - [f(x_i) * f'(x_i)] / [(f'(x_i))^2 - f(x_i) * f''(x_i)]
    """
    iterations = []
    x = float(x0)
    for i in range(1, max_iter + 1):
        fx = float(f(x))
        dfx = float(df(x))
        d2fx = float(d2f(x))

        denom = (dfx ** 2) - (fx * d2fx)
        if abs(denom) < 1e-14:
            return {"converged": False, "error": "Denominador cercano a cero en Newton modificado", "iterations": iterations}

        x_next = x - (fx * dfx) / denom
        err = abs((x_next - x) / x_next) * 100 if x_next != 0 else abs(x_next - x)
        eff_slope = fx / (x - x_next) if abs(x - x_next) > 1e-15 else dfx
        iterations.append({
            "iter": i,
            "x_prev": round(x, 8),
            "root_approx": round(x_next, 8),
            "fx": round(float(f(x_next)), 8),
            "dfx": round(dfx, 8),
            "d2fx": round(d2fx, 8),
            "error_pct": round(err, 6),
            "geometry": {
                "x": float(x),
                "fx": float(fx),
                "slope": float(eff_slope),
                "next_x": float(x_next),
            },
        })

        if err < tol:
            return {"converged": True, "root": x_next, "iterations": iterations}
        x = x_next

    return {"converged": False, "error": "Máximo de iteraciones alcanzado", "iterations": iterations}


def secant_method(f, x0: float, x1: float, tol: float = 1e-6, max_iter: int = 100):
    iterations = []
    x0, x1 = float(x0), float(x1)
    for i in range(1, max_iter + 1):
        fx0, fx1 = float(f(x0)), float(f(x1))
        if abs(fx1 - fx0) < 1e-14:
            return {"converged": False, "error": "División por cero: f(x1) - f(x0) = 0", "iterations": iterations}

        x2 = x1 - fx1 * (x1 - x0) / (fx1 - fx0)
        err = abs((x2 - x1) / x2) * 100 if x2 != 0 else abs(x2 - x1)

        slope = (fx1 - fx0) / (x1 - x0)
        iterations.append({
          "iter": i,
          "x0": round(x0, 8),
          "x1": round(x1, 8),
          "root_approx": round(x2, 8),
          "fx": round(float(f(x2)), 8),
          "error_pct": round(err, 6),
          "geometry": {
              "previous_x": float(x0),
              "previous_fx": float(fx0),
              "x": float(x1),
              "fx": float(fx1),
              "slope": float(slope),
              "next_x": float(x2),
          },
      })

        if err < tol:
            return {"converged": True, "root": x2, "iterations": iterations}
        x0, x1 = x1, x2

    return {"converged": False, "error": "Máximo de iteraciones alcanzado", "iterations": iterations}


def steffensen_method(f, x0: float, tol: float = 1e-6, max_iter: int = 100):
    """
    Método de Steffensen (aceleración cuadrática sin derivadas):
    x_{i+1} = x_i - [f(x_i)]^2 / [f(x_i + f(x_i)) - f(x_i)]
    """
    iterations = []
    x = float(x0)
    for i in range(1, max_iter + 1):
        fx = float(f(x))
        if abs(fx) < 1e-14:
            iterations.append({
                "iter": i,
                "x_prev": round(x, 8),
                "root_approx": round(x, 8),
                "fx": round(fx, 8),
                "error_pct": 0.0,
                "geometry": {
                    "x": float(x),
                    "fx": float(fx),
                    "aux_x": float(x),
                    "aux_fx": float(fx),
                    "slope": 0.0,
                    "next_x": float(x),
                },
            })
            return {"converged": True, "root": x, "iterations": iterations}

        try:
            fx_plus = float(f(x + fx))
        except Exception:
            return {"converged": False, "error": "Divergencia numérica al evaluar f(x + f(x))", "iterations": iterations}

        denom = fx_plus - fx
        if abs(denom) < 1e-14:
            return {"converged": False, "error": "División por cero en Steffensen", "iterations": iterations}

        x_next = x - (fx ** 2) / denom
        if abs(x_next) > 1e12:
            return {"converged": False, "error": "El método diverge hacia infinito", "iterations": iterations}

        err = abs((x_next - x) / x_next) * 100 if x_next != 0 else abs(x_next - x)

        iterations.append({
            "iter": i,
            "x_prev": round(x, 8),
            "root_approx": round(x_next, 8),
            "fx": round(float(f(x_next)), 8),
            "error_pct": round(err, 6),
            "geometry": {
                "x": float(x),
                "fx": float(fx),
                "aux_x": float(x + fx),
                "aux_fx": float(fx_plus),
                "slope": float((fx_plus - fx) / fx) if abs(fx) > 1e-15 else 0.0,
                "next_x": float(x_next),
            },
        })

        if err < tol:
            return {"converged": True, "root": x_next, "iterations": iterations}
        x = x_next

    return {"converged": False, "error": "Máximo de iteraciones alcanzado", "iterations": iterations}


def muller_method(f, x0: float, x1: float, x2: float, tol: float = 1e-6, max_iter: int = 100):
    iterations = []
    x0, x1, x2 = complex(x0), complex(x1), complex(x2)

    if x0 == x1 or x1 == x2:
        return {"converged": False, "error": "Los puntos iniciales deben ser distintos entre sí", "iterations": iterations}

    for i in range(1, max_iter + 1):
        f0, f1, f2 = f(x0), f(x1), f(x2)
        h1 = x1 - x0
        h2 = x2 - x1
        d1 = (f1 - f0) / h1
        d2 = (f2 - f1) / h2

        a = (d2 - d1) / (h2 + h1)
        b = a * h2 + d2
        c = f2

        disc = cmath.sqrt(b**2 - 4 * a * c)
        denom = b + disc if abs(b + disc) > abs(b - disc) else b - disc

        if denom == 0:
            return {"converged": False, "error": "División por cero en denominador", "iterations": iterations}

        dx = -2 * c / denom
        x3 = x2 + dx
        err = abs(dx / x3) * 100 if x3 != 0 else abs(dx)

        iterations.append({
            "iter": i,
            "x_real": round(x3.real, 8),
            "x_imag": round(x3.imag, 8),
            "fx_abs": round(abs(f(x3)), 8),
            "error_pct": round(err, 6),
            "geometry": {
                "p0": [float(np.real(x0)), float(np.real(f0))],
                "p1": [float(np.real(x1)), float(np.real(f1))],
                "p2": [float(np.real(x2)), float(np.real(f2))],
                "x": float(np.real(x2)),
                "fx": float(np.real(f2)),
                "next_x": float(np.real(x3)),
            },
        })

        if abs(dx) < tol:
            return {
                "converged": True,
                "root": {"real": round(x3.real, 8), "imag": round(x3.imag, 8)},
                "iterations": iterations,
            }

        x0, x1, x2 = x1, x2, x3

    return {"converged": False, "error": "Máximo de iteraciones alcanzado", "iterations": iterations}


def bairstow_method(coeffs: list, r: float = -1.0, s: float = -1.0, tol: float = 1e-6, max_iter: int = 100):
    orig_coeffs = [float(c) for c in coeffs]
    a = list(reversed(orig_coeffs))
    n = len(a) - 1
    if n < 2:
        return {"converged": False, "error": "El polinomio debe ser al menos de grado 2", "iterations": []}

    iterations = []
    plot_steps = []
    for it in range(1, max_iter + 1):
        b = [0.0] * (n + 1)
        c = [0.0] * (n + 1)

        b[n] = a[n]
        b[n - 1] = a[n - 1] + r * b[n]
        for i in range(n - 2, -1, -1):
            b[i] = a[i] + r * b[i + 1] + s * b[i + 2]

        c[n] = b[n]
        c[n - 1] = b[n - 1] + r * c[n]
        for i in range(n - 2, -1, -1):
            c[i] = b[i] + r * c[i + 1] + s * c[i + 2]

        if n == 2:
            if abs(b[2]) < 1e-14:
                return {"converged": False, "error": "Coeficiente líder nulo", "iterations": iterations}
            r_new = -b[1] / b[2]
            s_new = -(b[0] + r_new * b[1]) / b[2]
            dr = r_new - r
            ds = s_new - s
            r, s = r_new, s_new
        else:
            det = c[2] * c[2] - c[3] * c[1]
            if abs(det) < 1e-14:
                r += 0.1
                s += 0.1
                continue

            dr = (-b[1] * c[2] + b[0] * c[3]) / det
            ds = (-b[0] * c[2] + b[1] * c[1]) / det

            r += dr
            s += ds

        err_r = abs(dr / r) * 100 if r != 0 else abs(dr)
        err_s = abs(ds / s) * 100 if s != 0 else abs(ds)

        disc_step = cmath.sqrt(r**2 + 4 * s)
        rx1 = (r + disc_step) / 2.0
        rx2 = (r - disc_step) / 2.0

        iterations.append({
            "iter": it,
            "r": round(r, 8),
            "s": round(s, 8),
            "error_r_pct": round(err_r, 6),
            "error_s_pct": round(err_s, 6),
        })
        plot_steps.append({
            "r": float(r),
            "s": float(s),
            "x": float(rx1.real),
            "fx": 0.0,
            "next_x": float(rx2.real),
        })

        if err_r < tol and err_s < tol:
            x1, x2 = rx1, rx2
            xs_est = [r / 2.0, x1.real, x2.real]
            span = max(max(xs_est) - min(xs_est), 3.0)
            center = 0.5 * (max(xs_est) + min(xs_est))
            xmin, xmax = center - span * 0.85, center + span * 0.85

            def eval_p(xv):
                acc = 0.0
                for coef in orig_coeffs:
                    acc = acc * xv + coef
                return acc

            samples = [[float(xv), float(eval_p(float(xv)))] for xv in np.linspace(xmin, xmax, 241)]
            for ps in plot_steps:
                rr, ss = ps["r"], ps["s"]
                ps["parabola"] = [
                    [float(xv), float(xv * xv - rr * xv - ss)]
                    for xv in np.linspace(xmin, xmax, 81)
                ]

            ys = [py for _, py in samples] + [0.0]
            ymin, ymax = min(ys), max(ys)
            yspan = max(ymax - ymin, 1.0)
            ymin -= yspan * 0.1
            ymax += yspan * 0.1

            return {
                "converged": True,
                "quadratic_factor": f"x^2 - ({round(r, 6)})x - ({round(s, 6)})",
                "roots": [
                    {"real": round(x1.real, 8), "imag": round(x1.imag, 8)},
                    {"real": round(x2.real, 8), "imag": round(x2.imag, 8)},
                ],
                "iterations": iterations,
                "plot": {
                    "kind": "bairstow",
                    "title": f"Bairstow: factor x² - ({round(r, 4)})x - ({round(s, 4)})",
                    "expression": "",
                    "domain": [xmin, xmax],
                    "range": [ymin, ymax],
                    "samples": samples,
                    "steps": plot_steps,
                    "converged": True,
                    "root": round(x1.real, 8),
                },
            }

    return {"converged": False, "error": "Máximo de iteraciones alcanzado", "iterations": iterations}