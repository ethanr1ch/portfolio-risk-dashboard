import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # lets Streamlit find our src package
from src.analyze import analyze  # noqa: E402
from src.explain import build_facts, explain  # noqa: E402

MAX_TICKERS = 25

st.set_page_config(page_title="Portfolio Risk Dashboard", layout="wide")


def clean(table):
    """Tidy what the user typed: uppercase tickers, drop blanks, merge duplicates."""
    df = table.dropna(subset=["ticker", "amount"]).copy()
    df["ticker"] = df["ticker"].str.strip().str.upper().str.replace(".", "-", regex=False)
    df = df[(df["ticker"] != "") & (df["amount"] > 0)]
    if df.empty:
        return pd.DataFrame(columns=["ticker", "amount"])
    return df.groupby("ticker", as_index=False)["amount"].sum()


@st.cache_data(show_spinner="Fetching data and computing risk...")
def run_analysis(portfolio, start, end, mode):
    """Cached, so the same portfolio and dates never recompute."""
    return analyze(portfolio, start.isoformat(), end.isoformat(), mode)


@st.cache_data(show_spinner="Writing plain-English explanations...")
def get_explanations(facts, level):
    """Cached, so the same numbers never use up another AI request."""
    return explain(facts, level)


# Sidebar: the user's portfolio
PRESETS = {
    "Starter portfolio (portfolio.csv)": None,
    "Big tech": {"AAPL": 25, "MSFT": 25, "GOOGL": 20, "AMZN": 20, "NVDA": 10},
    "Classic 60/40 style": {"SPY": 40, "VTI": 20, "BND": 30, "GLD": 10},
    "Defensive dividend payers": {"JNJ": 20, "PG": 20, "KO": 20, "PEP": 20, "XOM": 20},
}
AMOUNT_COLUMNS = ["amount", "weight", "shares", "dollars", "value", "quantity"]


def make_table(weights_pct, mode):
    """Turn percent weights into the units of the chosen entry mode."""
    scale = {"weights": 1, "dollars": 1000}.get(mode)
    rows = [(t, w * scale if scale else 10.0) for t, w in weights_pct.items()]
    return pd.DataFrame(rows, columns=["ticker", "amount"])


def parse_text(text):
    """Read text like 'AAPL 30, MSFT 20' (a lone ticker counts as an equal share)."""
    rows = []
    for part in re.split(r"[,;\n]+", text):
        bits = part.replace("=", " ").replace(":", " ").replace("%", " ").replace("$", " ").split()
        if len(bits) == 1:
            rows.append((bits[0], 1.0))
        elif len(bits) == 2:
            rows.append((bits[0], float(bits[1])))
        elif bits:
            raise ValueError(f"Could not read '{part.strip()}'. Use the form TICKER AMOUNT.")
    return pd.DataFrame(rows, columns=["ticker", "amount"])


def read_upload(file):
    """Read a CSV with a ticker (or symbol) column and an amount-like column."""
    df = pd.read_csv(file)
    df.columns = [c.strip().lower() for c in df.columns]
    ticker_col = next((c for c in ["ticker", "symbol"] if c in df.columns), None)
    amount_col = next((c for c in AMOUNT_COLUMNS if c in df.columns), None)
    if ticker_col is None or amount_col is None:
        raise ValueError("The CSV needs a 'ticker' column and an amount column (weight, dollars or shares).")
    return df[[ticker_col, amount_col]].set_axis(["ticker", "amount"], axis=1)


def set_holdings(df):
    """Replace the editor's contents (a new key forces the table to redraw)."""
    st.session_state[f"holdings_{mode}"] = df.reset_index(drop=True)
    st.session_state["editor_version"] = st.session_state.get("editor_version", 0) + 1


st.sidebar.header("Your portfolio")
mode_label = st.sidebar.radio("Enter your holdings as", ["Weights (%)", "Dollars ($)", "Shares"])
mode = {"Weights (%)": "weights", "Dollars ($)": "dollars", "Shares": "shares"}[mode_label]
column_label = {"weights": "Weight (%)", "dollars": "Amount ($)", "shares": "Shares"}[mode]

starter = pd.read_csv("portfolio.csv")
PRESETS["Starter portfolio (portfolio.csv)"] = dict(zip(starter["ticker"], starter["weight"] * 100))
if f"holdings_{mode}" not in st.session_state:
    st.session_state[f"holdings_{mode}"] = make_table(PRESETS["Starter portfolio (portfolio.csv)"], mode)

with st.sidebar.expander("Change holdings quickly", expanded=True):
    choice = st.selectbox("Start from an example", list(PRESETS))
    if st.button("Load example", use_container_width=True):
        set_holdings(make_table(PRESETS[choice], mode))

    typed = st.text_area("Or type them in", placeholder="AAPL 30, MSFT 20, NVDA 10", height=80)
    st.caption("Ticker then amount, separated by commas. Leave out commas inside numbers.")
    if st.button("Load typed holdings", use_container_width=True):
        try:
            set_holdings(parse_text(typed))
        except ValueError as error:
            st.error(str(error))

    uploaded = st.file_uploader("Or upload a CSV", type="csv")
    if uploaded is not None and st.session_state.get("last_upload") != (uploaded.name, uploaded.size):
        try:
            set_holdings(read_upload(uploaded))
            st.session_state["last_upload"] = (uploaded.name, uploaded.size)
        except (ValueError, pd.errors.ParserError) as error:
            st.error(str(error))

    if st.button("Clear all", use_container_width=True):
        set_holdings(pd.DataFrame({"ticker": pd.Series(dtype="str"), "amount": pd.Series(dtype="float")}))

