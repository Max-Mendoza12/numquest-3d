import math
import numpy as np
import sympy as sp


def _build_linear_system_plot(A: np.ndarray, b: np.ndarray, x_sol: np.ndarray, steps_raw: list, mode: str):
    n = len(x_sol)
    mode_labels = {
        "trivial": "Gauss Trivial",
        "partial": "Gauss Pivoteo Parcial",
        "scaled": "Gauss Pivoteo Escalado",
    }
    title = f"{mode_labels.get(mode, 'Eliminación Gaussiana')} · Solución ({n}×{n})"

    # Perfil de incógnitas x_1 .. x_n como curva discreta
    samples = [[float(i + 1), float(x_sol[i])] for i in range(n)]

    # Si es 2x2 y no vertical, superponer las dos rectas del sistema en torno a la solución
    if n == 2 and abs(A[0, 1]) > 1e-12 and abs(A[1, 1]) > 1e-12:
        cx, cy = float(x_sol[0]), float(x_sol[1])
        span = max(abs(cx), abs(cy), 2.0) * 1.4
        xmin, xmax = cx - span, cx + span
        xs_line = np.linspace(xmin, xmax, 120)
        line1 = [[float(xv), float((b[0] - A[0, 0] * xv) / A[0, 1])] for xv in xs_line]
        line2 = [[float(xv), float((b[1] - A[1, 0] * xv) / A[1, 1])] for xv in xs_line]
        samples = line1 + [[float(xmax), None]] + line2
    else:
        xmin = 0.5
        xmax = float(n) + 0.5

    all_y = [y for _, y in samples if y is not None] + [float(v) for v in x_sol] + [0.0]
    ymin, ymax = min(all_y), max(all_y)
    yspan = max(ymax - ymin, 1.0)

    plot_steps = []
    for idx, st in enumerate(steps_raw):
        U = np.array(st["augmented_matrix"], dtype=float)
        diag_pivot = float(U[idx, idx]) if idx < n else float(x_sol[-1])
        target_x = float(x_sol[0]) if n == 2 else float(idx + 1)
        target_y = float(x_sol[1]) if n == 2 else float(x_sol[min(idx, n - 1)])
        plot_steps.append({
            "label": f"Paso {st['step']}: Pivote fila {st['pivot_row_selected']} = {round(diag_pivot, 6)}",
            "x": float(idx + 1) if n != 2 else float(xmin + (xmax - xmin) * (idx + 1) / (len(steps_raw) + 1)),
            "fx": diag_pivot,
            "slope": 0.0,
            "next_x": target_x,
            "value": target_y,
        })

    # Paso final mostrando el vector solución completo
    sol_summary = ", ".join(f"x{i+1}={round(float(v), 5)}" for i, v in enumerate(x_sol))
    plot_steps.append({
        "label": f"Solución: {sol_summary}",
        "x": float(x_sol[0]) if n == 2 else float(n),
        "fx": float(x_sol[1]) if n == 2 else float(x_sol[-1]),
        "slope": 0.0,
        "next_x": float(x_sol[0]) if n == 2 else float(n),
        "value": float(x_sol[1]) if n == 2 else float(x_sol[-1]),
    })

    return {
        "kind": f"gauss_{mode}",
        "title": title,
        "expression": "",
        "domain": [float(xmin), float(xmax)],
        "range": [float(ymin - yspan * 0.12), float(ymax + yspan * 0.12)],
        "samples": samples,
        "steps": plot_steps,
        "converged": True,
        "root": float(x_sol[0]),
    }


