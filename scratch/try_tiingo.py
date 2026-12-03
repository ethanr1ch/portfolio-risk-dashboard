import os
import requests
from dotenv import load_dotenv

load_dotenv()

# Tiingo test
r = requests.get(
    "https://api.tiingo.com/tiingo/daily/AAPL/prices",
    params={"startDate": "2023-12-01", "endDate": "2026-11-30"},
    headers={"Authorization": f"Token {os.getenv('PRICE_API_KEY')}"},
    timeout=15,
)
print("Tiingo status:", r.status_code)
print(r.json()[:2])

# FRED test
r = requests.get(
    "https://api.stlouisfed.org/fred/series/observations",
    params={
        "series_id": "DGS3MO",
        "api_key": os.getenv("FRED_API_KEY"),
        "file_type": "json",
        "observation_start": "2026-11-01",
    },
    timeout=15,
)
print("FRED status:", r.status_code)
print(r.json()["observations"][:3])