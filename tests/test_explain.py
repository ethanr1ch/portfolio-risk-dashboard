import src.explain as module
from src.explain import SECTIONS, explain, parse_explanations, rule_based

FACTS = {
    "period": "2023-12-04 to 2026-11-30", "number_of_holdings": 10,
    "volatility_pct": 14.8, "spy_volatility_pct": 16.0, "sharpe": 1.32, "spy_sharpe": 0.86,
    "max_drawdown_pct": -18.6, "var_95_pct": 1.3, "beta": 0.84,
    "growth_of_10000": 19800, "spy_growth_of_10000": 16600,
    "sector_weights_pct": {"Information Technology": 40.0}, "top_sector": "Information Technology",
    "top_sector_pct": 40.0, "market_exposure": 0.9, "size_exposure": -0.16, "value_exposure": 0.12,
    "factor_r_squared_pct": 84, "factor_days": 708, "alpha_annual_pct": 5.5,
    "most_volatile_ticker": "NVDA", "most_volatile_pct": 51.5, "calmest_ticker": "PG", "calmest_pct": 18.5,
    "highest_beta_ticker": "NVDA", "highest_beta": 2.2, "avg_correlation": 0.3,
    "most_corr_pair": "AAPL & MSFT", "most_corr_value": 0.8,
    "least_corr_pair": "JNJ & NVDA", "least_corr_value": 0.0,
}


def test_rule_based_covers_every_section():
    text = rule_based(FACTS)
    assert set(text) == set(SECTIONS)
    assert all(text[section] for section in SECTIONS)


def test_parse_explanations_handles_code_fences():
    reply = "```json\n" + str({s: f"text {s}" for s in SECTIONS}).replace("'", '"') + "\n```"
    assert parse_explanations(reply)["sharpe"] == "text sharpe"


def test_explain_falls_back_when_the_ai_fails(monkeypatch):
    def broken(prompt):
        raise RuntimeError("portal down")

    monkeypatch.setattr(module, "call_llm", broken)
    text, source = explain(FACTS)
    assert source == "fallback"
    assert text == rule_based(FACTS)


def test_explain_uses_ai_text_when_it_works(monkeypatch):
    reply = str({s: f"ai {s}" for s in SECTIONS}).replace("'", '"')
    monkeypatch.setattr(module, "call_llm", lambda prompt: reply)
    text, source = explain(FACTS)
    assert source == "ai"
    assert text["volatility"] == "ai volatility"

def test_prompt_contains_the_facts_and_the_glossary():
    prompt = module.build_prompt(FACTS, "Beginner")
    assert "GLOSSARY" in prompt
    assert '"volatility_pct": 14.8' in prompt