"""
Parses a downloaded WASDE CSV down to just the U.S. corn balance sheet,
and appends a new row to data/wasde_tracker.csv in the same format the
Streamlit app and wasde_tracker.py chart already expect.

IMPORTANT - run explore mode first before trusting the parse:
The raw USDA file mixes several different table types together (the main
balance sheet, AND a separate "Reliability of Projections" section that
also has Commodity == "Corn" but totally different Attribute values and
Value meanings - those are historical accuracy statistics, not this
month's actual numbers). This script filters using ReliabilityProjection
being empty to exclude those, but the exact Attribute label spelling
(e.g. "Feed and Residual" vs "Feed & Residual Use") needs to be confirmed
against a real downloaded file before the column mapping below can be
trusted. Run with --explore first.
"""
import pandas as pd
import argparse
import os

TRACKER_PATH = "data/wasde_tracker.csv"

ATTRIBUTE_MAP = {
    "Beginning Stocks": "beginning_stocks_bb",
    "Production": "production_bb",
    "Ending Stocks": "ending_stocks_bb",
    "Feed and Residual": "feed_use_bb",
    "Exports": "exports_bb",
    "Ethanol & by-products": "ethanol_use_bb",
    "Yield per Harvested Acre": "yield_bpa",
    "Area Planted": "planted_acres_ma",
}


def explore(csv_path: str):
    df = pd.read_csv(csv_path)
    loosely_corn = df[df["Commodity"].astype(str).str.contains("Corn", case=False, na=False)]

    print("=== Unique (Commodity, Region, Unit) combos containing 'Corn' ===")
    combo_counts = loosely_corn.groupby(["Commodity", "Region", "Unit"]).size()
    print(combo_counts.to_string())

    print("\n=== Rows for Commodity == 'Corn' AND Region == 'United States' ===")
    corn_us = df[(df["Commodity"] == "Corn") & (df["Region"] == "United States")]
    balance_sheet_rows = corn_us[corn_us["ReliabilityProjection"].isna()]

    print(f"\nFound {len(balance_sheet_rows)} such rows (excluding Reliability section).")
    print("\nUnique Unit values within this filter:")
    print(balance_sheet_rows["Unit"].unique())
    print("\nUnique Attribute values within this filter:")
    print(balance_sheet_rows["Attribute"].unique())
    print("\nUnique MarketYear values within this filter:")
    print(balance_sheet_rows["MarketYear"].unique())
    print("\nFull rows, sorted by Unit so the two tables (if both present) are easy to tell apart:")
    print(
        balance_sheet_rows[["Unit", "Attribute", "MarketYear", "ProjEstFlag", "Value"]]
        .sort_values("Unit")
        .to_string()
    )


def parse_to_tracker_row(csv_path: str, marketing_year: str = "2026/27"):
    df = pd.read_csv(csv_path)
    corn_us = df[
        (df["Commodity"] == "Corn")
        & (df["Region"] == "United States")
        & (df["Unit"].isin(["Million Bushels", "Bushels", "Million Acres"]))  # excludes the parallel Million Metric Tons / $/bu / Percent / Years tables for the same Region        & (df["ReliabilityProjection"].isna())
        & (df["MarketYear"] == marketing_year)
    ]

    if corn_us.empty:
        raise ValueError(
            f"No Corn/US Million Bushels rows found for marketing year {marketing_year}. "
            f"Run explore(csv_path) to see what's actually in this file."
        )

    release_date = pd.to_datetime(corn_us["ReleaseDate"].iloc[0]).strftime("%Y-%m-%d")

    row = {
        "release_date": release_date,
        "marketing_year": marketing_year,
    }

    for _, r in corn_us.iterrows():
        col_name = ATTRIBUTE_MAP.get(r["Attribute"])
        if col_name:
            value = r["Value"]
            # wasde_tracker.csv stores stocks/use/production columns in BILLION
            # bushels (the "_bb" suffix), but USDA's raw file reports these in
            # MILLION bushels. Divide by 1000 to match the tracker's existing
            # convention. Yield (bushels/acre) and planted acres (million acres)
            # are NOT bushel-count columns, so they're left unconverted.
            if col_name not in ("yield_bpa", "planted_acres_ma"):
                value = value / 1000
            row[col_name] = value

    row["notes"] = f"Auto-pulled from USDA WASDE-{corn_us['WasdeNumber'].iloc[0]}"
    return row


def append_to_tracker(row: dict, tracker_path: str = TRACKER_PATH):
    existing = pd.read_csv(tracker_path)
    duplicate = (
        (existing["release_date"] == row["release_date"])
        & (existing["marketing_year"] == row["marketing_year"])
    ).any()

    if duplicate:
        print(f"Row for {row['release_date']} / {row['marketing_year']} already exists. Skipping.")
        return

    updated = pd.concat([existing, pd.DataFrame([row])], ignore_index=True)
    updated.to_csv(tracker_path, index=False)
    print(f"Appended new row to {tracker_path}: {row}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path", help="Path to a downloaded WASDE csv (from wasde_download.py)")
    parser.add_argument("--explore", action="store_true", help="Print raw Attribute/MarketYear values instead of parsing")
    parser.add_argument("--marketing-year", default="2026/27", help="Marketing year to extract, e.g. 2026/27")
    parser.add_argument("--dry-run", action="store_true", help="Parse and print the row but don't write to tracker")
    args = parser.parse_args()

    if args.explore:
        explore(args.csv_path)
    else:
        row = parse_to_tracker_row(args.csv_path, args.marketing_year)
        print("Parsed row:", row)
        if not args.dry_run:
            append_to_tracker(row)