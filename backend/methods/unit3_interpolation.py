import numpy as np


def _validate_and_sort_points(x_pts: list, y_pts: list, dy_pts: list = None):
    if len(x_pts) != len(y_pts):
        return None, "x_pts y y_pts deben tener la misma longitud"
    if len(x_pts) < 2:
        return None, "Se requieren al menos 2 puntos para interpolar"
    if len(set(x_pts)) != len(x_pts):
        return None, "Los valores de x no deben repetirse"

    if dy_pts is not None:
        if len(dy_pts) != len(x_pts):
            return None, "dy_pts debe tener la misma longitud que x_pts"
        paired = sorted(zip(x_pts, y_pts, dy_pts), key=lambda p: p[0])
        xs = np.array([float(p[0]) for p in paired], dtype=float)
        ys = np.array([float(p[1]) for p in paired], dtype=float)
        dys = np.array([float(p[2]) for p in paired], dtype=float)
        return (xs, ys, dys), None

    paired = sorted(zip(x_pts, y_pts), key=lambda p: p[0])
    xs = np.array([float(p[0]) for p in paired], dtype=float)
    ys = np.array([float(p[1]) for p in paired], dtype=float)
    return (xs, ys), None


def _sample_curve(eval_fn, x_min: float, x_max: float, num_samples: int = 100):
    grid = np.linspace(x_min, x_max, num_samples)
    return [{"x": round(float(x), 6), "y": round(float(eval_fn(x)), 6)} for x in grid]


def _build_interpolation_plot(kind, xs, ys, eval_fn, x_eval, y_eval, steps, title):
    xmin, xmax = float(xs[0]), float(xs[-1])
    x_eval = float(x_eval)
    y_eval = float(y_eval)
    extrapolation = x_eval < xmin or x_eval > xmax

    low = min(xmin, x_eval)
    high = max(xmax, x_eval)
    span = max(high - low, 1.0)
    dom_min = low - span * 0.08
    dom_max = high + span * 0.08

    samples = [[float(x), float(eval_fn(x))] for x in np.linspace(dom_min, dom_max, 241)]
    nodes = [[float(x), float(y)] for x, y in zip(xs, ys)]

    all_y = [y for _, y in samples] + [y for _, y in nodes] + [y_eval, 0.0]
    ymin, ymax = min(all_y), max(all_y)
    yspan = max(ymax - ymin, 0.1)

    return {
        "kind": kind,
        "title": title,
        "domain": [dom_min, dom_max],
        "range": [ymin - yspan * 0.08, ymax + yspan * 0.08],
        "samples": samples,
        "nodes": nodes,
        "steps": steps,
        "evaluation": [x_eval, y_eval],
        "extrapolation": extrapolation,
    }


# ==========================================
# 14. INTERPOLACIÓN DE VANDERMONDE
# ==========================================
def vandermonde_interpolation(x_pts: list, y_pts: list, x_eval: float):
    data, err = _validate_and_sort_points(x_pts, y_pts)
    if err:
        return {"success": False, "error": err}
    xs, ys = data
    n = len(xs)

    V = np.vander(xs, increasing=True)
    try:
        coeffs_asc = np.linalg.solve(V, ys)
    except np.linalg.LinAlgError:
        return {"success": False, "error": "Matriz de Vandermonde singular o mal condicionada"}

    def poly_eval(val):
        return sum(c * (val ** j) for j, c in enumerate(coeffs_asc))

    y_eval = float(poly_eval(x_eval))
    coeffs_desc = [round(float(c), 8) for c in reversed(coeffs_asc)]

    plot_steps = []
    acc_val = 0.0
    for j in range(n):
        acc_val += float(coeffs_asc[j]) * (float(x_eval) ** j)
        plot_steps.append({
            "label": f"Grado {j}: a_{j}·x^{j}",
            "value": float(acc_val),
            "node_indices": list(range(min(j + 1, n))),
        })

    return {
        "success": True,
        "x_eval": x_eval,
        "y_eval": round(y_eval, 8),
        "coefficients_desc": coeffs_desc,
        "vandermonde_matrix": [[round(float(v), 6) for v in row] for row in V],
        "curve_points": _sample_curve(poly_eval, xs[0], xs[-1]),
        "plot": _build_interpolation_plot(
            "vandermonde", xs, ys, poly_eval, x_eval, y_eval,
            plot_steps, f"Vandermonde · P({x_eval})"
        ),
    }


