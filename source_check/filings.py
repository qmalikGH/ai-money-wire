"""The filings to label: fetch them, and read them back from the cache.

Usage:
    python -m source_check.filings

Fetches the complete submission of every filing in data/labelling_set.csv,
one request per filing, into source_check/cache. It also writes the plain
text of each filing to source_check/cache/text/<accession>.txt, for reading
while labelling. Both stay in the cache, which git ignores.
"""

import csv
import sys

from source_check.sample import LABELLING_SET_PATH
from source_check.sec_client import (
    CACHE_FOLDER,
    ContactStringMissing,
    SecClient,
    read_contact_string,
)
from source_check.text import Document, split_submission

TEXT_FOLDER = CACHE_FOLDER / "text"


def submission_address(cik: str, accession: str) -> str:
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession}.txt"


def read_labelling_set() -> list[dict]:
    with LABELLING_SET_PATH.open(newline="") as file:
        return list(csv.DictReader(file))


def documents(client: SecClient, cik: str, accession: str) -> list[Document]:
    """The documents of a filing, from the cache or else from the SEC."""
    response = client.fetch(submission_address(cik, accession))
    if response.status != 200:
        raise RuntimeError(f"{accession}: status {response.status}")
    return split_submission(response.body.decode("utf-8", errors="replace"))


def readable_text(accession: str, docs: list[Document]) -> str:
    parts = [f"FILING {accession}"]
    for number, document in enumerate(docs, start=1):
        parts.append(
            f"\n===== DOCUMENT {number}: {document.type} ({document.file_name}) =====\n"
        )
        parts.append(document.text)
    return "\n".join(parts) + "\n"


def main() -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2

    client = SecClient("filings", contact_string)
    TEXT_FOLDER.mkdir(parents=True, exist_ok=True)
    filings = read_labelling_set()
    for row in filings:
        docs = documents(client, row["cik"], row["accession"])
        text_path = TEXT_FOLDER / f"{row['accession']}.txt"
        text_path.write_text(readable_text(row["accession"], docs))
    print(f"Run {client.run}: {len(filings)} filings, {client.requests_sent} requests")
    return 0


if __name__ == "__main__":
    sys.exit(main())
