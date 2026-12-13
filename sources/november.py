"""The count of each form in November 2026, for T19 (spec 011).

Usage:
    python -m sources.november

November 2026 is the busiest month known: the quarterly reports of the third
quarter came in its first half. This program fetches the listing of the
daily index files of the quarter and the daily index of each filing day of
November (about 20 requests, through the SEC client of package 001, logged
in sources/data/requests.csv). It counts the filings of each form, as the
Collector lists them: each filing once, an amendment with its form. It
writes sources/data/november.csv, one row per filing day.
"""

import csv
import json
import sys

from collector.collect import (
    daily_index_address,
    daily_index_name,
    listed_filings,
    listing_address,
)
from source_check.sec_client import (
    ContactStringMissing,
    RunEnded,
    SecClient,
    read_contact_string,
)
from sources.files import CACHE_FOLDER, NOVEMBER_PATH, REQUESTS_PATH

MONTH = "2026-11"
COLUMNS = ["day", "8-K", "6-K", "10-Q"]


def count_forms(day: str, index_text: str) -> dict:
    """The filings of each form on the day, an amendment counted with its form."""
    row = {"day": day, "8-K": 0, "6-K": 0, "10-Q": 0}
    for filing in listed_filings(day, index_text):
        row[filing["form"].removesuffix("/A")] += 1
    return row


def main() -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2
    client = SecClient(
        "november",
        contact_string,
        log_path=REQUESTS_PATH,
        cache_folder=CACHE_FOLDER,
        max_requests=30,
    )
    try:
        listing = client.fetch(listing_address(f"{MONTH}-01"))
        names = {item["name"] for item in json.loads(listing.body)["directory"]["item"]}
        days = [f"{MONTH}-{n:02d}" for n in range(1, 31)]
        rows = []
        for day in days:
            if daily_index_name(day) not in names:
                continue
            index = client.fetch(daily_index_address(day))
            if index.status != 200:
                print(f"{day}: status {index.status}", file=sys.stderr)
                return 1
            rows.append(count_forms(day, index.body.decode("latin-1")))
    except RunEnded as stop:
        print(stop, file=sys.stderr)
        return 1

    with NOVEMBER_PATH.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    totals = {form: sum(row[form] for row in rows) for form in COLUMNS[1:]}
    print(f"{len(rows)} filing days in November 2026: {totals}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
