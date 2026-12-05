"""Question 1 of spec 001: what the SEC's full-text search finds in November 2026.

Usage:
    python -m source_check.search

Four searches over 8-K filings filed from 2026-11-01 to 2026-11-30. The filter
"8-K" of the search includes changed filings (8-K/A); the column "form" tells
them apart, so the variants without 8-K/A need no searches of their own.

- ai_phrase: "artificial intelligence" in quotes, as one phrase
- ai_words: artificial intelligence without quotes
- item_101_heading and item_101_number: the heading of item 1.01, for the count
  of all 8-K filings with item 1.01 (spec 001, "The sources")

The search answers with at most 100 documents per page. The program asks for
page after page until it has as many documents as the search reports. It
writes data/search_hits.csv, one row per search and document.
"""

import csv
import json
import sys
from pathlib import Path
from urllib.parse import quote, urlencode

from source_check.sec_client import (
    PACKAGE_FOLDER,
    ContactStringMissing,
    SecClient,
    read_contact_string,
)

HITS_PATH = PACKAGE_FOLDER / "data" / "search_hits.csv"

FIRST_DAY = "2026-11-01"
LAST_DAY = "2026-11-30"
PAGE_SIZE = 100

SEARCHES = {
    "ai_phrase": '"artificial intelligence"',
    "ai_words": "artificial intelligence",
    "item_101_heading": '"Entry into a Material Definitive Agreement"',
    "item_101_number": '"Item 1.01"',
}

HIT_COLUMNS = [
    "search",
    "accession",
    "document",
    "document_type",
    "form",
    "filed",
    "cik",
    "company",
    "items",
]


def page_address(query: str, start: int) -> str:
    parameters = {
        "q": query,
        "forms": "8-K",
        "dateRange": "custom",
        "startdt": FIRST_DAY,
        "enddt": LAST_DAY,
        "from": start,
    }
    return "https://efts.sec.gov/LATEST/search-index?" + urlencode(
        parameters, quote_via=quote
    )


def read_page(body: bytes) -> tuple[int, list[dict]]:
    """The total number of documents found, and the rows of this page."""
    answer = json.loads(body)
    total = answer["hits"]["total"]
    if total["relation"] != "eq":
        raise ValueError(f"The search gives no exact total: {total}")
    rows = [hit_to_row(hit) for hit in answer["hits"]["hits"]]
    return total["value"], rows


def hit_to_row(hit: dict) -> dict:
    source = hit["_source"]
    accession, document = hit["_id"].split(":", 1)
    if source["root_forms"] != ["8-K"]:
        raise ValueError(f"Not an 8-K: {hit['_id']} {source['root_forms']}")
    if not FIRST_DAY <= source["file_date"] <= LAST_DAY:
        raise ValueError(f"Filed outside November: {hit['_id']}")
    return {
        "accession": accession,
        "document": document,
        "document_type": source["file_type"],
        "form": source["form"],
        "filed": source["file_date"],
        "cik": source["ciks"][0].lstrip("0"),
        "company": company_name(source["display_names"][0]),
        "items": " ".join(source["items"] or []),
    }


def company_name(display_name: str) -> str:
    """'Example Corp  (EXMP)  (CIK 0000000001)' becomes 'Example Corp'."""
    return display_name.split("  (")[0].strip()


def run_search(client: SecClient, name: str) -> list[dict]:
    query = SEARCHES[name]
    rows = []
    start = 0
    total = None
    while total is None or start < total:
        response = client.fetch(page_address(query, start))
        if response.status != 200:
            raise RuntimeError(f"Search {name}, from {start}: status {response.status}")
        total, page_rows = read_page(response.body)
        rows.extend(page_rows)
        start += PAGE_SIZE

    unique = {(row["accession"], row["document"]): row for row in rows}
    if len(unique) != total:
        raise RuntimeError(
            f"Search {name}: {total} documents reported, {len(unique)} different ones read"
        )
    print(f"{name}: {total} documents in {len({r['accession'] for r in rows})} filings")
    return [{"search": name, **row} for row in unique.values()]


def write_hits(rows: list[dict], path: Path = HITS_PATH) -> None:
    rows = sorted(
        rows, key=lambda row: (row["search"], row["accession"], row["document"])
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=HIT_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2

    client = SecClient("search", contact_string)
    rows = []
    for name in SEARCHES:
        rows.extend(run_search(client, name))
    write_hits(rows)
    print(f"Run {client.run}: {client.requests_sent} requests. Wrote {HITS_PATH.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
