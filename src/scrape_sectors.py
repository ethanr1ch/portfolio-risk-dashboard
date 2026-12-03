import io
from pathlib import Path

import pandas as pd
from playwright.sync_api import sync_playwright

RAW_FOLDER = Path("data/raw")
PROCESSED_FOLDER = Path("data/processed")
SECTOR_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
HTML_CACHE = RAW_FOLDER / "sp500_wikipedia.html"


def fetch_page(force=False):
    """Return the saved Wikipedia page, loading it with Playwright if needed."""
    if HTML_CACHE.exists() and not force:
        print("Cache hit for sector page")
        return HTML_CACHE.read_text(encoding="utf-8")

    print("Cache miss for sector page, opening the browser")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(SECTOR_URL, timeout=30000)
        page.wait_for_selector("table")
        html = page.content()
        browser.close()

    RAW_FOLDER.mkdir(parents=True, exist_ok=True)
    HTML_CACHE.write_text(html, encoding="utf-8")
    return html


def parse_sectors(html):
    needed = ["Symbol", "Security", "GICS Sector"]

    # Read every table on the page, then keep the one that has our columns.
    tables = pd.read_html(io.StringIO(html), flavor="lxml")
    df = next((t for t in tables if all(col in t.columns for col in needed)), None)
    if df is None:
        raise ValueError(
            f"No table with columns {needed} found. "
            "Wikipedia may have changed the page layout."
        )

    df = df[needed].rename(
        columns={"Symbol": "ticker", "Security": "company", "GICS Sector": "sector"}
    )
    # Wikipedia writes BRK.B, our price source uses BRK-B
    df["ticker"] = (
        df["ticker"].str.strip().str.upper().str.replace(".", "-", regex=False)
    )
    return df


def get_sectors(tickers):
    """Return a DataFrame of ticker and sector for the tickers you hold."""
    sectors = parse_sectors(fetch_page())
    held = pd.DataFrame({"ticker": [t.strip().upper() for t in tickers]})
    result = held.merge(sectors[["ticker", "sector"]], on="ticker", how="left")
    result["sector"] = result["sector"].fillna("Not in S&P 500 list")
    return result


if __name__ == "__main__":
    tickers = pd.read_csv("portfolio.csv")["ticker"].tolist()
    result = get_sectors(tickers)
    print(result)

    PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)
    result.to_csv(PROCESSED_FOLDER / "sectors.csv", index=False)
    print("Saved data/processed/sectors.csv")