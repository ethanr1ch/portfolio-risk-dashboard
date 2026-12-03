import numpy as np
import pandas as pd
import pytest

from src.metrics import (
    annual_volatility,
    beta,
    factor_exposure,
    historical_var,
    max_drawdown,
    sharpe_ratio,
)


def test_annual_volatility():
    returns = pd.Series([0.01, 0.03])
    # daily std of these two numbers is 0.01 * sqrt(2)
    assert annual_volatility(returns) == pytest.approx(0.01 * np.sqrt(2) * np.sqrt(252))


def test_max_drawdown():
    # 1.00 -> 1.10 (peak) -> 0.88 -> 0.924. The fall from the peak is 0.88/1.10 - 1 = -20%
    returns = pd.Series([0.10, -0.20, 0.05])
    assert max_drawdown(returns) == pytest.approx(-0.20)


def test_historical_var():
    # 100 returns evenly spread from -5.0% to +4.9%, so the 5th percentile sits at -4.505%
    returns = pd.Series(np.arange(-50, 50) / 1000)
    assert historical_var(returns, 0.95) == pytest.approx(0.04505)


def test_beta_of_a_double_mover_is_two():
    market = pd.Series([0.01, -0.02, 0.03, 0.00])
    assert beta(market * 2, market) == pytest.approx(2.0)

def test_sharpe_ratio():
    returns = pd.Series([0.01, 0.03])
    # excess returns are [0.00, 0.02]: mean 0.01, std 0.01*sqrt(2), so the ratio is sqrt(252)/sqrt(2)
    assert sharpe_ratio(returns, 0.01) == pytest.approx(np.sqrt(126))


def test_factor_exposure_recovers_known_betas():
    rng = np.random.default_rng(0)
    dates = pd.date_range("2024-01-01", periods=200, freq="B")
    factors = pd.DataFrame(
        {
            "Mkt-RF": rng.normal(0, 0.01, 200),
            "SMB": rng.normal(0, 0.005, 200),
            "HML": rng.normal(0, 0.005, 200),
            "RF": 0.0001,
        },
        index=dates,
    )
    # Build a portfolio with betas we chose ourselves, so we know the right answer
    returns = factors["RF"] + 0.0002 + 1.2 * factors["Mkt-RF"] + 0.5 * factors["SMB"] - 0.3 * factors["HML"]

    result = factor_exposure(returns, factors)

    assert result["market"] == pytest.approx(1.2)
    assert result["size"] == pytest.approx(0.5)
    assert result["value"] == pytest.approx(-0.3)
    assert result["alpha_annual"] == pytest.approx(0.0002 * 252)