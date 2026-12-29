"""Budget allocation under diminishing returns."""

import numpy as np
import pandas as pd
from scipy.optimize import minimize


def calibrate_response_curves(
    channels: pd.DataFrame, alpha: float = 0.8
) -> pd.DataFrame:
    """Fit a power response curve to each channel's observed point.

    The curve is `revenue = k * spend ** alpha`, with `k` set so that the curve
    passes through the channel's current spend and attributed revenue.

    Args:
        channels: One row per channel, with columns `channel`, `budget` and
            `value` (attributed revenue under the chosen attribution model).
        alpha: Diminishing-returns exponent, between 0 and 1. Defaults to 0.8.

    Returns:
        The input frame with an added `k` column.
    """
    calibrated = channels.copy()
    calibrated["k"] = calibrated["value"] / calibrated["budget"] ** alpha
    return calibrated


def optimize_budget(
    channels: pd.DataFrame,
    total_budget: float,
    alpha: float = 0.8,
    min_share: float = 0.5,
    max_share: float = 2.0,
) -> pd.DataFrame:
    """Find the spend split that maximises total attributed revenue.

    The solver works on multiples of the current budget (1.0 means unchanged)
    rather than on euros. Values close to 1 let it reach the true optimum.

    Args:
        channels: One row per channel, with columns `channel`, `budget` and
            `value`.
        total_budget: Total amount to allocate, kept constant.
        alpha: Diminishing-returns exponent. Defaults to 0.8.
        min_share: Lower bound per channel, as a share of its current budget.
            Defaults to 0.5.
        max_share: Upper bound per channel. Defaults to 2.0.

    Returns:
        One row per channel, with columns `channel`, `current_budget`,
        `recommended_budget`, `change_eur` and `change_pct`.

    Raises:
        RuntimeError: If the solver does not converge.
    """
    calibrated = calibrate_response_curves(channels, alpha)
    k = calibrated["k"].to_numpy()
    current = calibrated["budget"].to_numpy()

    # Mise à l'échelle : tout est exprimé en part du total actuel
    current_revenue = k * current**alpha
    revenue_share = current_revenue / max(current_revenue.sum(), 1.0)
    budget_share = current / total_budget

    def negative_revenue(multiple: np.ndarray) -> float:
        return -float(np.sum(revenue_share * multiple**alpha))

    def gradient(multiple: np.ndarray) -> np.ndarray:
        return -revenue_share * alpha * multiple ** (alpha - 1)

    constraints = {
        "type": "eq",
        "fun": lambda multiple: np.sum(budget_share * multiple) - 1,
        "jac": lambda multiple: budget_share,
    }

    result = minimize(
        negative_revenue,
        x0=np.ones(len(current)),
        jac=gradient,
        method="SLSQP",
        bounds=[(min_share, max_share)] * len(current),
        constraints=constraints,
        options={"ftol": 1e-12, "maxiter": 500},
    )

    if not result.success:
        raise RuntimeError(f"Optimisation failed: {result.message}")

    recommended = result.x * current
    return pd.DataFrame(
        {
            "channel": calibrated["channel"],
            "current_budget": current,
            "recommended_budget": recommended,
            "change_eur": recommended - current,
            "change_pct": (recommended - current) / current * 100,
        }
    )