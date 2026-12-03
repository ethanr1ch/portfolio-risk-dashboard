import json
import os
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

RAW_FOLDER = Path("data/raw")
FRED_URL = "https://api.stlouisfed.org/fred/series/observations"
SERIES_ID = "DGS3MO"
START_DATE = "2023-12-01"
END_DATE = "2026-11-30"


def get_rates(start=START_DATE, end=END_DATE, force=False):
    """Return FRED observations for the 3-month Treasury yield, using the cache if present."""
    cache_file = RAW_FOLDER / f"rates_{SERIES_ID}_{start}_{end}.json"

    if cache_file.exists() and not force:
        print("Cache hit for rates")
        with open(cache_file) as f:
            return json.load(f)

    api_key = os.getenv("FRED_API_KEY")
    if not api_key:
        raise RuntimeError("FRED_API_KEY is missing. Add it to your .env file.")

    print("Cache miss for rates, calling FRED")
    response = requests.get(
        FRED_URL,
        params={
            "series_id": SERIES_ID,
            "api_key": api_key,
            "file_type": "json",
            "observation_start": start,
            "observation_end": end,
        },
        timeout=15,
    )
    response.raise_for_status()
    observations = response.json().get("observations", [])

    if not observations:
        raise ValueError("FRED returned no observations")

    RAW_FOLDER.mkdir(parents=True, exist_ok=True)
    with open(cache_file, "w") as f:
        json.dump(observations, f)

    return observations


def to_daily_rate(observations):
    """Turn FRED yields (percent per year) into a daily rate indexed by date."""
    df = pd.DataFrame(observations)[["date", "value"]]
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")  # "." becomes NaN
    yields = df.set_index("date")["value"].ffill().dropna()
    return (yields / 100 / 252).rename("rf_daily")


if __name__ == "__main__":
    observations = get_rates()
    rf = to_daily_rate(observations)
    print("Observations:", len(observations))
    print(rf.head())
    print("Missing values:", rf.isna().sum())