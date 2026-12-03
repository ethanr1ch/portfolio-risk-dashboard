import numpy as np
import pandas as pd

TRADING_DAYS = 252


def annual_volatility(returns):
    """Standard deviation of daily returns, scaled to a year."""
    return returns.std() * np.sqrt(TRADING_DAYS)


def max_drawdown(returns):
    """Largest peak-to-trough fall in portfolio value, as a negative number."""
    growth = (1 + returns).cumprod()
    peak = growth.cummax()
    return (growth / peak - 1).min()


def historical_var(returns, level=0.95):
    """Value at Risk: the loss you'd only expect to exceed on the worst 5% of days."""
    return -returns.quantile(1 - level)


def beta(asset_returns, market_returns):
    """How much the asset moves per 1% move in the market."""
    return asset_returns.cov(market_returns) / market_returns.var()

def sharpe_ratio(returns, rf_daily):
    """Average excess return per unit of volatility, annualized."""
    excess = (returns - rf_daily).dropna()
    return excess.mean() / excess.std() * np.sqrt(TRADING_DAYS)


def factor_exposure(returns, factors):
    """Regress the portfolio's excess return on the Fama-French factors."""
    data = pd.concat([returns.rename("ret"), factors], axis=1, join="inner").dropna()
    y = data["ret"] - data["RF"]
    X = np.column_stack([np.ones(len(data)), data[["Mkt-RF", "SMB", "HML"]].to_numpy()])

    coefs, *_ = np.linalg.lstsq(X, y.to_numpy(), rcond=None)

    fitted = X @ coefs
    r_squared = 1 - ((y - fitted) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return pd.Series(
        {
            "alpha_annual": coefs[0] * TRADING_DAYS,
            "market": coefs[1],
            "size": coefs[2],
            "value": coefs[3],
            "r_squared": r_squared,
            "days": len(data),
        }
    )