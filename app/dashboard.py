from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA = Path("data/processed")

st.set_page_config(page_title="Portfolio Risk Dashboard", layout="wide")


@st.cache_data
def load(name, **kwargs):
    """Read one saved pipeline output. Cached so reruns are instant."""
    return pd.read_csv(DATA / f"{name}.csv", **kwargs)


summary = load("portfolio_summary", index_col=0)["value"]
holdings = load("holding_metrics", index_col=0)
returns = load("returns", index_col=0, parse_dates=True)
port = load("portfolio_returns", index_col=0, parse_dates=True)["portfolio"]
skipped = load("skipped_tickers")

st.title("Portfolio Risk Dashboard")
st.caption(
    f"Daily data {returns.index.min().date()} to {returns.index.max().date()}. "
    "Educational project, not investment advice."
)

if not skipped.empty:
    st.warning(f"These tickers could not be fetched and are excluded: {', '.join(skipped['ticker'])}")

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

# Per-holding table
st.subheader("Risk by holding")
st.dataframe(holdings.round(3), use_container_width=True)