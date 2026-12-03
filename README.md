# Portfolio Risk Dashboard

IST356 final project. *(Replace this with a one-paragraph description: the question the project answers, for whom, and what it produces.)*

## What it does
Extracts prices (API), risk-free rates (FRED API), factor returns (Fama-French file), and sector labels (Playwright scrape); transforms them with pandas; computes portfolio risk metrics; serves them through FastAPI; and shows them in a Streamlit dashboard.

## Install
The easiest way is the dev container (`.devcontainer/`, based on the IST356 course image by Michael Fudge): open the repo in VS Code and choose "Reopen in Container". Or install locally:

```bash
pip install -r requirements.txt
python -m playwright install chromium
cp .env.example .env   # then add your API keys
```

## Run
```bash
python src/run_pipeline.py
fastapi dev api/main.py
streamlit run app/dashboard.py
```

## Data sources
- Prices: *(name the API)*
- Risk-free rate: FRED, series DGS3MO
- Factors: Kenneth French Data Library, Fama/French 3 factors (daily)
- Sectors: Wikipedia, List of S&P 500 companies

## Assumptions and limits
*(Fill in: constant weights, data quality, historical VaR only, and so on.)*

## AI use statement
*(Which tools you used, what for, and what you had to correct.)*

Not investment advice. Class project built on public data.
