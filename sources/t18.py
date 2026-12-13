"""T18: does the filter keep the deals? (spec 011)

Usage:
    python -m sources.t18

Package 001 found 7 deals of the ledger in a 10-Q, with a quote each, in 5
filings (source_check/data/coverage.csv). This program fetches the 5 filings
(one request each, through the SEC client of package 001, logged in
sources/data/requests.csv), runs the filter on the main document of each,
and checks whether each quote stands word for word in the kept paragraphs.
It writes sources/data/t18.csv and prints the result.
"""

import csv
import sys

from source_check.filings import submission_address
from source_check.quotes import quote_is_in
from source_check.sec_client import (
    ContactStringMissing,
    RunEnded,
    SecClient,
    read_contact_string,
)
from source_check.text import Document, split_submission
from sources.files import CACHE_FOLDER, COVERAGE_PATH, REQUESTS_PATH, T18_PATH
from sources.filter import kept_paragraphs

T18_COLUMNS = [
    "deal",
    "accession",
    "main_characters",
    "kept_characters",
    "quote_kept",
]
MAIN_TYPES = ("10-Q", "10-Q/A")
# The bands of T18 in the spec, by the number of quotes kept out of 7
BANDS = [(6, "6 or 7 of 7"), (0, "5 or fewer")]


def quote_rows(path=COVERAGE_PATH) -> list[dict]:
    """The deals of package 001 found in a 10-Q, with accession number and quote."""
    with open(path, newline="") as file:
        return [row for row in csv.DictReader(file) if row["form"] == "10-Q"]


def filer_cik(accession: str) -> str:
    """The CIK in the accession number. The 5 filings were filed by the companies
    themselves, so it is the company's, and the SEC keeps the filing under it."""
    return str(int(accession.split("-")[0]))


def main_text(submission: str) -> str:
    docs = [d for d in split_submission(submission) if d.type in MAIN_TYPES]
    if not docs:
        raise ValueError("no main document of type 10-Q")
    return docs[0].text


def band(kept: int) -> str:
    return next(name for lowest, name in BANDS if kept >= lowest)


def main() -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2
    client = SecClient(
        "t18",
        contact_string,
        log_path=REQUESTS_PATH,
        cache_folder=CACHE_FOLDER,
        max_requests=10,
    )

    rows = []
    for deal in quote_rows():
        accession = deal["accession"]
        try:
            response = client.fetch(submission_address(filer_cik(accession), accession))
        except RunEnded as stop:
            print(stop, file=sys.stderr)
            return 1
        if response.status != 200:
            print(f"{accession}: status {response.status}", file=sys.stderr)
            return 1
        text = main_text(response.body.decode("utf-8", errors="replace"))
        kept = kept_paragraphs(text)
        found = quote_is_in(deal["quote"], [Document("10-Q", "", kept)])
        rows.append(
            {
                "deal": deal["deal"],
                "accession": accession,
                "main_characters": len(text),
                "kept_characters": len(kept),
                "quote_kept": "yes" if found else "no",
            }
        )

    with T18_PATH.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=T18_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    kept = sum(row["quote_kept"] == "yes" for row in rows)
    for row in rows:
        print(
            f"{row['deal']}: {row['kept_characters']} of {row['main_characters']} "
            f"characters kept, quote kept: {row['quote_kept']}"
        )
    print(f'T18: {kept} of {len(rows)} quotes kept, band "{band(kept)}"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
