"""Tests for the attribution models."""


import pandas as pd
import pytest

from src.attribution.first_click import compute_first_click
from src.attribution.last_click import compute_last_click
from src.attribution.linear import compute_linear
from src.attribution.time_decay import compute_time_decay
from src.optimization.budget_optimizer import optimize_budget


def make_journeys() -> pd.DataFrame:
    """Build three journeys, one row each, as first/last-click expect them."""
    return pd.DataFrame(
        {
            "parcours_id": ["A_0", "B_0", "C_0"],
            "canaux": ["Facebook", "Instagram > Facebook", "Paid Search"],
            "converti": [1, 1, 0],
            "valeur": [10.0, 20.0, 0.0],
        }
    )


def make_interactions() -> pd.DataFrame:
    """Build the same three journeys, one row per touchpoint."""
    return pd.DataFrame(
        {
            "parcours_id": ["A_0", "B_0", "B_0", "C_0"],
            "channel": ["Facebook", "Instagram", "Facebook", "Paid Search"],
            "conversion": [1, 0, 1, 0],
            "conversion_value": [10.0, 0.0, 20.0, 0.0],
        }
    )


def credit_of(result: pd.DataFrame, channel: str) -> float:
    """Return the conversions credited to one channel, or 0.0 if absent."""
    row = result[result["channel"] == channel]
    return float(row["conversions"].iloc[0]) if len(row) else 0.0


def test_first_click_credits_the_opening_channel():
    result = compute_first_click(make_journeys())
    assert credit_of(result, "Instagram") == 1.0
    assert credit_of(result, "Facebook") == 1.0


def test_last_click_credits_the_closing_channel():
    result = compute_last_click(make_journeys())
    assert credit_of(result, "Facebook") == 2.0
    assert credit_of(result, "Instagram") == 0.0


def test_linear_splits_credit_evenly():
    result = compute_linear(make_interactions())
    assert credit_of(result, "Instagram") == 0.5
    assert credit_of(result, "Facebook") == 1.5


def test_unconverted_journeys_are_excluded():
    assert credit_of(compute_first_click(make_journeys()), "Paid Search") == 0.0
    assert credit_of(compute_linear(make_interactions()), "Paid Search") == 0.0


def test_total_credit_equals_number_of_conversions():
    assert compute_first_click(make_journeys())["conversions"].sum() == 2.0
    assert compute_linear(make_interactions())["conversions"].sum() == 2.0


def make_timed_interactions() -> pd.DataFrame:
    """Build one journey with two touchpoints, 7 days apart."""
    return pd.DataFrame(
        {
            "parcours_id": ["D_0", "D_0"],
            "time": pd.to_datetime(["2018-07-01T00:00:00Z", "2018-07-08T00:00:00Z"]),
            "channel": ["Instagram", "Facebook"],
            "conversion": [0, 1],
            "conversion_value": [0.0, 30.0],
        }
    )


def test_time_decay_favours_the_recent_touchpoint():
    result = compute_time_decay(make_timed_interactions(), half_life_days=7.0)
    assert credit_of(result, "Facebook") == pytest.approx(2 / 3)
    assert credit_of(result, "Instagram") == pytest.approx(1 / 3)


def test_time_decay_credit_sums_to_one_per_journey():
    result = compute_time_decay(make_timed_interactions())
    assert result["conversions"].sum() == pytest.approx(1.0)


def make_channels() -> pd.DataFrame:
    """Build three channels with different ROAS."""
    return pd.DataFrame(
        {
            "channel": ["A", "B", "C"],
            "budget": [1000.0, 1000.0, 1000.0],
            "value": [3000.0, 2000.0, 1000.0],
        }
    )


def test_optimizer_keeps_the_total_budget():
    result = optimize_budget(make_channels(), total_budget=3000.0)
    assert result["recommended_budget"].sum() == pytest.approx(3000.0)


def test_optimizer_respects_the_bounds():
    result = optimize_budget(
        make_channels(), total_budget=3000.0, min_share=0.5, max_share=2.0
    )
    assert (result["recommended_budget"] >= 500.0 - 1e-6).all()
    assert (result["recommended_budget"] <= 2000.0 + 1e-6).all()


def test_optimizer_shifts_budget_towards_the_best_channel():
    result = optimize_budget(make_channels(), total_budget=3000.0).set_index("channel")
    assert result.loc["A", "change_eur"] > 0
    assert result.loc["C", "change_eur"] < 0
