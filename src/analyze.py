from src.extract_factors import get_factors, parse_factors
from src.extract_prices import get_all_prices
from src.extract_rates import get_rates, to_daily_rate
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

BENCHMARK = "SPY"


def analyze(portfolio, start, end, mode="weights"):
    """Analyze a portfolio table with columns ticker and amount.

    mode: "weights" (amount is a percent), "dollars" (amount is $ held) or "shares" (amount is share count).
    """
    tickers = list(portfolio["ticker"])
    to_fetch = tickers if BENCHMARK in tickers else tickers + [BENCHMARK]
    results, failed = get_all_prices(to_fetch, start, end)

    if BENCHMARK not in results:
        raise RuntimeError(f"Could not fetch the {BENCHMARK} benchmark.")
    held = [t for t in tickers if t in results]
    if not held:
        raise RuntimeError("None of the tickers could be fetched.")

    prices = build_price_table(results)
    returns = compute_returns(prices)

    # Turn what the user typed into dollar values, then into weights
    held_portfolio = portfolio[portfolio["ticker"].isin(held)].copy()
    if mode == "shares":
        latest_price = prices.ffill().iloc[-1]
        held_portfolio["value"] = held_portfolio["amount"] * held_portfolio["ticker"].map(latest_price)
    else:
        held_portfolio["value"] = held_portfolio["amount"]
    held_portfolio["weight"] = held_portfolio["value"] / held_portfolio["value"].sum()
    total_value = None if mode == "weights" else float(held_portfolio["value"].sum())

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
        "positions": held_portfolio[["ticker", "amount", "value", "weight"]],
        "total_value": total_value,
        "skipped": list(failed),
    }