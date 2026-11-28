"""Linear attribution model."""

import pandas as pd


def compute_linear(interactions: pd.DataFrame) -> pd.DataFrame:
    """Split each conversion equally across all touchpoints of its journey.

    Args:
        interactions: One row per touchpoint, with columns `parcours_id`,
            `channel`, `conversion` and `conversion_value`.

    Returns:
        One row per channel, with columns `channel`, `conversions` and `value`.
    """
    converted_ids = interactions.loc[interactions["conversion"] == 1, "parcours_id"]
    touches = interactions[interactions["parcours_id"].isin(converted_ids)].copy()

    journey_length = touches.groupby("parcours_id")["channel"].transform("size")
    touches["weight"] = 1 / journey_length

    journey_value = touches.groupby("parcours_id")["conversion_value"].transform("sum")
    touches["value_share"] = touches["weight"] * journey_value

    credit = touches.groupby("channel").agg(
        conversions=("weight", "sum"),
        value=("value_share", "sum"),
    ).reset_index()

    return credit.sort_values("conversions", ascending=False).reset_index(drop=True)
