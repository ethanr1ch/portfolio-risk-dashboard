import sys
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # lets Streamlit find our src package
from src.analyze import analyze  # noqa: E402

MAX_TICKERS = 25

st.set_page_config(page_title="Portfolio Risk Dashboard", layout="wide")


def clean(table):
    """Tidy what the user typed: uppercase tickers, drop blanks, merge duplicates, scale weights to 100%."""
    df = table.dropna(subset=["ticker", "weight_pct"]).copy()
    df["ticker"] = df["ticker"].str.strip().str.upper().str.replace(".", "-", regex=False)
    df = df[(df["ticker"] != "") & (df["weight_pct"] > 0)]
    if df.empty:
        return pd.DataFrame(columns=["ticker", "weight"])
    df = df.groupby("ticker", as_index=False)["weight_pct"].sum()
    df["weight"] = df["weight_pct"] / df["weight_pct"].sum()
    return df[["ticker", "weight"]]


@st.cache_data(show_spinner="Fetching data and computing risk...")
def run_analysis(portfolio, start, end):
    """Cached, so the same portfolio and dates never recompute."""
    return analyze(portfolio, start.isoformat(), end.isoformat())


# Sidebar: the user's portfolio
default = pd.read_csv("portfolio.csv")
default["weight_pct"] = default["weight"] * 100

st.sidebar.header("Your portfolio")
with st.sidebar.form("portfolio_form"):
    start = st.date_input("Start date", date(2023, 12, 1))
    end = st.date_input("End date", date(2026, 11, 30))
    table = st.data_editor(
        default[["ticker", "weight_pct"]],
        num_rows="dynamic",
        hide_index=True,
        column_config={"weight_pct": st.column_config.NumberColumn("Weight (%)", min_value=0.0, format="%.1f")},
    )
    st.form_submit_button("Analyze", type="primary")
st.sidebar.caption("Weights are scaled to add up to 100%. Add or delete rows in the table.")

portfolio = clean(table)
if portfolio.empty:
    st.error("Enter at least one ticker with a weight above 0.")
    st.stop()
if len(portfolio) > MAX_TICKERS:
    st.error(f"Please use {MAX_TICKERS} tickers or fewer.")
    st.stop()
if start >= end:
    st.error("The start date must be before the end date.")
    st.stop()

try:
    result = run_analysis(portfolio, start, end)
except (RuntimeError, ValueError, requests.RequestException) as error:
    st.error(f"Could not run the analysis: {error}")
    st.stop()

summary = result["summary"]
returns = result["returns"]
port = result["portfolio_returns"]
fx = result["factor"]

st.title("Portfolio Risk Dashboard")
st.caption(
    f"Daily data {returns.index.min().date()} to {returns.index.max().date()}. "
    "Educational project, not investment advice."
)

if result["skipped"]:
    st.warning(f"These tickers could not be fetched and are excluded: {', '.join(result['skipped'])}")

# Headline numbers
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Annual volatility", f"{summary['volatility']:.1%}")
c2.metric("Sharpe ratio", f"{summary['sharpe']:.2f}")
c3.metric("Max drawdown", f"{summary['max_drawdown']:.1%}")
c4.metric("Daily VaR (95%)", f"{summary['var_95']:.2%}")
c5.metric("Beta vs SPY", f"{summary['beta_vs_spy']:.2f}")

# Growth of $10,000
st.subheader("Growth of $10,000")
growth = (1 + pd.DataFrame({"Portfolio": port, "SPY": returns["SPY"]})).cumprod() * 10_000
fig = px.line(
    growth,
    labels={"value": "Value ($)", "date": "Date", "variable": ""},
    color_discrete_map={"Portfolio": "#2ECC71", "SPY": "#9AA0A6"},
)
st.plotly_chart(fig, use_container_width=True)

# Sector weights and factor exposure, side by side
sectors = result["sectors"].rename_axis("Sector").reset_index()
left, right = st.columns(2)
with left:
    st.subheader("Sector weights")
    fig_sector = px.bar(
        sectors.sort_values("weight"), x="weight", y="Sector", orientation="h", text_auto=".0%"
    )
    st.plotly_chart(fig_sector, use_container_width=True)
with right:
    st.subheader("Factor exposure")
    fig_fx = px.bar(
        fx.loc[["market", "size", "value"]].rename_axis("Factor").reset_index(),
        x="Factor",
        y=0,
        text_auto=".2f",
        labels={"0": "Exposure"},
    )
    st.plotly_chart(fig_fx, use_container_width=True)
    st.caption(
        f"Fama-French 3-factor regression on {int(fx['days'])} days "
        f"(R² = {fx['r_squared']:.2f}). Factor data ends 2026-09-30."
    )

# Correlation heatmap
st.subheader("How the holdings move together")
fig_corr = px.imshow(
    returns.corr().round(2), text_auto=True, zmin=-1, zmax=1, color_continuous_scale="RdBu_r"
)
st.plotly_chart(fig_corr, use_container_width=True)

# Per-holding table
st.subheader("Risk by holding")
st.caption("SPY is shown as the benchmark.")
st.dataframe(result["holdings"].round(3), use_container_width=True)