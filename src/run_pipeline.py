import pandas as pd

from src.extract_factors import get_factors, parse_factors
from src.extract_prices import END_DATE, PORTFOLIO_FILE, START_DATE, get_all_prices, load_portfolio
from src.extract_rates import get_rates, to_daily_rate
from src.load import save_outputs
from src.metrics import factor_exposure
from src.scrape_sectors import get_sectors
from src.transform import (
    build_price_table,
    compute_returns,
    holding_metrics,
    portfolio_returns,
    sector_weights,
    summarize,
)


def run():
    # Extract
    portfolio = load_portfolio(PORTFOLIO_FILE)
    tickers = list(portfolio["ticker"])
    results, failed = get_all_prices(tickers, START_DATE, END_DATE)
    if not results:
        raise RuntimeError("No price data could be fetched, so there is nothing to analyze.")
    rf_daily = to_daily_rate(get_rates(START_DATE, END_DATE))
    factors = parse_factors(get_factors())
    sectors = get_sectors(tickers)

    # Transform
    prices = build_price_table(results)
    returns = compute_returns(prices)
    port = portfolio_returns(returns, portfolio)

    # Load
    save_outputs(
        {
            "prices": prices,
            "returns": returns,
            "portfolio_returns": port,
            "holding_metrics": holding_metrics(returns, rf_daily),
            "portfolio_summary": summarize(port, returns["SPY"], rf_daily).rename("value"),
            "factor_exposure": factor_exposure(port, factors).rename("value"),
            "sector_weights": sector_weights(portfolio, sectors),
            "skipped_tickers": pd.Series(list(failed), name="ticker", dtype="object"),
        }
    )


if __name__ == "__main__":
    run()