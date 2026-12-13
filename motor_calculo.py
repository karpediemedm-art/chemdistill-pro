from typing import Any, Dict, Optional, Tuple
import numpy as np
import pandas as pd


def y_equilibrio(x: float | np.ndarray, alpha: float) -> float | np.ndarray:
    """Calcula la fracción molar en vapor (y) en equilibrio con (x)."""
    return (alpha * x) / (1.0 + (alpha - 1.0) * x)


def x_equilibrio(y: float, alpha: float) -> float:
    """Calcula la fracción molar en líquido (x) en equilibrio con (y)."""
    return y / (alpha - (alpha - 1.0) * y)


def calcular_reflujo_minimo(
    alpha: float,
    xF: float,
    xD: float,
    q: float,
    eficiencia_murphree: float = 1.0,
) -> float:
    """Calcula el reflujo mínimo (R_min) considerando la curva efectiva de equilibrio (Murphree)."""
    x_grid = np.linspace(0.0001, 0.9999, 2000)
    y_eff = x_grid + eficiencia_murphree * (
        y_equilibrio(x_grid, alpha) - x_grid
    )

    if np.isclose(q, 1.0, atol=1e-4):
        x_pinch = xF
        y_pinch = float(np.interp(x_pinch, x_grid, y_eff))
    elif np.isclose(q, 0.0, atol=1e-4):
        y_pinch = xF
        x_pinch = float(np.interp(y_pinch, y_eff, x_grid))
    else:
        m_q = q / (q - 1.0)
        b_q = -xF / (q - 1.0)
        y_q = m_q * x_grid + b_q
        idx = int(np.argmin(np.abs(y_eff - y_q)))
        x_pinch = float(x_grid[idx])
        y_pinch = float(y_eff[idx])

    if y_pinch <= x_pinch or y_pinch >= xD:
        return 99.0

    r_min = (xD - y_pinch) / (y_pinch - x_pinch)
    return max(0.01, round(float(r_min), 4))


def calcular_interseccion_operacion(
    R: float, xD: float, q: float, xF: float
) -> Tuple[float, float]:
    """Calcula el punto (x_int, y_int) donde cruzan la Línea de Rectificación (LOR) y la línea q."""
    m_lor = R / (R + 1.0)
    b_lor = xD / (R + 1.0)

    if np.isclose(q, 1.0, atol=1e-4):
        x_int = xF
        y_int = m_lor * x_int + b_lor
    elif np.isclose(q, 0.0, atol=1e-4):
        y_int = xF
        x_int = (y_int - b_lor) / m_lor
    else:
        m_q = q / (q - 1.0)
        b_q = -xF / (q - 1.0)
        x_int = (b_q - b_lor) / (m_lor - m_q)
        y_int = m_lor * x_int + b_lor

    return float(x_int), float(y_int)


def simular_destilacion(
    alpha: float,
    F: float,
    xF: float,
    xD: float,
    xB: float,
    R: float,
    q: float,
    eficiencia_murphree: float = 1.0,
) -> Dict[str, Any]:
    """Ejecuta la simulación completa de la columna de destilación binaria."""
    if not (0.0 < xB < xF < xD < 1.0):
        return {
            "error": "Las composiciones deben cumplir estrictamente: 0 < xB < xF < xD < 1."
        }

    r_min = calcular_reflujo_minimo(alpha, xF, xD, q, eficiencia_murphree)
    if r_min >= 90.0:
        return {
            "error": "La pureza solicitada no es alcanzable con esa eficiencia de plato. Aumenta la eficiencia."
        }
    if R <= r_min:
        return {
            "error": f"Reflujo insuficiente (R = {R}). Debe ser mayor al reflujo mínimo efectivo (R_min = {r_min:.3f})."
        }

    D = F * (xF - xB) / (xD - xB)
    B = F - D

    L = R * D
    V = L + D

    L_bar = L + q * F
    V_bar = V - (1.0 - q) * F

    x_int, y_int = calcular_interseccion_operacion(R, xD, q, xF)

    x_grid = np.linspace(0.0, 1.0, 2000)
    y_eff_grid = x_grid + eficiencia_murphree * (
        y_equilibrio(x_grid, alpha) - x_grid
    )

    if y_int >= float(np.interp(x_int, x_grid, y_eff_grid)):
        return {
            "error": "La intersección de las líneas de operación cae sobre o encima de la curva de equilibrio efectiva."
        }

    def x_efectivo(y_val: float) -> float:
        if np.isclose(eficiencia_murphree, 1.0):
            return x_equilibrio(y_val, alpha)
        return float(np.interp(y_val, y_eff_grid, x_grid))

    esc_x = [xD]
    esc_y = [xD]
    tabla_etapas = []

    x_act = xD
    y_act = xD
    num_etapas = 0.0
    plato_alimentacion: Optional[int] = None
    max_iteraciones = 500

    for _ in range(max_iteraciones):
        x_plato = x_efectivo(y_act)
        esc_x.append(x_plato)
        esc_y.append(y_act)

        if x_plato <= xB:
            fraccion = (x_act - xB) / (x_act - x_plato)
            num_etapas += fraccion
            tabla_etapas.append(
                {
                    "Etapa": f"Rehervidor Parcial ({fraccion:.2f})",
                    "Zona": "Fondo",
                    "x (Líquido)": round(x_plato, 4),
                    "y (Vapor)": round(y_act, 4),
                }
            )
            break

        num_etapas += 1.0

        if x_plato >= x_int:
            y_op = (R / (R + 1.0)) * x_plato + (xD / (R + 1.0))
            zona = "Rectificación"
        else:
            if plato_alimentacion is None:
                plato_alimentacion = int(num_etapas)
            m_loa = (y_int - xB) / (x_int - xB)
            y_op = m_loa * (x_plato - xB) + xB
            zona = "Agotamiento"

        tabla_etapas.append(
            {
                "Etapa": f"Etapa {int(num_etapas)}",
                "Zona": zona,
                "x (Líquido)": round(x_plato, 4),
                "y (Vapor)": round(y_act, 4),
            }
        )

        esc_x.append(x_plato)
        esc_y.append(y_op)

        x_act = x_plato
        y_act = y_op
    else:
        return {
            "error": "Se excedió el límite de 500 etapas. Aumenta ligeramente el reflujo R."
        }

    if not np.isclose(eficiencia_murphree, 1.0):
        sim_teorica = simular_destilacion(alpha, F, xF, xD, xB, R, q, 1.0)
        etapas_teoricas = sim_teorica.get("etapas_totales", num_etapas)
        etapas_reales = num_etapas
    else:
        etapas_teoricas = num_etapas
        etapas_reales = num_etapas

    return {
        "error": None,
        "etapas_teoricas": round(etapas_teoricas, 2),
        "etapas_reales": round(etapas_reales, 2),
        "etapas_totales": round(num_etapas, 2),
        "plato_alimentacion": plato_alimentacion or int(np.ceil(num_etapas)),
        "r_min": r_min,
        "flujos": {
            "F": round(F, 2),
            "D": round(D, 2),
            "B": round(B, 2),
            "L": round(L, 2),
            "V": round(V, 2),
            "L_bar": round(L_bar, 2),
            "V_bar": round(V_bar, 2),
        },
        "interseccion": (round(x_int, 4), round(y_int, 4)),
        "escalones": (esc_x, esc_y),
        "x_grid": x_grid,
        "y_eq_grid": y_equilibrio(x_grid, alpha),
        "y_eff_grid": y_eff_grid,
        "tabla_df": pd.DataFrame(tabla_etapas),
    }
