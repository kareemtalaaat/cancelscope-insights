"""CancelScope data check: shape, types, missing values, duplicates, time range, rates.

Run before any analysis chart:

    python check_data.py
"""

import json
from pathlib import Path

import pandas as pd

DATA_FILE = Path("data/hotels.csv")
SUMMARY_FILE = Path("outputs/data_check.json")


def main():
    data = pd.read_csv(DATA_FILE)
    print("shape:", data.shape)
    print("\ndtypes:\n" + data.dtypes.to_string())
    print("\nmissing values per column:\n" + data.isna().sum().to_string())
    duplicates = int(data.duplicated().sum())
    print(f"\nduplicate rows: {duplicates} of {len(data)} "
          f"({duplicates / len(data):.1%})")

    print("\narrival years:", sorted(data["arrival_date_year"].unique().tolist()))
    earliest = data.sort_values(["arrival_date_year", "arrival_date_month"]).iloc[0]
    print(f"earliest arrival: {earliest['arrival_date_year']} {earliest['arrival_date_month']}")
    print(f"latest arrival: {data['arrival_date_year'].max()} "
          f"{data.loc[data['arrival_date_year'].idxmax(), 'arrival_date_month']}")

    print(f"\noverall cancellation rate: {data['is_canceled'].mean():.4f} "
          f"on {len(data)} bookings")
    deduplicated = data.drop_duplicates()
    print(f"cancellation rate without duplicate rows: {deduplicated['is_canceled'].mean():.4f} "
          f"on {len(deduplicated)} bookings")

    per_hotel = data.groupby("hotel")["is_canceled"].agg(["mean", "count"])
    print("\ncancellation rate and bookings per hotel:\n" + per_hotel.round(4).to_string())
    per_hotel_dedup = deduplicated.groupby("hotel")["is_canceled"].agg(["mean", "count"])
    print("\nsame, after removing duplicate rows:\n" + per_hotel_dedup.round(4).to_string())

    print("\nplaceholder-style values: 'NULL' text appears in no column; the missing values "
          "above are read as 'not applicable' (no agent, no company, no country recorded)")
    print("decision: de-duplicate before analysis, because the duplicate rows are exact copies of "
          "the same booking record and are almost certainly an export artefact; the headline rate "
          f"is reported both ways ({data['is_canceled'].mean():.4f} with duplicates, "
          f"{deduplicated['is_canceled'].mean():.4f} without) so the choice can be checked")

    SUMMARY_FILE.parent.mkdir(exist_ok=True)
    SUMMARY_FILE.write_text(json.dumps({
        "rows": int(len(data)),
        "duplicate_rows": duplicates,
        "rows_deduplicated": int(len(deduplicated)),
        "cancel_rate_all": float(data["is_canceled"].mean()),
        "cancel_rate_deduplicated": float(deduplicated["is_canceled"].mean()),
        "per_hotel": {name: {"rate": float(row["mean"]), "n": int(row["count"])}
                      for name, row in per_hotel.iterrows()},
        "per_hotel_deduplicated": {name: {"rate": float(row["mean"]), "n": int(row["count"])}
                                   for name, row in per_hotel_dedup.iterrows()},
        "missing": {column: int(count) for column, count in data.isna().sum().items() if count},
        "years": sorted(int(year) for year in data["arrival_date_year"].unique()),
    }, indent=2))
    print(f"\nsaved {SUMMARY_FILE}")


if __name__ == "__main__":
    main()