def _build_ode_plot(kind: str, expr_str: str, trajectory: list, method_title: str):
    ts = [float(pt["t"]) for pt in trajectory]
    ys = [float(pt["y"]) for pt in trajectory]

    tmin, tmax = min(ts), max(ts)
    tspan = max(tmax - tmin, 0.5)
    ymin, ymax = min(ys + [0.0]), max(ys + [0.0])
    yspan = max(ymax - ymin, 0.5)

    samples = [[t, y] for t, y in zip(ts, ys)]
    plot_steps = []

    for i in range(1, len(trajectory)):
        t_prev, y_prev = ts[i - 1], ys[i - 1]
        t_curr, y_curr = ts[i], ys[i]
        dt = t_curr - t_prev
        slope = (y_curr - y_prev) / dt if abs(dt) > 1e-14 else 0.0
        plot_steps.append({
            "label": f"Paso {i}: t = {round(t_curr, 5)} · y = {round(y_curr, 6)}",
            "x": t_prev,
            "fx": y_prev,
            "slope": float(slope),
            "next_x": t_curr,
            "value": y_curr,
        })

    if not plot_steps:
        plot_steps.append({
            "label": f"Inicial: t = {ts[0]} · y = {ys[0]}",
            "x": ts[0],
            "fx": ys[0],
            "slope": 0.0,
            "next_x": ts[0],
            "value": ys[0],
        })

    return {
        "kind": kind,
        "title": f"{method_title} · dy/dt = {expr_str}",
        "expression": expr_str,
        "domain": [float(tmin - tspan * 0.05), float(tmax + tspan * 0.05)],
        "range": [float(ymin - yspan * 0.12), float(ymax + yspan * 0.12)],
        "samples": samples,
        "steps": plot_steps,
        "converged": True,
        "root": float(ys[-1]),
    }


# ==========================================
# 28. ELIMINACIÓN GAUSSIANA (TRIVIAL, PARCIAL Y ESCALADO)
# ==========================================
def gaussian_elimination(A_matrix: list, b_vector: list, pivoting: str = "partial"):
    A = np.array(A_matrix, dtype=float)
    b = np.array(b_vector, dtype=float)

    if A.ndim != 2 or A.shape[0] != A.shape[1]:
        return {"success": False, "error": "La matriz A debe ser cuadrada (n x n)"}
    n = A.shape[0]
    if b.shape[0] != n:
        return {"success": False, "error": "El vector b debe tener dimensión n"}

    M = np.hstack([A, b.reshape(-1, 1)])
    mode = pivoting.strip().lower()
    steps = []

    scale_factors = np.max(np.abs(A), axis=1)
    if mode == "scaled" and np.any(scale_factors == 0):
        return {"success": False, "error": "Fila nula detectada; el sistema es singular"}

    for k in range(n - 1):
        pivot_row = k

        if mode == "partial":
            pivot_row = k + int(np.argmax(np.abs(M[k:, k])))
        elif mode == "scaled":
            ratios = np.abs(M[k:, k]) / scale_factors[k:]
            pivot_row = k + int(np.argmax(ratios))
        elif mode == "trivial":
            pivot_row = k
        else:
            return {"success": False, "error": "Modo de pivoteo inválido. Usa 'trivial', 'partial' o 'scaled'"}

        swapped = False
        if pivot_row != k:
            M[[k, pivot_row]] = M[[pivot_row, k]]
            scale_factors[[k, pivot_row]] = scale_factors[[pivot_row, k]]
            swapped = True

        if abs(M[k, k]) < 1e-14:
            return {
                "success": False,
                "error": f"Pivote cero (o casi cero) en columna {k + 1}. Prueba pivoteo parcial o escalado.",
                "steps": steps,
            }

        for i in range(k + 1, n):
            factor = M[i, k] / M[k, k]
            M[i, k:] = M[i, k:] - factor * M[k, k:]
            M[i, k] = 0.0

        steps.append({
            "step": k + 1,
            "pivot_row_selected": int(pivot_row + 1),
            "swapped": swapped,
            "augmented_matrix": [[round(float(val), 8) for val in row] for row in M],
        })

    if abs(M[n - 1, n - 1]) < 1e-14:
        return {"success": False, "error": "Sistema singular o con infinitas soluciones", "steps": steps}

    x = np.zeros(n, dtype=float)
    for i in range(n - 1, -1, -1):
        sum_ax = np.dot(M[i, i + 1:n], x[i + 1:n])
        x[i] = (M[i, n] - sum_ax) / M[i, i]

    return {
        "success": True,
        "pivoting_mode": mode,
        "solution": [round(float(val), 8) for val in x],
        "upper_triangular_augmented": [[round(float(val), 8) for val in row] for row in M],
        "steps": steps,
        "plot": _build_linear_system_plot(A, b, x, steps, mode),
    }


