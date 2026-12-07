"""Take out a quote that names a person, before it is committed (spec 004).

Usage:
    python -m extraction.withhold measurement-set 0001234567-26-000001 haiku
    python -m extraction.withhold 2026-12-01 0001234567-26-000001 haiku

Claude reads every quote of a "yes" and a "borderline" before the answers
are committed. A quote that names a person is not stored: the answer keeps
its label and its document, and the quote check says "names a person".
In T8 that counts as a quote not found.

A quote of more than 30 words is handled the same way by the answer program
itself, with the quote check "too long" (spec 006).
"""

import sys

from extraction.files import ANSWER_COLUMNS, answers_path, read_rows, write_rows


def withhold(rows: list[dict], accession: str, model: str) -> int:
    """Empties the quote of the matching answers. Returns how many were changed."""
    changed = 0
    for row in rows:
        if row["accession"] == accession and row["model"] == model and row["quote"]:
            row["quote"] = ""
            row["quote_check"] = "names a person"
            changed += 1
    return changed


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 3:
        print(
            "Usage: python -m extraction.withhold measurement-set|YYYY-MM-DD "
            "ACCESSION MODEL",
            file=sys.stderr,
        )
        return 2
    filings, accession, model = args
    path = answers_path(filings)
    rows = read_rows(path)
    changed = withhold(rows, accession, model)
    if changed:
        write_rows(rows, path, ANSWER_COLUMNS)
    print(f"{changed} quote(s) taken out of {path.name}")
    return 0 if changed else 1


if __name__ == "__main__":
    sys.exit(main())
