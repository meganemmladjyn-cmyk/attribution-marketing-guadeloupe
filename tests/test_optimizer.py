"""Tests for the budget optimizer's accuracy."""

import pandas as pd
import pytest

from src.optimization.budget_optimizer import optimize_budget


def test_optimizer_equalises_marginal_returns():
    """At the true optimum, one more euro earns the same on every channel."""
    channels = pd.DataFrame(
        {
            "channel": ["A", "B", "C"],
            "budget": [15000.0, 13000.0, 10000.0],
            "value": [32800.0, 29000.0, 21900.0],
        }
    )
    alpha = 0.8
    result = optimize_budget(channels, total_budget=38000.0, alpha=alpha)

    k = channels["value"] / channels["budget"] ** alpha
    marginal = alpha * k * result["recommended_budget"] ** (alpha - 1)

    assert result["recommended_budget"].sum() == pytest.approx(38000.0)
    assert marginal.max() == pytest.approx(marginal.min(), rel=1e-5)