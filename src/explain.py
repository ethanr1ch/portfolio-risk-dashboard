import json
import os

import numpy as np
import requests
from dotenv import load_dotenv

load_dotenv()

CENT_URL = "https://portal.app.cent-su.org/api/azure/foundry/generate"

SECTIONS = [
    "overview", "volatility", "sharpe", "max_drawdown", "var", "beta",
    "growth", "sectors", "factors", "heatmap", "holdings",
]

LEVELS = {
    "Beginner": (
        "Write for someone who has never invested. Use short sentences and everyday words, "
        "at most one simple analogy, and define every finance term."
    ),
    "Intermediate": (
        "Write for a college student who knows basic finance. Use the correct terms, "
        "briefly defined, and be a little more precise."
    ),
}

ROLE = (
    "You write the plain-English explanations on a portfolio risk dashboard. The dashboard shows a "
    "user's portfolio over about three years of daily data, compared with SPY, an index fund that "
    "tracks the broad U.S. stock market. A separate program has already calculated every number."
)

GLOSSARY = """\
- Volatility: how much the value bounces around, as a yearly percentage. The broad U.S. market has typically been around 15-20% a year; single stocks are usually higher.
- Sharpe ratio: return earned per unit of risk after subtracting a safe rate (Treasury bills). Rough guide: below 0.5 weak, around 1 good, above 2 excellent. Based only on this period.
- Max drawdown: the biggest fall from a high point to a later low point. It shows the worst stretch an investor would have lived through.
- Value at Risk (95%), daily: on 95 of 100 days the loss was smaller than this; on the other 5 days it was larger, and it does not say how much larger.
- Beta vs SPY: how much the portfolio moves when the market moves 1%. 1 = moves with the market, above 1 = amplifies it, below 1 = muted, near 0 = unrelated.
- Sectors: groups of similar businesses. Having a large share in one sector means a bad stretch for that sector hurts a lot.
- Factors (Fama-French): market = sensitivity to the whole market; size = negative leans toward large companies, positive toward small; value = positive leans toward cheaper 'value' stocks, negative toward 'growth' stocks. R-squared is the share of daily movement they explain. Alpha is the return the factors do not explain; it comes from this one period and is not proof of skill.
- Correlation heatmap: how closely two holdings move together, from 1 (in lockstep) to -1 (opposite). Holdings that do not move together cancel out each other's swings, which is called diversification.  A correlation between -0.3 and 0.3 is weak, so describe it as 'barely related', not as moving in opposite directions.
- Growth of $10,000: what $10,000 invested at the start would have become, compared with SPY.
- Always true: past results do not predict the future, and this period was mostly a rising market."""

RULES = (
    "Rules:\n"
    "1. Use ONLY the numbers in INPUT facts (and the glossary's general reference points). Never invent or recalculate a number.\n"
    "2. Treat the 'judgments' as correct. Explain them; do not contradict them.\n"
    "3. No investment advice and no predictions. Never say buy, sell, hold or should, and do not call the portfolio good or bad. Describe the tradeoff instead.\n"
    "4. Each explanation is 1 to 3 short sentences, in this pattern: what it measures, the reader's number, a comparison (usually SPY), one plain consequence.\n"
    "4b. Never mention the 'judgments', the 'input', or the dashboard itself. Just explain, as if you were the one who analyzed the portfolio.\n"
    "5. Reply with ONLY a JSON object, no markdown, with exactly these keys: " + ", ".join(SECTIONS) + ".\n"
    "Key meanings: overview = a summary of everything; var = daily Value at Risk at 95%; growth = the growth-of-$10,000 chart; "
    "sectors = the sector weights chart; factors = the factor exposure chart; heatmap = the correlation heatmap; "
    "holdings = the risk-by-holding table."
)