# ==========================================
# UTILIDAD INTERNA PARA EDO: PARSER f(t, y)
# ==========================================
def _compile_ode_function(expr_str: str):
    t_sym, y_sym = sp.symbols("t y")
    clean_expr = expr_str.replace("^", "**")
    sym_expr = sp.sympify(clean_expr)
    f_num = sp.lambdify((t_sym, y_sym), sym_expr, modules=["numpy"])
    return f_num, sym_expr, t_sym, y_sym


# ==========================================
# 29. MÉTODO DE EULER
# ==========================================
def euler_ode(expr_str: str, t0: float, y0: float, tf: float, n_steps: int = 20):
    if n_steps < 1:
        return {"success": False, "error": "n_steps debe ser al menos 1"}
    try:
        f, _, _, _ = _compile_ode_function(expr_str)
    except Exception as e:
        return {"success": False, "error": f"Error al interpretar f(t, y): {e}"}

    t, y = float(t0), float(y0)
    h = (float(tf) - t) / n_steps
    trajectory = [{"step": 0, "t": round(t, 8), "y": round(y, 8), "slope": round(float(f(t, y)), 8)}]

    for i in range(1, n_steps + 1):
        k1 = float(f(t, y))
        y = y + h * k1
        t = t0 + i * h
        trajectory.append({
            "step": i,
            "t": round(t, 8),
            "y": round(y, 8),
            "slope": round(k1, 8),
        })

    return {
        "success": True,
        "method": "Euler",
        "h": round(h, 8),
        "final_t": round(t, 8),
        "final_y": round(y, 8),
        "trajectory": trajectory,
        "plot": _build_ode_plot("euler", expr_str, trajectory, "Método de Euler"),
    }


# ==========================================
# 30. MÉTODO DE TAYLOR DE ORDEN 2
# ==========================================
def taylor_order2_ode(expr_str: str, t0: float, y0: float, tf: float, n_steps: int = 20):
    if n_steps < 1:
        return {"success": False, "error": "n_steps debe ser al menos 1"}
    try:
        f, sym_f, t_sym, y_sym = _compile_ode_function(expr_str)
        df_dt = sp.diff(sym_f, t_sym)
        df_dy = sp.diff(sym_f, y_sym)
        sym_df = sp.simplify(df_dt + df_dy * sym_f)
        df_num = sp.lambdify((t_sym, y_sym), sym_df, modules=["numpy"])
    except Exception as e:
        return {"success": False, "error": f"Error simbólico en Taylor orden 2: {e}"}

    t, y = float(t0), float(y0)
    h = (float(tf) - t) / n_steps
    trajectory = [{"step": 0, "t": round(t, 8), "y": round(y, 8)}]

    for i in range(1, n_steps + 1):
        f_val = float(f(t, y))
        df_val = float(df_num(t, y))
        y = y + h * f_val + 0.5 * (h ** 2) * df_val
        t = t0 + i * h
        trajectory.append({
            "step": i,
            "t": round(t, 8),
            "y": round(y, 8),
            "f_val": round(f_val, 8),
            "df_total": round(df_val, 8),
        })

    return {
        "success": True,
        "method": "Taylor de orden 2",
        "symbolic_total_derivative": str(sym_df),
        "h": round(h, 8),
        "final_t": round(t, 8),
        "final_y": round(y, 8),
        "trajectory": trajectory,
        "plot": _build_ode_plot("taylor2", expr_str, trajectory, "Taylor Orden 2"),
    }


