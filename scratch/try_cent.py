import os

import requests
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("CENT_API_KEY")
print("Key loaded:", bool(key))  # prints True or False, never the key itself
if not key:
    raise SystemExit("CENT_API_KEY is missing from .env")

response = requests.post(
    "https://portal.app.cent-su.org/api/azure/foundry/generate",
    headers={"X-API-KEY": key},
    data={
        "query": "In two sentences, explain to a beginner what a Sharpe ratio of 1.3 means.",
        "max_tokens": 1000,
    },
    timeout=60,
)
print(response.status_code)
print(response.text[:800])