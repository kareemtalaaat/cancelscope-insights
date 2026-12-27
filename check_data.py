"""CancelScope data check: shape, missing values, duplicates, calendar coverage, rates. Run first: python check_data.py"""

import json
from pathlib import Path

import pandas as pd

DATA_FILE = Path("data/hotels.csv")
SUMMARY_FILE = Path("outputs/data_check.json")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
MONTH_NUMBER = {name: number for number, name in enumerate(MONTHS, start=1)}


def literal_nulls():
    """Count the cells that hold the text NULL, read without pandas' missing-value parsing."""
    text = pd.read_csv(DATA_FILE, keep_default_na=False, na_values=[], low_memory=False)
    return {column: int((text[column] == "NULL").sum())
            for column in text.columns if (text[column] == "NULL").any()}


def coverage(data):
    """First and last arrival month in calendar order, and every month present per year."""
    ordered = data.assign(month_number=data["arrival_date_month"].map(MONTH_NUMBER))
    ordered = ordered.sort_values(["arrival_date_year", "month_number"])
    first = ordered.iloc[0]
    last = ordered.iloc[-1]
    per_year = {}
    for year, block in ordered.groupby("arrival_date_year"):
        months = sorted(block["month_number"].unique())
        per_year[int(year)] = [MONTHS[number - 1] for number in months]
    return first, last, per_year


def main():
    data = pd.read_csv(DATA_FILE)
    print("shape:", data.shape)
    print("\ndtypes:\n" + data.dtypes.to_string())
    print("\nmissing values per column:\n" + data.isna().sum().to_string())

    nulls = literal_nulls()
    print("\nwhy those columns are missing: the file writes the text NULL into them, and pandas "
          "reads that text as missing by default")
    print("cells holding the text NULL: " + ", ".join(f"{column} {count}"
                                                      for column, count in nulls.items()))
    print("so they are missing values, not a category called 'NULL'; they are kept as their own "
          "category ('not recorded') and never imputed")

    duplicates = int(data.duplicated().sum())
    print(f"\nduplicate rows: {duplicates} of {len(data)} ({duplicates / len(data):.1%})")

    first, last, per_year = coverage(data)
    print(f"\narrival years: {sorted(int(year) for year in data['arrival_date_year'].unique())}")
    print(f"first arrival month in calendar order: {first['arrival_date_month']} "
          f"{int(first['arrival_date_year'])}")
    print(f"last arrival month in calendar order: {last['arrival_date_month']} "
          f"{int(last['arrival_date_year'])}")
    print(f"coverage: {first['arrival_date_month']} {int(first['arrival_date_year'])} to "
          f"{last['arrival_date_month']} {int(last['arrival_date_year'])}")
    print("months present per year: " + "; ".join(f"{year}: {', '.join(months)}"
                                                 for year, months in sorted(per_year.items())))
    print("note: 2015 starts in July and 2017 stops in August, so both end years are partial, and "
          "the month names are ordered by the calendar above, not alphabetically")

    print(f"\noverall cancellation rate: {data['is_canceled'].mean():.4f} on {len(data)} bookings")
    deduplicated = data.drop_duplicates()
    print(f"cancellation rate without duplicate rows: {deduplicated['is_canceled'].mean():.4f} "
          f"on {len(deduplicated)} bookings")

    per_hotel = data.groupby("hotel")["is_canceled"].agg(["mean", "count"])
    print("\ncancellation rate and bookings per hotel:\n" + per_hotel.round(4).to_string())
    per_hotel_dedup = deduplicated.groupby("hotel")["is_canceled"].agg(["mean", "count"])
    print("\nsame, after removing duplicate rows:\n" + per_hotel_dedup.round(4).to_string())

    print("\ndecision: de-duplicate before analysis, because the duplicate rows are exact copies of "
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
        "literal_null_cells": nulls,
        "years": sorted(int(year) for year in data["arrival_date_year"].unique()),
        "first_month": f"{first['arrival_date_month']} {int(first['arrival_date_year'])}",
        "last_month": f"{last['arrival_date_month']} {int(last['arrival_date_year'])}",
        "months_present_per_year": per_year,
    }, indent=2))
    print(f"\nsaved {SUMMARY_FILE}")


if __name__ == "__main__":
    main()