# ==========================================
# 31. MÉTODO DE EULER MODIFICADO (HEUN)
# ==========================================
def modified_euler_ode(expr_str: str, t0: float, y0: float, tf: float, n_steps: int = 20):
    if n_steps < 1:
        return {"success": False, "error": "n_steps debe ser al menos 1"}
    try:
        f, _, _, _ = _compile_ode_function(expr_str)
    except Exception as e:
        return {"success": False, "error": f"Error al interpretar f(t, y): {e}"}

    t, y = float(t0), float(y0)
    h = (float(tf) - t) / n_steps
    trajectory = [{"step": 0, "t": round(t, 8), "y": round(y, 8)}]

    for i in range(1, n_steps + 1):
        k1 = float(f(t, y))
        y_pred = y + h * k1
        t_next = t0 + i * h
        k2 = float(f(t_next, y_pred))
        y = y + 0.5 * h * (k1 + k2)
        t = t_next
        trajectory.append({
            "step": i,
            "t": round(t, 8),
            "y": round(y, 8),
            "k1": round(k1, 8),
            "k2": round(k2, 8),
        })

    return {
        "success": True,
        "method": "Euler modificado",
        "h": round(h, 8),
        "final_t": round(t, 8),
        "final_y": round(y, 8),
        "trajectory": trajectory,
        "plot": _build_ode_plot("modified_euler", expr_str, trajectory, "Euler Modificado (Heun)"),
    }


# ==========================================
# 32. MÉTODO DEL PUNTO MEDIO
# ==========================================
def midpoint_ode(expr_str: str, t0: float, y0: float, tf: float, n_steps: int = 20):
    if n_steps < 1:
        return {"success": False, "error": "n_steps debe ser al menos 1"}
    try:
        f, _, _, _ = _compile_ode_function(expr_str)
    except Exception as e:
        return {"success": False, "error": f"Error al interpretar f(t, y): {e}"}

    t, y = float(t0), float(y0)
    h = (float(tf) - t) / n_steps
    trajectory = [{"step": 0, "t": round(t, 8), "y": round(y, 8)}]

    for i in range(1, n_steps + 1):
        k1 = float(f(t, y))
        k2 = float(f(t + 0.5 * h, y + 0.5 * h * k1))
        y = y + h * k2
        t = t0 + i * h
        trajectory.append({
            "step": i,
            "t": round(t, 8),
            "y": round(y, 8),
            "k1": round(k1, 8),
            "k2_mid": round(k2, 8),
        })

    return {
        "success": True,
        "method": "Punto medio",
        "h": round(h, 8),
        "final_t": round(t, 8),
        "final_y": round(y, 8),
        "trajectory": trajectory,
        "plot": _build_ode_plot("midpoint", expr_str, trajectory, "Punto Medio"),
    }


# ==========================================
# 33. MÉTODO DE RUNGE-KUTTA DE ORDEN 4 (RK4)
# ==========================================
def rk4_ode(expr_str: str, t0: float, y0: float, tf: float, n_steps: int = 20):
    if n_steps < 1:
        return {"success": False, "error": "n_steps debe ser al menos 1"}
    try:
        f, _, _, _ = _compile_ode_function(expr_str)
    except Exception as e:
        return {"success": False, "error": f"Error al interpretar f(t, y): {e}"}

    t, y = float(t0), float(y0)
    h = (float(tf) - t) / n_steps
    trajectory = [{"step": 0, "t": round(t, 8), "y": round(y, 8)}]

    for i in range(1, n_steps + 1):
        k1 = float(f(t, y))
        k2 = float(f(t + 0.5 * h, y + 0.5 * h * k1))
        k3 = float(f(t + 0.5 * h, y + 0.5 * h * k2))
        k4 = float(f(t + h, y + h * k3))

        y = y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        t = t0 + i * h

        trajectory.append({
            "step": i,
            "t": round(t, 8),
            "y": round(y, 8),
            "k1": round(k1, 8),
            "k2": round(k2, 8),
            "k3": round(k3, 8),
            "k4": round(k4, 8),
        })

    return {
        "success": True,
        "method": "Runge-Kutta 4",
        "h": round(h, 8),
        "final_t": round(t, 8),
        "final_y": round(y, 8),
        "trajectory": trajectory,
        "plot": _build_ode_plot("rk4", expr_str, trajectory, "Runge-Kutta 4 (RK4)"),
    }