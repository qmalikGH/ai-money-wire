"""Criterion 10 of spec 001: does the search find every 8-K filing with item 1.01?

Usage:
    python -m source_check.crosscheck

For the day drawn in sample.py, the SEC's daily index lists every 8-K and 8-K/A
filed that day. For each of them, the program reads the item codes on the
filing's own index page. It then marks which filings the two searches for the
heading of item 1.01 found with that item. Writes data/crosscheck.csv, one row
per filing of the day.
"""

import csv
import re
import sys
from pathlib import Path

from source_check.sample import GROUP_SEARCH, draw, filings_of, read_hits
from source_check.sec_client import (
    PACKAGE_FOLDER,
    ContactStringMissing,
    SecClient,
    read_contact_string,
)

CROSSCHECK_PATH = PACKAGE_FOLDER / "data" / "crosscheck.csv"
ITEM_101_SEARCHES = ("item_101_heading", "item_101_number")

CROSSCHECK_COLUMNS = [
    "day",
    "accession",
    "form",
    "cik",
    "items_on_index_page",
    "item_101_on_index_page",
    "found_with_item_101_by_search",
]


def daily_index_address(day: str) -> str:
    return f"https://www.sec.gov/Archives/edgar/daily-index/2026/QTR4/form.{day.replace('-', '')}.idx"


def index_page_address(cik: str, accession: str) -> str:
    folder = accession.replace("-", "")
    return (
        f"https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{accession}-index.htm"
    )


def eight_k_filings(index_text: str, day: str) -> dict[str, tuple[str, str]]:
    """Accession number -> (form, CIK) for every 8-K and 8-K/A filed on the day.

    A line of the daily index ends with the date and the file name, for example
    "... 20261106    edgar/data/2064314/0001213900-26-116874.txt". A filing with
    several filers has one line per filer. The first one is kept.
    """
    filings = {}
    for line in index_text.splitlines():
        parts = line.split()
        if not parts or parts[0] not in ("8-K", "8-K/A"):
            continue
        date, file_name = parts[-2], parts[-1]
        if date != day.replace("-", ""):
            continue
        _, _, cik, name = file_name.split("/")
        filings.setdefault(name.removesuffix(".txt"), (parts[0], cik))
    return filings


def items_on_index_page(html: str) -> list[str]:
    block = re.search(
        r'<div class="infoHead">Items</div>\s*<div class="info">(.*?)</div>',
        html,
        re.DOTALL,
    )
    if block is None:
        return []
    return re.findall(r"Item (\d+\.\d+)", block.group(1))


def found_by_search(hits: list[dict], day: str) -> set[str]:
    """Filings of the day that the item 1.01 searches found with item 1.01."""
    return {
        row["accession"]
        for row in hits
        if row["search"] in ITEM_101_SEARCHES
        and row["filed"] == day
        and "1.01" in row["items"].split()
    }


def main() -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2

    hits = read_hits()
    _, _, day = draw(filings_of(hits, GROUP_SEARCH))
    found = found_by_search(hits, day)

    client = SecClient("crosscheck", contact_string)
    index = client.fetch(daily_index_address(day))
    if index.status != 200:
        print(f"Daily index: status {index.status}", file=sys.stderr)
        return 1
    filings = eight_k_filings(index.body.decode("latin-1"), day)

    rows = []
    for accession, (form, cik) in sorted(filings.items()):
        page = client.fetch(index_page_address(cik, accession))
        if page.status != 200:
            print(f"{accession}: status {page.status}", file=sys.stderr)
            return 1
        items = items_on_index_page(page.body.decode("utf-8", errors="replace"))
        rows.append(
            {
                "day": day,
                "accession": accession,
                "form": form,
                "cik": cik,
                "items_on_index_page": " ".join(items),
                "item_101_on_index_page": "yes" if "1.01" in items else "no",
                "found_with_item_101_by_search": "yes" if accession in found else "no",
            }
        )

    write_rows(rows, CROSSCHECK_PATH)
    on_pages = sum(row["item_101_on_index_page"] == "yes" for row in rows)
    print(
        f"Run {client.run}: {len(rows)} filings on {day}. Item 1.01 on the index "
        f"pages: {on_pages}. Found with item 1.01 by the search: {len(found)}"
    )
    return 0


def write_rows(rows: list[dict], path: Path) -> None:
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(
            file, fieldnames=CROSSCHECK_COLUMNS, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    sys.exit(main())
