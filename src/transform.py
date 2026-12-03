import pandas as pd

from src.extract_prices import END_DATE, PORTFOLIO_FILE, START_DATE, get_all_prices, load_portfolio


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
if __name__ == "__main__":
    portfolio = load_portfolio(PORTFOLIO_FILE)
    results, failed = get_all_prices(list(portfolio["ticker"]), START_DATE, END_DATE)
    prices = build_price_table(results)
    returns = compute_returns(prices)
    port = portfolio_returns(returns, portfolio)

    print(returns.shape)
    print(port.describe())
    print("Worst day:", port.idxmin().date(), round(port.min(), 4))
    print("Best day:", port.idxmax().date(), round(port.max(), 4))