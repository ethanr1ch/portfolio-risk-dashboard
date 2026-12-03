import numpy as np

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