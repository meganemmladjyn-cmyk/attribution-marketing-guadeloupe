"""Stability of the budget recommendation across saturation assumptions."""

import pandas as pd

from src.optimization.budget_optimizer import optimize_budget

ALPHAS = [0.6, 0.8, 0.9]
EURO_THRESHOLD = 1.0


def check_stability(
    channels: pd.DataFrame,
    total_budget: float,
    min_share: float = 0.7,
    max_share: float = 1.3,
    alphas: list[float] = ALPHAS,
) -> pd.DataFrame:
    """Compare the recommendation's direction under several saturation exponents.

    Args:
        channels: One row per channel, with columns `channel`, `budget` and `value`.
        total_budget: Total amount to allocate, kept constant.
        min_share: Lower bound per channel, as a share of its current budget.
        max_share: Upper bound per channel. Defaults to 1.3.
        alphas: Saturation exponents to compare. Defaults to 0.6, 0.8 and 0.9.

    Returns:
        One row per channel, with columns `channel`, `direction` and `stable`.
        `direction` is "hausse", "baisse", "inchangé" or "incertain".
    """
    # Une allocation par valeur d'alpha
    runs = []
    for alpha in alphas:
        result = optimize_budget(channels, total_budget, alpha, min_share, max_share)
        runs.append(result[["channel", "change_eur"]])

    allocations = pd.concat(runs, ignore_index=True)

    # Sens du mouvement : 1 hausse, -1 baisse, 0 inchangé
    allocations["sens"] = 0
    allocations.loc[allocations["change_eur"] > EURO_THRESHOLD, "sens"] = 1
    allocations.loc[allocations["change_eur"] < -EURO_THRESHOLD, "sens"] = -1

    # Un canal est stable si les trois alphas concordent
    par_canal = allocations.groupby("channel")["sens"].agg(["min", "max"]).reset_index()
    par_canal["stable"] = par_canal["min"] == par_canal["max"]

    par_canal["direction"] = "incertain"
    accord = par_canal["stable"]
    par_canal.loc[accord & (par_canal["min"] == 1), "direction"] = "hausse"
    par_canal.loc[accord & (par_canal["min"] == -1), "direction"] = "baisse"
    par_canal.loc[accord & (par_canal["min"] == 0), "direction"] = "inchangé"

    return par_canal[["channel", "direction", "stable"]]


def overall_verdict(stability: pd.DataFrame) -> str:
    """Return "stable" when every channel agrees across alphas, else "incertain"."""
    return "stable" if stability["stable"].all() else "incertain"