# ==========================================
# 15. INTERPOLACIÓN DE LAGRANGE
# ==========================================
def lagrange_interpolation(x_pts: list, y_pts: list, x_eval: float):
    data, err = _validate_and_sort_points(x_pts, y_pts)
    if err:
        return {"success": False, "error": err}
    xs, ys = data
    n = len(xs)

    def eval_lagrange(val):
        total = 0.0
        for i in range(n):
            li = 1.0
            for j in range(n):
                if i != j:
                    li *= (val - xs[j]) / (xs[i] - xs[j])
            total += ys[i] * li
        return total

    basis_terms = []
    y_eval = 0.0
    for i in range(n):
        li = 1.0
        for j in range(n):
            if i != j:
                li *= (x_eval - xs[j]) / (xs[i] - xs[j])
        term_val = ys[i] * li
        y_eval += term_val
        basis_terms.append({
            "i": i,
            "x_i": round(float(xs[i]), 6),
            "y_i": round(float(ys[i]), 6),
            "L_i_at_x": round(float(li), 8),
            "contribution": round(float(term_val), 8),
        })

    plot_steps = []
    acc_val = 0.0
    for i in range(n):
        term_val = float(ys[i]) * float(basis_terms[i]["L_i_at_x"])
        acc_val += term_val
        plot_steps.append({
            "label": f"Base L_{i}(x)",
            "contribution": term_val,
            "value": acc_val,
            "node_indices": [i],
        })

    return {
        "success": True,
        "x_eval": x_eval,
        "y_eval": round(float(y_eval), 8),
        "basis_terms": basis_terms,
        "curve_points": _sample_curve(eval_lagrange, xs[0], xs[-1]),
        "plot": _build_interpolation_plot(
            "lagrange", xs, ys, eval_lagrange, x_eval, y_eval,
            plot_steps, f"Polinomio de Lagrange · P({x_eval})"
        ),
    }


# ==========================================
# 16. MÉTODO DE NEVILLE
# ==========================================
def neville_interpolation(x_pts: list, y_pts: list, x_eval: float):
    data, err = _validate_and_sort_points(x_pts, y_pts)
    if err:
        return {"success": False, "error": err}
    xs, ys = data
    n = len(xs)

    def eval_neville(val):
        Q = np.zeros((n, n), dtype=float)
        Q[:, 0] = ys
        for j in range(1, n):
            for i in range(j, n):
                Q[i, j] = ((val - xs[i - j]) * Q[i, j - 1] - (val - xs[i]) * Q[i - 1, j - 1]) / (xs[i] - xs[i - j])
        return Q[n - 1, n - 1]

    Q = np.zeros((n, n), dtype=float)
    Q[:, 0] = ys
    for j in range(1, n):
        for i in range(j, n):
            Q[i, j] = ((x_eval - xs[i - j]) * Q[i, j - 1] - (x_eval - xs[i]) * Q[i - 1, j - 1]) / (xs[i] - xs[i - j])

    table = []
    for i in range(n):
        row = [round(float(Q[i, j]), 8) if j <= i else None for j in range(n)]
        table.append({"i": i, "x_i": round(float(xs[i]), 6), "values": row})

    plot_steps = [
        {
            "label": f"Orden {j}",
            "order": j,
            "value": float(Q[n - 1, j]),
            "node_indices": list(range(n - 1 - j, n)),
        }
        for j in range(n)
    ]

    return {
        "success": True,
        "x_eval": x_eval,
        "y_eval": round(float(Q[n - 1, n - 1]), 8),
        "neville_table": table,
        "curve_points": _sample_curve(eval_neville, xs[0], xs[-1]),
        "plot": _build_interpolation_plot(
            "neville", xs, ys, eval_neville, x_eval, Q[n - 1, n - 1],
            plot_steps, f"Método de Neville · P({x_eval})"
        ),
    }


