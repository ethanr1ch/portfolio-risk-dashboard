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


def get_prices(ticker, start=START_DATE, end=END_DATE):
    """Fetch daily prices for one ticker from Tiingo, save the raw JSON, and return it."""
    response = requests.get(
        PRICE_URL.format(ticker=ticker),
        params={"startDate": start, "endDate": end},
        headers={"Authorization": f"Token {os.getenv('PRICE_API_KEY')}"},
        timeout=15,
    )
    data = response.json()

    RAW_FOLDER.mkdir(parents=True, exist_ok=True)
    with open(RAW_FOLDER / f"prices_{ticker}.json", "w") as f:
        json.dump(data, f)

    return data


if __name__ == "__main__":
    data = get_prices("AAPL")
    print("Records returned:", len(data))
    print("First record:", data[0])