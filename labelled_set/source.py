"""The source of Phase 1 in November 2026: every 8-K and 8-K/A, counted from the daily index.

Usage:
    python -m labelled_set.source

Spec 002, "The source in November 2026". The program reads the SEC's listing
of the daily index files of the fourth quarter of 2026, takes the file of type
"form" of every day from 2026-11-01 to 2026-11-30, and keeps every filing of
form 8-K or 8-K/A filed that day. A day without a file is a day the SEC took
no filings, so no address is guessed.

Writes data/source.csv, one row per filing: the day, the accession number,
the form and the CIK of the first filer listed.
"""

import json
import re
import sys

from labelled_set.files import SOURCE_PATH, sec_client, write_rows
from source_check.crosscheck import daily_index_address, eight_k_filings
from source_check.sec_client import ContactStringMissing, read_contact_string

LISTING_ADDRESS = "https://www.sec.gov/Archives/edgar/daily-index/2026/QTR4/index.json"
SOURCE_COLUMNS = ["day", "accession", "form", "cik"]


def november_days(listing: dict) -> list[str]:
    """The days of November 2026 that have a daily index file of type "form"."""
    days = []
    for item in listing["directory"]["item"]:
        found = re.fullmatch(r"form\.(2026)(11)(\d\d)\.idx", item["name"])
        if found:
            days.append("-".join(found.groups()))
    return sorted(days)


def source_rows(day: str, index_text: str) -> list[dict]:
    """One row per 8-K and 8-K/A in the daily index of one day."""
    filings = eight_k_filings(index_text, day)
    if not filings:
        raise ValueError(f"The daily index of {day} lists no 8-K. Is it complete?")
    return [
        {"day": day, "accession": accession, "form": form, "cik": cik}
        for accession, (form, cik) in sorted(filings.items())
    ]


def main() -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2

    client = sec_client("source", contact_string)
    listing = client.fetch(LISTING_ADDRESS)
    if listing.status != 200:
        print(f"Listing of the daily index: status {listing.status}", file=sys.stderr)
        return 1
    days = november_days(json.loads(listing.body))

    rows = []
    for day in days:
        index = client.fetch(daily_index_address(day))
        if index.status != 200:
            print(f"Daily index of {day}: status {index.status}", file=sys.stderr)
            return 1
        rows += source_rows(day, index.body.decode("latin-1"))

    accessions = [row["accession"] for row in rows]
    if len(accessions) != len(set(accessions)):
        raise ValueError("A filing is listed on more than one day.")

    write_rows(rows, SOURCE_PATH, SOURCE_COLUMNS)
    print(
        f"Run {client.run}: {len(rows)} filings of type 8-K or 8-K/A on "
        f"{len(days)} filing days, {client.requests_sent} requests"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
