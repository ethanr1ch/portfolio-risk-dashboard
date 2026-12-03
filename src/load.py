from pathlib import Path

PROCESSED_FOLDER = Path("data/processed")


def save_outputs(outputs, folder=PROCESSED_FOLDER):
    """Write each named table to data/processed as a CSV the dashboard and API can read."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, table in outputs.items():
        table.to_csv(folder / f"{name}.csv")
        print(f"Saved {name}.csv ({len(table)} rows)")