EXAMPLE_FACTS = {
    "volatility_pct": 24.1, "spy_volatility_pct": 16.0, "sharpe": 0.62, "spy_sharpe": 0.86,
    "max_drawdown_pct": -31.5, "var_95_pct": 2.1, "beta": 1.35,
    "growth_of_10000": 14200, "spy_growth_of_10000": 16600,
    "top_sector": "Information Technology", "top_sector_pct": 62.0,
    "market_exposure": 1.3, "size_exposure": -0.4, "value_exposure": -0.5,
    "factor_r_squared_pct": 91, "factor_days": 708,
    "avg_correlation": 0.62, "most_corr_pair": "AAA & BBB", "most_corr_value": 0.91,
    "most_volatile_ticker": "AAA", "most_volatile_pct": 38.0, "calmest_ticker": "CCC", "calmest_pct": 14.0,
}

EXAMPLES = {
    "Beginner": {
        "overview": "Over this period your portfolio swung more than the market and earned less for the risk it took. It fell as much as 31.5% at its worst, and most of the money sits in one sector, technology.",
        "volatility": "Volatility is how much your portfolio's value bounces around. Yours is 24.1% a year, higher than the market's 16.0%, so expect a bumpier ride than the market gives.",
        "sharpe": "The Sharpe ratio measures how much return you got for each bit of risk. Yours is 0.62 against the market's 0.86, so the market paid you better for the risk it took.",
        "max_drawdown": "Max drawdown is the worst drop from a peak to a later low. Yours was 31.5%, so at the bottom you would have been down almost a third from your best point.",
        "var": "Value at Risk estimates a bad day. On 95 out of 100 days your loss was smaller than 2.1%, but on the other 5 days, about 1 in 20, it was bigger.",
        "beta": "Beta shows how strongly you follow the market. At 1.35, when the market moves 1% your portfolio has tended to move about 1.35%, so it amplifies the market's ups and downs.",
        "growth": "$10,000 would have grown to $14,200 in your portfolio versus $16,600 in SPY, which tracks the broad market. So the market came out ahead over this period.",
        "sectors": "A sector is a group of similar businesses. Information Technology makes up 62.0% of your portfolio, so a bad stretch for tech would hit you hard.",
        "factors": "Factors are broad forces that drive returns. Your market exposure is 1.3, you lean toward large companies (size -0.4) and toward growth stocks (value -0.5), and together these explain 91% of your daily ups and downs.",
        "heatmap": "This grid shows how closely holdings move together, from 1 (in lockstep) to -1 (opposite). Yours average 0.62, which is fairly high, and AAA & BBB are the most alike at 0.91, so your holdings tend to fall together.",
        "holdings": "The table lists each holding's own risk. AAA is the most volatile at 38.0% a year and CCC is the calmest at 14.0%.",
    },
    "Intermediate": {
        "overview": "The portfolio is more volatile than SPY and earned a lower Sharpe ratio, with a 31.5% maximum drawdown and 62.0% in Information Technology. Risk is concentrated in one sector and one market-sensitive style.",
        "volatility": "Annualized volatility is 24.1% versus 16.0% for SPY, so the portfolio is meaningfully more volatile than the benchmark.",
        "sharpe": "The Sharpe ratio, excess return per unit of volatility, is 0.62 versus 0.86 for SPY. The benchmark was compensated better per unit of risk over this window.",
        "max_drawdown": "The maximum peak-to-trough decline was 31.5%, which is the deepest loss an investor in this portfolio would have sat through.",
        "var": "Daily historical 95% VaR is 2.1%: the daily loss was smaller than that on 95 of 100 days, and the tail beyond it is not measured.",
        "beta": "Beta to SPY is 1.35, so the portfolio has amplified market moves by roughly a third; a 1% market move has corresponded to about a 1.35% portfolio move.",
        "growth": "$10,000 became $14,200 in the portfolio versus $16,600 in SPY, so the benchmark finished ahead with lower volatility.",
        "sectors": "Information Technology is 62.0% of the portfolio, a high concentration that ties results closely to one sector's fortunes.",
        "factors": "The three-factor regression shows a market loading of 1.3 with negative size (-0.4) and value (-0.5) loadings, meaning a large-cap growth tilt. The factors explain 91% of daily variance.",
        "heatmap": "Average pairwise correlation is 0.62, with AAA & BBB the most correlated pair at 0.91. That is limited diversification, since holdings tend to move together.",
        "holdings": "AAA has the highest volatility at 38.0% annualized and CCC the lowest at 14.0%, so the riskiest position and the calmest differ by a wide margin.",
    },
}


