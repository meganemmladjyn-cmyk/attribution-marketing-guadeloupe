"""Tests for the calculator's input validation."""

import pandas as pd
import pytest

from src.calculator.inputs import build_channel_table
from src.calculator.stability import check_stability, overall_verdict

BASKET = 68.0


def make_rows() -> pd.DataFrame:
    """Build a valid three-channel form entry."""
    return pd.DataFrame(
        {
            "channel": ["Google Ads", "Facebook", "Email"],
            "spend": [1200.0, 800.0, 200.0],
            "sales": [45, 30, 12],
        }
    )


def test_valid_entry_returns_the_optimizer_table():
    result = build_channel_table(make_rows(), BASKET)
    assert list(result.columns) == ["channel", "budget", "value"]
    assert result["budget"].sum() == 2200.0
    assert result["value"].sum() == pytest.approx(87 * BASKET)


def test_zero_spend_is_rejected():
    rows = make_rows().assign(spend=[0.0, 800.0, 200.0])
    with pytest.raises(ValueError, match="supérieure à 0"):
        build_channel_table(rows, BASKET)


def test_single_channel_is_rejected():
    with pytest.raises(ValueError, match="deux canaux"):
        build_channel_table(make_rows().head(1), BASKET)


def test_duplicate_channel_is_rejected():
    rows = make_rows().assign(channel=["Facebook", "Facebook", "Email"])
    with pytest.raises(ValueError, match="une seule fois"):
        build_channel_table(rows, BASKET)


def test_zero_sales_is_accepted():
    rows = make_rows().assign(sales=[0, 30, 12])
    result = build_channel_table(rows, BASKET)
    assert result.loc[0, "value"] == 0.0


def test_zero_basket_is_rejected():
    with pytest.raises(ValueError, match="panier moyen"):
        build_channel_table(make_rows(), 0)

def make_channels() -> pd.DataFrame:
    """Two channels with clearly different returns."""
    return pd.DataFrame(
        {
            "channel": ["Rentable", "Faible"],
            "budget": [1000.0, 1000.0],
            "value": [4000.0, 1000.0],
        }
    )


def test_clear_gap_gives_a_stable_direction():
    result = check_stability(make_channels(), total_budget=2000.0).set_index("channel")
    assert result.loc["Rentable", "direction"] == "hausse"
    assert result.loc["Faible", "direction"] == "baisse"
    assert result["stable"].all()


def test_verdict_is_stable_when_every_channel_agrees():
    stability = pd.DataFrame(
        {
            "channel": ["A", "B"],
            "direction": ["hausse", "baisse"],
            "stable": [True, True],
        }
    )
    assert overall_verdict(stability) == "stable"


def test_verdict_is_uncertain_when_one_channel_switches():
    stability = pd.DataFrame(
        {
            "channel": ["A", "B"],
            "direction": ["hausse", "incertain"],
            "stable": [True, False],
        }
    )
    assert overall_verdict(stability) == "incertain"

def test_empty_spend_is_refused():
    """An empty spend cell names the channel to fix."""
    rows = make_rows()
    rows["spend"] = [1200.0, None, 200.0]
    with pytest.raises(ValueError, match="Il manque la dépense de Facebook"):
        build_channel_table(rows, BASKET)


def test_empty_sales_are_refused():
    """An empty sales cell names the channel to fix."""
    rows = make_rows()
    rows["sales"] = [45, None, 12]
    with pytest.raises(ValueError, match="Il manque les ventes de Facebook"):
        build_channel_table(rows, BASKET)

def test_real_switch_is_reported_as_uncertain():
    """A channel that rises or falls depending on alpha is flagged."""
    channels = pd.DataFrame(
        {
            "channel": ["Google Ads", "Facebook", "Email"],
            "budget": [1000.0, 800.0, 500.0],
            "value": [30 * 68.0, 25 * 68.0, 10 * 68.0],
        }
    )
    stability = check_stability(channels, total_budget=2300.0)
    directions = stability.set_index("channel")["direction"]

    assert directions["Google Ads"] == "incertain"
    assert directions["Facebook"] == "hausse"
    assert directions["Email"] == "baisse"
    assert overall_verdict(stability) == "incertain"