"""Question 5 of spec 001: how long are the filings?

Usage:
    python -m source_check.length

Measures two sets of filings (spec 001, "Length"):

- the 111 labelled filings of data/labelling_set.csv: group A and the sample
  of group B. They are in the cache already.
- every 8-K filing with item 1.01 of the cross-check day, from
  data/crosscheck.csv. Those not in the cache yet are fetched, one request each.

Length is counted in characters of plain text, as text.split_submission makes
it, in three cuts:

- main: the main document alone (type 8-K or 8-K/A)
- main_and_ex99: the main document and the press releases (exhibits 99)
- main_and_all_exhibits: the main document and every exhibit

Pictures, packed files and XBRL data hold no text and do not count
(text.NOT_TEXT). Writes data/lengths.csv, one row per filing and set. A filing
that is in both sets has a row in each.
"""

import csv
import sys

from source_check.crosscheck import CROSSCHECK_PATH
from source_check.filings import documents, read_labelling_set
from source_check.sec_client import (
    PACKAGE_FOLDER,
    ContactStringMissing,
    SecClient,
    read_contact_string,
)
from source_check.text import Document

LENGTHS_PATH = PACKAGE_FOLDER / "data" / "lengths.csv"

MAIN_TYPES = ("8-K", "8-K/A")
CUTS = ("main", "main_and_ex99", "main_and_all_exhibits")
LENGTHS_COLUMNS = ["set", "accession", "cik", *CUTS]

# The names of the sets in data/lengths.csv
GROUP_A = "group_A"
GROUP_B_SAMPLE = "group_B_sample"
ITEM_101_DAY = "item_101_day"


def lengths(docs: list[Document]) -> dict[str, int]:
    """Characters of plain text in each of the three cuts."""
    main = sum(len(d.text) for d in docs if d.type in MAIN_TYPES)
    press_releases = sum(len(d.text) for d in docs if d.type.startswith("EX-99"))
    everything = sum(len(d.text) for d in docs)
    return {
        "main": main,
        "main_and_ex99": main + press_releases,
        "main_and_all_exhibits": everything,
    }


def filings_to_measure() -> list[tuple[str, str, str]]:
    """(set, accession, CIK) for every filing to measure, sorted."""
    sets = {"A": GROUP_A, "B": GROUP_B_SAMPLE}
    filings = [
        (sets[row["group"]], row["accession"], row["cik"])
        for row in read_labelling_set()
    ]
    with CROSSCHECK_PATH.open(newline="") as file:
        filings += [
            (ITEM_101_DAY, row["accession"], row["cik"])
            for row in csv.DictReader(file)
            if row["item_101_on_index_page"] == "yes"
        ]
    return sorted(filings)


def main() -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2

    client = SecClient("length", contact_string)
    rows = []
    other_types = set()
    for set_name, accession, cik in filings_to_measure():
        docs = documents(client, cik, accession)
        if not any(d.type in MAIN_TYPES for d in docs):
            raise RuntimeError(f"{accession}: no main document of type 8-K")
        other_types |= {
            d.type for d in docs if d.type not in MAIN_TYPES and d.type[:3] != "EX-"
        }
        rows.append(
            {"set": set_name, "accession": accession, "cik": cik} | lengths(docs)
        )

    with LENGTHS_PATH.open("w", newline="") as file:
        writer = csv.DictWriter(file, LENGTHS_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    print(
        f"Run {client.run}: {len(rows)} filings measured, {client.requests_sent} requests"
    )
    if other_types:
        print(f"Documents that are neither 8-K nor an exhibit: {sorted(other_types)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
