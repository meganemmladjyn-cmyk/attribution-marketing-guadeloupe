"""Time-decay attribution model."""

import pandas as pd


def compute_time_decay(
    interactions: pd.DataFrame, half_life_days: float = 7.0
) -> pd.DataFrame:
    """Split each conversion across touchpoints, weighted by time to conversion.

    A touchpoint one half-life before the conversion carries half the weight of
    a touchpoint at conversion time. Weights are normalised so that each journey
    distributes exactly one conversion.

    Args:
        interactions: One row per touchpoint, with columns `parcours_id`,
            `time`, `channel`, `conversion` and `conversion_value`.
        half_life_days: Number of days over which a touchpoint loses half its
            weight. Defaults to 7.0.

    Returns:
        One row per channel, with columns `channel`, `conversions` and `value`.
    """
    converted_ids = interactions.loc[interactions["conversion"] == 1, "parcours_id"]
    touches = interactions[interactions["parcours_id"].isin(converted_ids)].copy()

    conversion_time = touches.groupby("parcours_id")["time"].transform("max")
    days_before = (conversion_time - touches["time"]).dt.total_seconds() / 86400

    raw_weight = 0.5 ** (days_before / half_life_days)
    weight_sum = raw_weight.groupby(touches["parcours_id"]).transform("sum")
    touches["weight"] = raw_weight / weight_sum

    journey_value = touches.groupby("parcours_id")["conversion_value"].transform("sum")
    touches["value_share"] = touches["weight"] * journey_value

    credit = touches.groupby("channel").agg(
        conversions=("weight", "sum"),
        value=("value_share", "sum"),
    ).reset_index()

    return credit.sort_values("conversions", ascending=False).reset_index(drop=True)