# ==========================================
# 17. DIFERENCIAS DIVIDIDAS DE NEWTON
# ==========================================
def divided_differences_interpolation(x_pts: list, y_pts: list, x_eval: float):
    data, err = _validate_and_sort_points(x_pts, y_pts)
    if err:
        return {"success": False, "error": err}
    xs, ys = data
    n = len(xs)

    dd = np.zeros((n, n), dtype=float)
    dd[:, 0] = ys
    for j in range(1, n):
        for i in range(n - j):
            dd[i, j] = (dd[i + 1, j - 1] - dd[i, j - 1]) / (xs[i + j] - xs[i])

    newton_coeffs = dd[0, :]

    def eval_newton(val):
        result = newton_coeffs[0]
        prod = 1.0
        for j in range(1, n):
            prod *= (val - xs[j - 1])
            result += newton_coeffs[j] * prod
        return result

    table = []
    for i in range(n):
        row = [round(float(dd[i, j]), 8) if j < n - i else None for j in range(n)]
        table.append({"i": i, "x_i": round(float(xs[i]), 6), "differences": row})

    y_eval = float(eval_newton(x_eval))
    plot_steps = []
    acc_val = float(newton_coeffs[0])
    prod = 1.0
    plot_steps.append({
        "label": "Orden 0: f[x₀]",
        "value": acc_val,
        "node_indices": [0],
    })
    for j in range(1, n):
        prod *= (float(x_eval) - float(xs[j - 1]))
        acc_val += float(newton_coeffs[j]) * prod
        plot_steps.append({
            "label": f"Orden {j}: +f[x₀..x_{j}]",
            "value": acc_val,
            "node_indices": list(range(j + 1)),
        })

    return {
        "success": True,
        "x_eval": x_eval,
        "y_eval": round(y_eval, 8),
        "newton_coefficients": [round(float(c), 8) for c in newton_coeffs],
        "divided_diff_table": table,
        "curve_points": _sample_curve(eval_newton, xs[0], xs[-1]),
        "plot": _build_interpolation_plot(
            "divided_differences", xs, ys, eval_newton, x_eval, y_eval,
            plot_steps, f"Diferencias Divididas · P({x_eval})"
        ),
    }


