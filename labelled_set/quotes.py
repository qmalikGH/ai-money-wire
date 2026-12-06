"""The quote check of package 002: does every quote stand word for word in its cut?

Usage:
    python -m labelled_set.quotes

Reads the quotes in data/labels_claude.csv and looks for each one in the cut
of its filing: the main document and the press releases (exhibits 99), the
text Claude labelled from. Only the kind and the number of spaces and line
breaks may differ, as in package 001. The filings come from labelled_set/cache,
so this needs no network, but it needs the fetched files.
"""

import sys
from pathlib import Path

from labelled_set.fetch import cut
from labelled_set.files import CACHE_FOLDER, LABELS_CLAUDE_PATH, SET_PATH, read_rows
from source_check.filings import submission_address
from source_check.quotes import quote_is_in
from source_check.sec_client import path_in_cache
from source_check.text import Document, split_submission

MAX_QUOTE_WORDS = 30


def cached_cut(cik: str, accession: str) -> list[Document] | None:
    """The cut of a filing from the cache, or None if it was not fetched."""
    path = path_in_cache(submission_address(cik, accession), CACHE_FOLDER)
    if not path.exists():
        return None
    return cut(split_submission(path.read_bytes().decode("utf-8", errors="replace")))


def quote_problem(row: dict, docs: list[Document] | None) -> str | None:
    """What is wrong with the quote of one label, or None."""
    if docs is None:
        return "the filing is not in the cache"
    if len(row["quote"].split()) > MAX_QUOTE_WORDS:
        return f"the quote has more than {MAX_QUOTE_WORDS} words"
    in_document = [d for d in docs if d.file_name == row["document"]]
    if not in_document:
        return f"the cut has no document {row['document']}"
    if not quote_is_in(row["quote"], in_document):
        return "quote not found"
    return None


def check_quotes(labels_path: Path = LABELS_CLAUDE_PATH) -> tuple[int, list[str]]:
    """How many quotes were checked, and the problems found."""
    ciks = {row["accession"]: row["cik"] for row in read_rows(SET_PATH)}
    rows = [row for row in read_rows(labels_path) if row["quote"]]
    problems = []
    for row in rows:
        problem = quote_problem(
            row, cached_cut(ciks[row["accession"]], row["accession"])
        )
        if problem:
            problems.append(f"{row['accession']}: {problem}")
    return len(rows), problems


def main() -> int:
    checked, problems = check_quotes()
    for problem in problems:
        print(problem)
    print(f"{checked} quotes checked, {checked - len(problems)} found word for word")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
