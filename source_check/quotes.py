"""The quote check: does every quote stand word for word in its filing?

Usage:
    python -m source_check.quotes

Reads the quotes in data/labels_claude.csv and in data/coverage.csv and looks
for each one in the text of its filing: the main document and every exhibit
that was fetched. Only the kind and the number of spaces and line breaks may
differ (spec 001, "Quotes"). The filings come from the cache, so this needs no
network, but it needs the fetched files.
"""

import csv
import sys
from pathlib import Path

from source_check.coverage import COVERAGE_SEARCHED_PATH, cached_candidate
from source_check.filings import read_labelling_set, submission_address
from source_check.sec_client import PACKAGE_FOLDER, path_in_cache
from source_check.text import Document, split_submission, squeeze_spaces

LABELS_PATH = PACKAGE_FOLDER / "data" / "labels_claude.csv"
COVERAGE_PATH = PACKAGE_FOLDER / "data" / "coverage.csv"


def quote_is_in(quote: str, documents: list[Document]) -> bool:
    wanted = squeeze_spaces(quote)
    return any(wanted in squeeze_spaces(document.text) for document in documents)


def cached_documents(cik: str, accession: str) -> list[Document] | None:
    path = path_in_cache(submission_address(cik, accession))
    if not path.exists():
        return None
    return split_submission(path.read_bytes().decode("utf-8", errors="replace"))


def check_quotes(labels_path: Path = LABELS_PATH) -> tuple[int, list[str]]:
    """How many quotes were checked, and the problems found."""
    ciks = {row["accession"]: row["cik"] for row in read_labelling_set()}
    with labels_path.open(newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["quote"]]

    problems = []
    for row in rows:
        documents = cached_documents(ciks[row["accession"]], row["accession"])
        if documents is None:
            problems.append(f"{row['accession']}: the filing is not in the cache")
        elif not quote_is_in(row["quote"], documents):
            problems.append(f"{row['accession']}: quote not found")
    return len(rows), problems


def check_coverage_quotes(coverage_path: Path = COVERAGE_PATH) -> tuple[int, list[str]]:
    """The same for the filings that report a deal of the ledger."""
    with COVERAGE_SEARCHED_PATH.open(newline="") as file:
        searched = {
            (row["deal"], row["accession"]): row
            for row in csv.DictReader(file)
            if row["accession"]
        }
    with coverage_path.open(newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["quote"]]

    problems = []
    for row in rows:
        documents = cached_candidate(searched[(row["deal"], row["accession"])])
        if documents is None:
            problems.append(f"{row['deal']}: the filing is not in the cache")
        elif not quote_is_in(row["quote"], documents):
            problems.append(f"{row['deal']}: quote not found")
    return len(rows), problems


def main() -> int:
    results = [("labels", check_quotes())]
    if COVERAGE_PATH.exists():
        results.append(("coverage", check_coverage_quotes()))
    for name, (checked, problems) in results:
        for problem in problems:
            print(problem)
        print(
            f"{name}: {checked} quotes checked, "
            f"{checked - len(problems)} found word for word"
        )
    return 1 if any(problems for _, (_, problems) in results) else 0


if __name__ == "__main__":
    sys.exit(main())
