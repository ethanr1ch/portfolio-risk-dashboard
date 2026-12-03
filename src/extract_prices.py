from pathlib import Path
import pandas as pd

PORTFOLIO_FILE = Path("portfolio.csv")


def load_portfolio(path=PORTFOLIO_FILE):
    """Read the portfolio file and return a DataFrame with ticker and weight."""
    df = pd.read_csv(path)
    df["ticker"] = df["ticker"].str.strip().str.upper()

    total = df["weight"].sum()
    if abs(total - 1.0) > 0.001:
        raise ValueError(f"Weights must sum to 1, but they sum to {total:.3f}")

    return df


if __name__ == "__main__":
    portfolio = load_portfolio()
    print(portfolio)
    print("Tickers:", portfolio["ticker"].tolist())