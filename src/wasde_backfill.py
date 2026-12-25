"""
Backfills wasde_tracker.csv across multiple past WASDE releases in one run.

Each individual WASDE report actually contains rows for TWO marketing years
at once (the outgoing "old crop" year and the current "new crop" year, the
same pattern your existing July 10 2026 row already shows: one row for
2026/27, one for 2025/26, both released the same day). Rather than hardcode
which marketing year to pull, this script detects whichever marketing years
are actually present in each month's file and backfills a row for each one
it finds, skipping any that already exist in wasde_tracker.csv.

Usage:
    python src/wasde_backfill.py 2026-01 2026-02 2026-03 2026-04 2026-05 2026-06

Each argument is a YYYY-MM month to backfill. Already-downloaded raw files
in data/raw_wasde/ are reused rather than re-downloaded.
"""
import argparse
import os
import pandas as pd

from wasde_download import download_wasde_csv
from wasde_parse import parse_to_tracker_row, append_to_tracker


def backfill_month(year: int, month: int):
    raw_path = f"data/raw_wasde/wasde-{year}-{month:02d}.csv"

    if os.path.exists(raw_path):
        print(f"Using already-downloaded file: {raw_path}")
    else:
        try:
            raw_path = download_wasde_csv(year, month)
        except FileNotFoundError as e:
            print(f"Skipping {year}-{month:02d}: {e}")
            return

    df = pd.read_csv(raw_path)
    corn_us = df[
        (df["Commodity"] == "Corn")
        & (df["Region"] == "United States")
        & (df["Unit"].isin(["Million Bushels", "Bushels", "Million Acres"]))
        & (df["ReliabilityProjection"].isna())
    ]
    marketing_years_present = corn_us["MarketYear"].dropna().unique()

    if len(marketing_years_present) == 0:
        print(f"No usable Corn/US rows found in {raw_path}, skipping.")
        return

    for my in marketing_years_present:
        try:
            row = parse_to_tracker_row(raw_path, marketing_year=my)
            append_to_tracker(row)
        except ValueError as e:
            print(f"Couldn't parse {year}-{month:02d} / {my}: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("months", nargs="+", help="One or more YYYY-MM months to backfill, e.g. 2026-01 2026-02")
    args = parser.parse_args()

    for month_str in args.months:
        year_s, month_s = month_str.split("-")
        print(f"\n--- Backfilling {month_str} ---")
        backfill_month(int(year_s), int(month_s))
        