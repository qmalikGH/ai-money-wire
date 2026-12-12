"""Check a file of recorded fields against the rules of docs/fields.md.

Usage:
    python -m fields.reference [file]

Without a file it checks the reference, fields/data/reference.csv. Claude
records the reference by hand, from the text of each filing, before a model
is asked (spec 009, "The reference, and its cross-check"). This program
checks the form of every row:

- every field holds a value that docs/fields.md allows
- a value has a quote, unless it is "not stated", "none" or "unclear"
- a quote has at most 30 words and stands word for word in the document it
  names, where only the kind and the number of spaces and line breaks may
  differ
- no cell holds an e-mail address or a telephone number

Whether a value is right, the program cannot tell. It needs the cuts in
fields/cache (python -m fields.fetch).
"""

import re
import sys
from pathlib import Path

from collector.files import cached_cut, read_rows
from fields.files import CACHE_FOLDER, REFERENCE_COLUMNS, REFERENCE_PATH, SETS_PATH
from fields.values import (
    FIELDS,
    MAX_QUOTE_WORDS,
    WITHOUT_QUOTE,
    value_of,
    value_problem,
)
from source_check.quotes import quote_is_in
from source_check.text import Document

EMAIL = re.compile(r"[A-Za-z0-9._+-]+@[A-Za-z0-9-]+\.[a-z]{2,}")
PHONE = re.compile(r"\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")


def quote_problem(row: dict, field: str, docs: list[Document]) -> str | None:
    """What is wrong with the quote of one field, or None."""
    quote = row[f"{field}_quote"].strip()
    document = row[f"{field}_document"].strip()
    if value_of(row, field) in WITHOUT_QUOTE[field]:
        if quote or document:
            return f"{field}: a quote for a value that has none"
        return None
    if not quote:
        return f"{field}: no quote"
    if len(quote.split()) > MAX_QUOTE_WORDS:
        return f"{field}: the quote has more than {MAX_QUOTE_WORDS} words"
    in_document = [doc for doc in docs if doc.file_name == document]
    if not in_document:
        return f"{field}: the quote names no document of the cut"
    if not quote_is_in(quote, in_document):
        return f"{field}: the quote does not stand word for word in {document}"
    return None


def row_problems(row: dict, docs: list[Document] | None) -> list[str]:
    """Everything that is wrong with one row."""
    if list(row) != REFERENCE_COLUMNS:
        return ["the columns are not those of the reference"]
    problems = []
    wrong_value = value_problem(row)
    if wrong_value:
        return [wrong_value]
    if docs is None:
        return ["the cut is not in the cache"]
    for field in FIELDS:
        problem = quote_problem(row, field, docs)
        if problem:
            problems.append(problem)
    for column, cell in row.items():
        if EMAIL.search(cell) or PHONE.search(cell):
            problems.append(f"{column}: an e-mail address or a telephone number")
    return problems


def file_problems(
    rows: list[dict], expected: list[str] | None, cache_folder: Path = CACHE_FOLDER
) -> list[str]:
    """Every problem of a file, each as "accession: what is wrong".

    With `expected`, the file has to hold exactly these filings, each once.
    """
    problems = []
    seen = [row.get("accession", "") for row in rows]
    for accession in sorted({a for a in seen if seen.count(a) > 1}):
        problems.append(f"{accession}: recorded more than once")
    if expected is not None:
        for accession in sorted(set(expected) - set(seen)):
            problems.append(f"{accession}: not recorded")
        for accession in sorted(set(seen) - set(expected)):
            problems.append(f"{accession}: not a filing of the sets")
    for row in rows:
        accession = row.get("accession", "")
        for problem in row_problems(row, cached_cut(cache_folder, accession)):
            problems.append(f"{accession}: {problem}")
    return problems


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    path = Path(argv[0]) if argv else REFERENCE_PATH
    whole = not argv
    rows = read_rows(path)
    expected = [row["accession"] for row in read_rows(SETS_PATH)] if whole else None
    problems = file_problems(rows, expected)
    for problem in problems:
        print(problem)
    print(f"{path.name}: {len(rows)} rows, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
