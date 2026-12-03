import json
import os
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

PORTFOLIO_FILE = Path("portfolio.csv")
RAW_FOLDER = Path("data/raw")
PRICE_URL = "https://api.tiingo.com/tiingo/daily/{ticker}/prices"
START_DATE = "2023-12-01"
END_DATE = "2026-11-30"


def load_portfolio(path=PORTFOLIO_FILE):
    """Read the portfolio file and return a DataFrame with ticker and weight."""
    df = pd.read_csv(path)
    df["ticker"] = df["ticker"].str.strip().str.upper()

    total = df["weight"].sum()
    if abs(total - 1.0) > 0.001:
        raise ValueError(f"Weights must sum to 1, but they sum to {total:.3f}")

    return df


def get_prices(ticker, start=START_DATE, end=END_DATE, force=False):
    """Return daily prices for one ticker, using the saved copy when available."""
    cache_file = RAW_FOLDER / f"prices_{ticker}_{start}_{end}.json"

    if cache_file.exists() and not force:
        print(f"Cache hit for {ticker}")
        with open(cache_file) as f:
            return json.load(f)

    api_key = os.getenv("PRICE_API_KEY")
    if not api_key:
        raise RuntimeError("PRICE_API_KEY is missing. Add it to your .env file.")

    print(f"Cache miss for {ticker}, calling the API")
    response = requests.get(
        PRICE_URL.format(ticker=ticker),
        params={"startDate": start, "endDate": end},
        headers={"Authorization": f"Token {api_key}"},
        timeout=15,
    )
    response.raise_for_status()
    data = response.json()

    if not isinstance(data, list) or not data:
        raise ValueError(f"No price data returned for {ticker}")

    RAW_FOLDER.mkdir(parents=True, exist_ok=True)
    with open(cache_file, "w") as f:
        json.dump(data, f)

    return data


def get_all_prices(tickers, start=START_DATE, end=END_DATE):
    """Fetch every ticker. A failure is reported and skipped, not fatal."""
    results = {}
    failed = []
    for ticker in tickers:
        try:
            results[ticker] = get_prices(ticker, start, end)
        except (requests.RequestException, ValueError) as error:
            print(f"Skipping {ticker}: {error}")
            failed.append(ticker)
    return results, failed


if __name__ == "__main__":
    portfolio = load_portfolio()
    prices, failed = get_all_prices(portfolio["ticker"].tolist())
    print(f"Fetched {len(prices)} tickers, skipped {len(failed)}")
    if failed:
        print("Failed:", failed)