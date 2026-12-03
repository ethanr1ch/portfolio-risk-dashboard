import pandas as pd

from src.extract_factors import get_factors, parse_factors
from src.extract_prices import END_DATE, PORTFOLIO_FILE, START_DATE, get_all_prices, load_portfolio
from src.extract_rates import get_rates, to_daily_rate
from src.metrics import (
    annual_volatility,
    beta,
    factor_exposure,
    historical_var,
    max_drawdown,
    sharpe_ratio,
)
from src.scrape_sectors import get_sectors


def build_price_table(results):
    """Turn {ticker: [records]} into one table: a row per date, a column per ticker."""
    frames = []
    for ticker, records in results.items():
        df = pd.DataFrame(records)[["date", "adjClose"]]
        df["ticker"] = ticker
        frames.append(df)

    long = pd.concat(frames, ignore_index=True)
    # Tiingo dates look like 2024-01-02T00:00:00.000Z, so strip the time and timezone
    long["date"] = pd.to_datetime(long["date"]).dt.tz_localize(None).dt.normalize()

    wide = long.pivot(index="date", columns="ticker", values="adjClose")
    return wide.sort_index()


def compute_returns(prices):
    """Daily percentage change for every ticker. The first row has nothing to compare to, so it is dropped."""
    return prices.pct_change().dropna(how="all")


def portfolio_returns(returns, portfolio):
    """Weighted daily return of the whole portfolio."""
    weights = portfolio.set_index("ticker")["weight"].reindex(returns.columns)
    weights = weights / weights.sum()  # if a ticker was skipped, re-scale so weights still sum to 1
    return (returns * weights).sum(axis=1).rename("portfolio")


def summarize(r, market_returns, rf_daily):
    """The five headline risk numbers for one return series."""
    return pd.Series(
        {
            "volatility": annual_volatility(r),
            "sharpe": sharpe_ratio(r, rf_daily),
            "max_drawdown": max_drawdown(r),
            "var_95": historical_var(r),
            "beta_vs_spy": beta(r, market_returns),
        }
    )


def holding_metrics(returns, rf_daily, market="SPY"):
    """One row of risk numbers per holding."""
    return returns.apply(lambda r: summarize(r, returns[market], rf_daily)).T


def sector_weights(portfolio, sectors):
    """Total portfolio weight in each sector."""
    merged = portfolio.merge(sectors, on="ticker", how="left")
    return merged.groupby("sector")["weight"].sum().sort_values(ascending=False)


if __name__ == "__main__":
    portfolio = load_portfolio(PORTFOLIO_FILE)
    results, failed = get_all_prices(list(portfolio["ticker"]), START_DATE, END_DATE)
    prices = build_price_table(results)
    returns = compute_returns(prices)
    port = portfolio_returns(returns, portfolio)

    rf_daily = to_daily_rate(get_rates(START_DATE, END_DATE))
    factors = parse_factors(get_factors())

    print("\nPer-holding metrics")
    print(holding_metrics(returns, rf_daily).round(3))
    print("\nPortfolio summary")
    print(summarize(port, returns["SPY"], rf_daily).round(3))
    print("\nFactor exposure")
    print(factor_exposure(port, factors).round(3))
    print("\nSector weights")
    print(sector_weights(portfolio, get_sectors(list(portfolio["ticker"]))))