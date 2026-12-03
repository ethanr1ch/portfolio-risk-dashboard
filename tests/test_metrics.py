import numpy as np
import pandas as pd
import pytest

from src.metrics import annual_volatility, beta, historical_var, max_drawdown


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