def build_facts(result):
    """Collect the numbers our tested code computed. Percentages only, no dollar amounts."""
    s = result["summary"]
    holdings = result["holdings"]
    fx = result["factor"]
    returns = result["returns"]
    port = result["portfolio_returns"]
    tickers = list(result["positions"]["ticker"])
    held = holdings.loc[tickers]
    ranked = held.drop("SPY", errors="ignore")  # SPY is the benchmark, so keep it out of the rankings
    if ranked.empty:
        ranked = held
    sectors = (result["sectors"] * 100).round(1)
    top_sector = sectors.idxmax()

    facts = {
        "period": f"{returns.index.min().date()} to {returns.index.max().date()}",
        "number_of_holdings": len(tickers),
        "volatility_pct": round(float(s["volatility"]) * 100, 1),
        "spy_volatility_pct": round(float(holdings.loc["SPY", "volatility"]) * 100, 1),
        "sharpe": round(float(s["sharpe"]), 2),
        "spy_sharpe": round(float(holdings.loc["SPY", "sharpe"]), 2),
        "max_drawdown_pct": round(float(s["max_drawdown"]) * 100, 1),
        "var_95_pct": round(float(s["var_95"]) * 100, 2),
        "beta": round(float(s["beta_vs_spy"]), 2),
        "growth_of_10000": round(10_000 * float((1 + port).prod())),
        "spy_growth_of_10000": round(10_000 * float((1 + returns["SPY"]).prod())),
        "sector_weights_pct": {k: float(v) for k, v in sectors.items()},
        "top_sector": top_sector,
        "top_sector_pct": float(sectors[top_sector]),
        "market_exposure": round(float(fx["market"]), 2),
        "size_exposure": round(float(fx["size"]), 2),
        "value_exposure": round(float(fx["value"]), 2),
        "factor_r_squared_pct": round(float(fx["r_squared"]) * 100),
        "factor_days": int(fx["days"]),
        "alpha_annual_pct": round(float(fx["alpha_annual"]) * 100, 1),
        "most_volatile_ticker": ranked["volatility"].idxmax(),
        "most_volatile_pct": round(float(ranked["volatility"].max()) * 100, 1),
        "calmest_ticker": ranked["volatility"].idxmin(),
        "calmest_pct": round(float(ranked["volatility"].min()) * 100, 1),
        "highest_beta_ticker": ranked["beta_vs_spy"].idxmax(),
        "highest_beta": round(float(ranked["beta_vs_spy"].max()), 2),
    }

    if len(tickers) >= 2:
        corr = returns[tickers].corr()
        mask = np.triu(np.ones(corr.shape, dtype=bool), k=1)
        pairs = corr.where(mask).stack().sort_values()
        (a_low, b_low), (a_high, b_high) = pairs.index[0], pairs.index[-1]
        facts.update(
            avg_correlation=round(float(pairs.mean()), 2),
            most_corr_pair=f"{a_high} & {b_high}",
            most_corr_value=round(float(pairs.iloc[-1]), 2),
            least_corr_pair=f"{a_low} & {b_low}",
            least_corr_value=round(float(pairs.iloc[0]), 2),
        )
    else:
        facts.update(
            avg_correlation=None, most_corr_pair=None, most_corr_value=None,
            least_corr_pair=None, least_corr_value=None,
        )
    return facts


