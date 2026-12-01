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
    """
    calibrated = calibrate_response_curves(channels, alpha)
    k = calibrated["k"].to_numpy()
    current = calibrated["budget"].to_numpy()

    def negative_revenue(spend: np.ndarray) -> float:
        return -float(np.sum(k * spend**alpha))

    constraints = {"type": "eq", "fun": lambda spend: np.sum(spend) - total_budget}
    bounds = [(c * min_share, c * max_share) for c in current]

    result = minimize(
        negative_revenue,
        x0=current,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
    )

    if not result.success:
        raise RuntimeError(f"Optimisation failed: {result.message}")

    recommended = result.x
    return pd.DataFrame(
        {
            "channel": calibrated["channel"],
            "current_budget": current,
            "recommended_budget": recommended,
            "change_eur": recommended - current,
            "change_pct": (recommended - current) / current * 100,
        }
    )
