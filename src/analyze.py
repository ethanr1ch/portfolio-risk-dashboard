from src.extract_factors import get_factors, parse_factors
from src.extract_prices import get_all_prices
from src.extract_rates import get_rates, to_daily_rate
from src.scrape_sectors import get_sectors
from src.metrics import factor_exposure
from src.transform import (
    build_price_table,
    compute_returns,
    holding_metrics,
    portfolio_returns,
    sector_weights,
    summarize,
)

BENCHMARK = "SPY"


def analyze(portfolio, start, end):
    """Run the whole analysis for any portfolio table with columns ticker and weight."""
    tickers = list(portfolio["ticker"])
    to_fetch = tickers if BENCHMARK in tickers else tickers + [BENCHMARK]
    results, failed = get_all_prices(to_fetch, start, end)

    if BENCHMARK not in results:
        raise RuntimeError(f"Could not fetch the {BENCHMARK} benchmark.")
    held = [t for t in tickers if t in results]
    if not held:
        raise RuntimeError("None of the tickers could be fetched.")

    # Re-scale weights over the tickers we actually got
    held_portfolio = portfolio[portfolio["ticker"].isin(held)].copy()
    held_portfolio["weight"] = held_portfolio["weight"] / held_portfolio["weight"].sum()

    prices = build_price_table(results)
    returns = compute_returns(prices)
    port = portfolio_returns(returns[held], held_portfolio)
    rf_daily = to_daily_rate(get_rates(start, end))
    factors = parse_factors(get_factors())

    return {
        "returns": returns,
        "portfolio_returns": port,
        "summary": summarize(port, returns[BENCHMARK], rf_daily),
        "holdings": holding_metrics(returns, rf_daily, BENCHMARK),
        "factor": factor_exposure(port, factors),
        "sectors": sector_weights(held_portfolio, get_sectors(held)),
        "skipped": list(failed),
    }