def rule_based(f):
    """Plain-English explanations from fixed templates. Used whenever the AI is unavailable."""
    cmp_vol = "lower than" if f["volatility_pct"] < f["spy_volatility_pct"] else "higher than"
    if f["beta"] < 0.9:
        beta_note = "So it has been less sensitive to market swings than the market itself."
    elif f["beta"] <= 1.1:
        beta_note = "So it has moved about as much as the market."
    else:
        beta_note = "So it has swung more than the market."
    drop_dollars = abs(f["max_drawdown_pct"]) / 100 * 10_000
    size_note = "larger companies" if f["size_exposure"] < 0 else "smaller companies"
    value_note = "cheaper 'value' stocks" if f["value_exposure"] > 0 else "faster-growing 'growth' stocks"
    concentration = (
        " That is a big share, so a bad stretch for it would hurt a lot."
        if f["top_sector_pct"] >= 35
        else " No single sector dominates."
    )

    if f["avg_correlation"] is None:
        heatmap = "Add at least two holdings to see how they move together."
    else:
        heatmap = (
            "Each square shows how closely two holdings move together: +1 means in lockstep, "
            f"0 means unrelated, -1 means opposite. On average your holdings sit at {f['avg_correlation']}. "
            f"{f['most_corr_pair']} move most alike ({f['most_corr_value']}) and "
            f"{f['least_corr_pair']} the least ({f['least_corr_value']}). "
            "Holdings that don't move together help cancel out each other's swings."
        )

    return {
        "overview": (
            f"From {f['period']}, this {f['number_of_holdings']}-holding portfolio had {f['volatility_pct']}% "
            f"yearly volatility, a Sharpe ratio of {f['sharpe']} and a worst drop of {abs(f['max_drawdown_pct'])}%. "
            f"SPY, the broad U.S. market, had {f['spy_volatility_pct']}% volatility and a Sharpe of {f['spy_sharpe']}."
        ),
        "volatility": (
            f"Volatility is how much the portfolio's value swings up and down. Yours is {f['volatility_pct']}% a year, "
            f"{cmp_vol} the market's {f['spy_volatility_pct']}%. Higher means a bumpier ride."
        ),
        "sharpe": (
            "The Sharpe ratio is the return earned for each unit of risk taken, after subtracting what a safe "
            f"investment like Treasury bills paid. Yours is {f['sharpe']} and the market's was {f['spy_sharpe']}. "
            "A common rule of thumb is that above 1 is good and below 0.5 is weak. It only looks at the past."
        ),
        "max_drawdown": (
            "Max drawdown is the biggest fall from a high point to a later low point. "
            f"At its worst, this portfolio dropped {abs(f['max_drawdown_pct'])}%, "
            f"which on $10,000 would be about ${drop_dollars:,.0f}."
        ),
        "var": (
            "Value at Risk (95%) says that on 95 out of 100 days, the portfolio lost less than "
            f"{f['var_95_pct']}% in a day. On the other 5 days, about 1 trading day in 20, it lost more, "
            "and this number does not say how much more."
        ),
        "beta": (
            f"Beta compares your portfolio to the market. A beta of {f['beta']} means that, historically, "
            f"when the market moved 1%, the portfolio tended to move about {f['beta']}%. {beta_note}"
        ),
        "growth": (
            f"$10,000 invested at the start would have grown to about ${f['growth_of_10000']:,} in this portfolio, "
            f"versus ${f['spy_growth_of_10000']:,} in SPY, over {f['period']}. Past results do not predict the future."
        ),
        "sectors": (
            f"Sectors are groups of similar businesses. The largest slice is {f['top_sector']} at "
            f"{f['top_sector_pct']}% of the portfolio.{concentration}"
        ),
        "factors": (
            "A factor model explains returns with a few broad drivers. "
            f"A market exposure of {f['market_exposure']} means the portfolio moves about {f['market_exposure']} "
            f"for each 1 the market moves. The size number ({f['size_exposure']}) leans toward {size_note}, and "
            f"the value number ({f['value_exposure']}) leans toward {value_note}. "
            f"Together these explain about {f['factor_r_squared_pct']}% of the portfolio's daily movement "
            f"(based on {f['factor_days']} days)."
        ),
        "heatmap": heatmap,
        "holdings": (
            f"The most volatile holding is {f['most_volatile_ticker']} ({f['most_volatile_pct']}% a year) and the "
            f"calmest is {f['calmest_ticker']} ({f['calmest_pct']}%). "
            f"{f['highest_beta_ticker']} has the highest beta ({f['highest_beta']}), so it moves the most with the market."
        ),
    }


