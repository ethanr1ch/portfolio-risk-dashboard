import io
import zipfile
from pathlib import Path

import pandas as pd
import requests

RAW_FOLDER = Path("data/raw")
FACTORS_URL = (
    "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
    "F-F_Research_Data_Factors_daily_CSV.zip"
)
COLUMNS = ["Mkt-RF", "SMB", "HML", "RF"]
START_DATE = "2023-12-01"
END_DATE = "2026-11-30"


def get_factors(force=False):
    """Return the raw text of the daily 3-factor file, downloading it if needed."""
    cache_file = RAW_FOLDER / "ff3_daily.csv"

    if cache_file.exists() and not force:
        print("Cache hit for factors")
        return cache_file.read_text()

    print("Cache miss for factors, downloading")
    response = requests.get(FACTORS_URL, timeout=30)
    response.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        text = archive.read(archive.namelist()[0]).decode("utf-8", errors="replace")

    RAW_FOLDER.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(text)
    return text


def parse_factors(text):
    """Turn the raw file text into a DataFrame of daily factor returns (decimals)."""
    lines = text.splitlines()
    header = next((i for i, line in enumerate(lines) if "Mkt-RF" in line), None)
    if header is None:
        raise ValueError("Could not find the header row in the factor file")

    rows = []
    for line in lines[header + 1:]:
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5 or not parts[0].isdigit():
            break  # end of the data block
        rows.append(parts[:5])

    df = pd.DataFrame(rows, columns=["date"] + COLUMNS)
    df["date"] = pd.to_datetime(df["date"], format="%Y%m%d")
    for col in COLUMNS:
        values = pd.to_numeric(df[col], errors="coerce")
        values = values.mask(values.isin([-99.99, -999]))  # missing-data codes
        df[col] = values / 100  # the file is in percent
    return df.set_index("date")


if __name__ == "__main__":
    factors = parse_factors(get_factors())
    window = factors.loc[START_DATE:END_DATE]
    print("Rows in full file:", len(factors))
    print("Rows in our window:", len(window))
    print(window.head())
    print(window.tail())
    print("Missing values:", int(window.isna().sum().sum()))