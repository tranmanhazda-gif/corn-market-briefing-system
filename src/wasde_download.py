"""
Downloads USDA's official monthly WASDE data file directly from usda.gov.

This is NOT scraping in the traditional sense (no HTML parsing, no BeautifulSoup).
USDA publishes a stable, predictable, already-tabular CSV for every WASDE release:

    https://www.usda.gov/sites/default/files/documents/oce-wasde-report-data-YYYY-MM.csv

One CSV covers every commodity in that month's report (wheat, corn, soybeans,
cotton, etc.) in "tidy" format: one row per (commodity, region, attribute,
marketing year) combination. We download the whole file, then filter down to
just the corn / United States rows in parse_wasde.py.

Occasionally USDA reposts a corrected file with a "-V2" suffix (this happened
for May and June 2026, for example, after a wheat-table error was found).
This script tries the plain filename first, then the V2 filename if the first
one 404s.
"""
import requests
import os

BASE_URL = "https://www.usda.gov/sites/default/files/documents/oce-wasde-report-data-{year}-{month:02d}{suffix}.csv"

# usda.gov's server rejects requests that don't look like they're coming from
# a real browser - the default "python-requests/x.x" User-Agent gets a flat
# 403 even though the file exists and is publicly downloadable. Sending a
# normal browser User-Agent fixes this.
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}


def download_wasde_csv(year: int, month: int, output_dir: str = "data/raw_wasde"):
    """
    Downloads the WASDE tidy-data CSV for a given year/month.
    Returns the local file path on success, raises on failure.
    """
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"wasde-{year}-{month:02d}.csv")

    for suffix in ["", "-V2"]:
        url = BASE_URL.format(year=year, month=month, suffix=suffix)
        response = requests.get(url, headers=HEADERS, timeout=30)
        if response.status_code == 200:
            with open(output_path, "wb") as f:
                f.write(response.content)
            print(f"Downloaded: {url}")
            print(f"Saved to: {output_path}")
            return output_path
        else:
            print(f"Not found (status {response.status_code}): {url}")

    raise FileNotFoundError(
        f"Could not find a WASDE CSV for {year}-{month:02d} at either the plain "
        f"or -V2 URL. USDA may not have published this month yet, or the naming "
        f"pattern has changed - check https://www.usda.gov/historical-wasde-report-data-3 manually."
    )


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 3:
        print("Usage: python wasde_download.py <year> <month>")
        print("Example: python wasde_download.py 2026 9")
        sys.exit(1)
    download_wasde_csv(int(sys.argv[1]), int(sys.argv[2]))