with st.sidebar.form("portfolio_form"):
    start = st.date_input("Start date", date(2023, 12, 1))
    end = st.date_input("End date", date(2026, 11, 30))
    table = st.data_editor(
        st.session_state[f"holdings_{mode}"],
        num_rows="dynamic",
        hide_index=True,
        key=f"editor_{mode}_{st.session_state.get('editor_version', 0)}",
        column_config={"amount": st.column_config.NumberColumn(column_label, min_value=0.0)},
    )
    st.form_submit_button("Analyze", type="primary")
if mode == "weights":
    st.sidebar.caption("Weights are scaled to add up to 100%.")
elif mode == "shares":
    st.sidebar.caption("Shares are valued at the latest close in your date range.")
else:
    st.sidebar.caption("Dollar amounts are turned into weights automatically.")
st.sidebar.download_button(
    "Download this portfolio (CSV)", table.to_csv(index=False), "my_portfolio.csv", "text/csv"
)

st.sidebar.divider()
st.sidebar.header("Plain English")
explain_on = st.sidebar.toggle("Explain everything in plain English", value=True)
level = st.sidebar.radio("Reading level", ["Beginner", "Intermediate"], horizontal=True)

portfolio = clean(table)
if portfolio.empty:
    st.error("Enter at least one ticker with an amount above 0.")
    st.stop()
if len(portfolio) > MAX_TICKERS:
    st.error(f"Please use {MAX_TICKERS} tickers or fewer.")
    st.stop()
if start >= end:
    st.error("The start date must be before the end date.")
    st.stop()

try:
    result = run_analysis(portfolio, start, end, mode)
except (RuntimeError, ValueError, requests.RequestException) as error:
    st.error(f"Could not run the analysis: {error}")
    st.stop()

explanations, source = {}, None
if explain_on:
    explanations, source = get_explanations(build_facts(result), level)


def safe(text):
    """Stop Streamlit from reading dollar signs as math formulas."""
    return text.replace("$", "\\$")


def note(section):
    """Show the plain-English explanation for one part of the dashboard."""
    if explanations:
        st.info(safe(explanations[section]))


summary = result["summary"]
returns = result["returns"]
port = result["portfolio_returns"]
fx = result["factor"]
total_value = result["total_value"]

st.title("Portfolio Risk Dashboard")
st.caption(
    f"Daily data {returns.index.min().date()} to {returns.index.max().date()}. "
    "Educational project, not investment advice."
)

if result["skipped"]:
    st.warning(f"These tickers could not be fetched and are excluded: {', '.join(result['skipped'])}")

if explanations:
    note("overview")
    if source == "fallback":
        st.caption("The AI service was unavailable, so these are standard explanations written from templates.")
    else:
        st.caption(
            "Explanations are AI-generated from the numbers below (percentages only, no dollar amounts) "
            "and can contain mistakes. Not investment advice."
        )

# Headline numbers
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Annual volatility", f"{summary['volatility']:.1%}")
c2.metric("Sharpe ratio", f"{summary['sharpe']:.2f}")
c3.metric("Max drawdown", f"{summary['max_drawdown']:.1%}")
c4.metric("Daily VaR (95%)", f"{summary['var_95']:.2%}")
c5.metric("Beta vs SPY", f"{summary['beta_vs_spy']:.2f}")

if explanations:
    with st.expander("What do these five numbers mean?", expanded=True):
        for title, key in [
            ("Annual volatility", "volatility"),
            ("Sharpe ratio", "sharpe"),
            ("Max drawdown", "max_drawdown"),
            ("Daily VaR (95%)", "var"),
            ("Beta vs SPY", "beta"),
        ]:
                st.markdown(f"**{title}.** {safe(explanations[key])}")

# In dollars, when the user entered dollars or shares
if total_value is not None:
    v1, v2, v3 = st.columns(3)
    v1.metric("Portfolio value", f"${total_value:,.0f}")
    v2.metric("A bad day (95% VaR)", f"-${summary['var_95'] * total_value:,.0f}")
    v3.metric("Worst peak-to-trough loss", f"-${-summary['max_drawdown'] * total_value:,.0f}")

# Growth of $10,000
st.subheader("Growth of $10,000")
growth = (1 + pd.DataFrame({"Portfolio": port, "SPY": returns["SPY"]})).cumprod() * 10_000
fig = px.line(
    growth,
    labels={"value": "Value ($)", "date": "Date", "variable": ""},
    color_discrete_map={"Portfolio": "#2ECC71", "SPY": "#9AA0A6"},
)
st.plotly_chart(fig, use_container_width=True)
note("growth")

# Sector weights and factor exposure, side by side
sectors = result["sectors"].rename_axis("Sector").reset_index()
left, right = st.columns(2)
with left:
    st.subheader("Sector weights")
    fig_sector = px.bar(
        sectors.sort_values("weight"), x="weight", y="Sector", orientation="h", text_auto=".0%"
    )
    st.plotly_chart(fig_sector, use_container_width=True)
    note("sectors")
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
    note("factors")

# Correlation heatmap
st.subheader("How the holdings move together")
fig_corr = px.imshow(
    returns.corr().round(2), text_auto=True, zmin=-1, zmax=1, color_continuous_scale="RdBu_r"
)
st.plotly_chart(fig_corr, use_container_width=True)
note("heatmap")

# Your positions (only when dollars or shares were entered)
if total_value is not None:
    st.subheader("Your positions")
    positions = result["positions"].rename(columns={"amount": column_label, "value": "value ($)"})
    st.dataframe(positions.round(3), use_container_width=True, hide_index=True)

# Per-holding table
st.subheader("Risk by holding")
st.caption("SPY is shown as the benchmark.")
note("holdings")
st.dataframe(result["holdings"].round(3), use_container_width=True)