def interpretation(f):
    """Judgments made by our own code. The AI explains them but does not decide them."""
    return {
        "volatility_vs_spy": "lower" if f["volatility_pct"] < f["spy_volatility_pct"] else "higher",
        "sharpe_vs_spy": "better" if f["sharpe"] > f["spy_sharpe"] else "worse",
        "beta_description": (
            "lower than the market" if f["beta"] < 0.9
            else "about the same as the market" if f["beta"] <= 1.1
            else "higher than the market"
        ),
        "sector_concentration": "high" if f["top_sector_pct"] >= 35 else "moderate or low",
        "growth_vs_spy": "ahead of SPY" if f["growth_of_10000"] > f["spy_growth_of_10000"] else "behind SPY",
        "size_tilt": "larger companies" if f["size_exposure"] < 0 else "smaller companies",
        "value_tilt": "value stocks" if f["value_exposure"] > 0 else "growth stocks",
    }


def build_prompt(facts, level):
    example_input = {"facts": EXAMPLE_FACTS, "judgments": interpretation(EXAMPLE_FACTS)}
    this_input = {"facts": facts, "judgments": interpretation(facts)}
    return (
        f"{ROLE}\n\n{LEVELS[level]}\n\n"
        f"GLOSSARY:\n{GLOSSARY}\n\n{RULES}\n\n"
        "EXAMPLE (a different, fictional portfolio, so do NOT reuse its numbers or wording)\n"
        f"INPUT: {json.dumps(example_input)}\nOUTPUT: {json.dumps(EXAMPLES[level])}\n\n"
        f"NOW DO THE SAME FOR THIS PORTFOLIO.\nINPUT: {json.dumps(this_input)}\nOUTPUT:"
    )


def call_llm(prompt):
    key = os.getenv("CENT_API_KEY")
    if not key:
        raise RuntimeError("CENT_API_KEY is missing from .env")
    response = requests.post(
        CENT_URL,
        headers={"X-API-KEY": key},
        data={"query": prompt, "max_tokens": 2000},
        timeout=90,
    )
    response.raise_for_status()
    text = response.json()
    if not isinstance(text, str):
        raise ValueError("Unexpected response shape from the portal")
    return text


def parse_explanations(text):
    """Pull the JSON object out of the reply, even if the model wrapped it in a code fence."""
    start, end = text.find("{"), text.rfind("}")
    data = json.loads(text[start : end + 1])
    return {key: str(data[key]).strip() for key in SECTIONS if data.get(key)}


def explain(facts, level="Beginner"):
    """Return (explanations, source). Source is "ai", "partly AI" or "fallback"."""
    fallback = rule_based(facts)
    try:
        ai = parse_explanations(call_llm(build_prompt(facts, level)))
    except (requests.RequestException, ValueError, RuntimeError):
        return fallback, "fallback"
    merged = {key: ai.get(key, fallback[key]) for key in SECTIONS}
    return merged, ("ai" if len(ai) == len(SECTIONS) else "partly AI")


if __name__ == "__main__":
    import pandas as pd

    from src.analyze import analyze

    portfolio = pd.read_csv("portfolio.csv").rename(columns={"weight": "amount"})
    result = analyze(portfolio, "2023-12-01", "2026-11-30", "weights")
    explanations, source = explain(build_facts(result), "Beginner")
    print("Source:", source)
    for section, text in explanations.items():
        print(f"\n{section.upper()}\n{text}")