# ==========================================
# 18. INTERPOLACIÓN DE HERMITE
# ==========================================
def hermite_interpolation(x_pts: list, y_pts: list, dy_pts: list, x_eval: float):
    data, err = _validate_and_sort_points(x_pts, y_pts, dy_pts)
    if err:
        return {"success": False, "error": err}
    xs, ys, dys = data
    n = len(xs)
    m = 2 * n

    z = np.zeros(m, dtype=float)
    Q = np.zeros((m, m), dtype=float)

    for i in range(n):
        z[2 * i] = xs[i]
        z[2 * i + 1] = xs[i]
        Q[2 * i, 0] = ys[i]
        Q[2 * i + 1, 0] = ys[i]
        Q[2 * i + 1, 1] = dys[i]
        if i > 0:
            Q[2 * i, 1] = (Q[2 * i, 0] - Q[2 * i - 1, 0]) / (z[2 * i] - z[2 * i - 1])

    for j in range(2, m):
        for i in range(j, m):
            Q[i, j] = (Q[i, j - 1] - Q[i - 1, j - 1]) / (z[i] - z[i - j])

    hermite_coeffs = np.diag(Q)

    def eval_hermite(val):
        result = hermite_coeffs[0]
        prod = 1.0
        for j in range(1, m):
            prod *= (val - z[j - 1])
            result += hermite_coeffs[j] * prod
        return result

    y_eval = float(eval_hermite(x_eval))
    plot_steps = []
    acc_val = float(hermite_coeffs[0])
    prod = 1.0
    plot_steps.append({
        "label": "Paso 0: H₀",
        "value": acc_val,
        "node_indices": [0],
    })
    for j in range(1, m):
        prod *= (float(x_eval) - float(z[j - 1]))
        acc_val += float(hermite_coeffs[j]) * prod
        active_nodes = sorted(list(set(k // 2 for k in range(j + 1))))
        plot_steps.append({
            "label": f"Paso {j}: orden {j}",
            "value": acc_val,
            "node_indices": active_nodes,
        })

    return {
        "success": True,
        "x_eval": x_eval,
        "y_eval": round(y_eval, 8),
        "hermite_coefficients": [round(float(c), 8) for c in hermite_coeffs],
        "curve_points": _sample_curve(eval_hermite, xs[0], xs[-1]),
        "plot": _build_interpolation_plot(
            "hermite", xs, ys, eval_hermite, x_eval, y_eval,
            plot_steps, f"Interpolación de Hermite · H({x_eval})"
        ),
    }


# ==========================================
# 19. SPLINES CÚBICOS (NATURAL Y SUJETO)
# ==========================================
def cubic_spline_interpolation(
    x_pts: list,
    y_pts: list,
    x_eval: float,
    boundary_type: str = "natural",
    fp0: float = 0.0,
    fpn: float = 0.0,
):
    data, err = _validate_and_sort_points(x_pts, y_pts)
    if err:
        return {"success": False, "error": err}
    xs, ys = data
    n = len(xs) - 1
    h = np.diff(xs)

    if n < 1:
        return {"success": False, "error": "Se requieren al menos 2 puntos para el spline"}

    A = np.zeros((n + 1, n + 1), dtype=float)
    rhs = np.zeros(n + 1, dtype=float)

    for i in range(1, n):
        A[i, i - 1] = h[i - 1]
        A[i, i] = 2.0 * (h[i - 1] + h[i])
        A[i, i + 1] = h[i]
        rhs[i] = 3.0 * ((ys[i + 1] - ys[i]) / h[i] - (ys[i] - ys[i - 1]) / h[i - 1])

    b_type = boundary_type.strip().lower()
    if b_type in ("clamped", "sujeto"):
        A[0, 0] = 2.0 * h[0]
        A[0, 1] = h[0]
        rhs[0] = 3.0 * ((ys[1] - ys[0]) / h[0] - fp0)

        A[n, n - 1] = h[n - 1]
        A[n, n] = 2.0 * h[n - 1]
        rhs[n] = 3.0 * (fpn - (ys[n] - ys[n - 1]) / h[n - 1])
        applied_type = "sujeto"
    else:
        A[0, 0] = 1.0
        A[n, n] = 1.0
        applied_type = "natural"

    try:
        c = np.linalg.solve(A, rhs)
    except np.linalg.LinAlgError:
        return {"success": False, "error": "Sistema del spline singular o mal condicionado"}

    a = ys[:-1].copy()
    b = np.zeros(n, dtype=float)
    d = np.zeros(n, dtype=float)

    segments = []
    for i in range(n):
        b[i] = (ys[i + 1] - ys[i]) / h[i] - (h[i] / 3.0) * (2.0 * c[i] + c[i + 1])
        d[i] = (c[i + 1] - c[i]) / (3.0 * h[i])
        segments.append({
            "segment": i,
            "interval": [round(float(xs[i]), 6), round(float(xs[i + 1]), 6)],
            "a": round(float(a[i]), 8),
            "b": round(float(b[i]), 8),
            "c": round(float(c[i]), 8),
            "d": round(float(d[i]), 8),
        })

    def eval_spline(val):
        if val <= xs[0]:
            idx = 0
        elif val >= xs[-1]:
            idx = n - 1
        else:
            idx = int(np.searchsorted(xs, val) - 1)
            idx = max(0, min(idx, n - 1))
        dx = val - xs[idx]
        return a[idx] + b[idx] * dx + c[idx] * (dx ** 2) + d[idx] * (dx ** 3)

    y_eval = float(eval_spline(x_eval))
    plot_steps = []
    for i in range(n):
        xm = 0.5 * (float(xs[i]) + float(xs[i + 1]))
        plot_steps.append({
            "label": f"Tramo S_{i}(x) [{round(float(xs[i]), 2)}, {round(float(xs[i + 1]), 2)}]",
            "value": float(eval_spline(xm)),
            "node_indices": [i, i + 1],
        })

    return {
        "success": True,
        "boundary_type": applied_type,
        "x_eval": x_eval,
        "y_eval": round(y_eval, 8),
        "segments": segments,
        "curve_points": _sample_curve(eval_spline, xs[0], xs[-1]),
        "plot": _build_interpolation_plot(
            "cubic_spline", xs, ys, eval_spline, x_eval, y_eval,
            plot_steps, f"Spline Cúbico ({applied_type}) · S({x_eval})"
        ),
    }