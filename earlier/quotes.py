"""The quote check of the sample (spec 010, criterion 4).

Usage:
    python -m earlier.quotes

Reads earlier/data/sample-checks.csv and looks for each quote in the text of
its filing, as package 001 does: only the kind and the number of spaces and
line breaks may differ. The filings come from the cache, earlier/cache, so
this needs no network, but it needs the fetched files. It writes
earlier/data/quote-checks.csv with the checksum of each filing, so that the
result can be checked again after the cache is deleted: fetch the filing,
compare its checksum, and look for the quote.
"""

import csv
import hashlib
import sys

from earlier.files import CACHE_FOLDER, CHECKS_PATH, QUOTES_PATH
from source_check.quotes import quote_is_in
from source_check.sec_client import path_in_cache
from source_check.text import Document, html_to_text, split_submission

COLUMNS = ["order", "deal", "address", "document_sha256", "quote_found"]


def documents_of(address: str, content: bytes) -> list[Document]:
    """The text of a fetched file: every document of a complete submission,
    or the one document of an address that names a single document."""
    text = content.decode("utf-8", errors="replace")
    if address.endswith(".txt"):
        return split_submission(text)
    name = address.rsplit("/", 1)[1]
    return [Document("", name, html_to_text(text))]


def quote_rows(check_rows: list[dict]) -> list[dict] | None:
    """One row per quote, or None if a filing is missing from the cache."""
    rows = []
    for row in check_rows:
        if not row["quote"]:
            continue
        path = path_in_cache(row["address"], CACHE_FOLDER)
        if not path.exists():
            return None
        content = path.read_bytes()
        found = quote_is_in(row["quote"], documents_of(row["address"], content))
        rows.append(
            {
                "order": row["order"],
                "deal": row["deal"],
                "address": row["address"],
                "document_sha256": hashlib.sha256(content).hexdigest(),
                "quote_found": "yes" if found else "no",
            }
        )
    return rows


def main() -> int:
    with CHECKS_PATH.open(newline="") as file:
        check_rows = list(csv.DictReader(file))
    rows = quote_rows(check_rows)
    if rows is None:
        print(
            "A filing is missing from earlier/cache. Nothing written.", file=sys.stderr
        )
        return 1
    with QUOTES_PATH.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    found = sum(row["quote_found"] == "yes" for row in rows)
    print(f"{found} of {len(rows)} quotes stand word for word in their filing")
    for row in rows:
        if row["quote_found"] != "yes":
            print(f"  not found: {row['deal']}")
    return 0 if found == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
