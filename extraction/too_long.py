"""Mark a stored answer as failed because its filing is too long for the model (spec 009).

Usage:
    python -m extraction.too_long 2026-12-08 0001193805-26-001582 haiku

Before spec 009 the answer program stored only the kind of an error of the
service, "invalid_request_error", and no run asked for such a filing again.
Since spec 009 a filing that the service refuses as too long is stored with
a reason of its own and asked for again in part.

One answer was stored before that change: a filing of 2026-12-08 whose cut
the service counted as 2.9 million tokens and refused with "prompt is too
long" (docs/schedule.md). This program gives that answer the new reason. The
next run of the answer program for the day then asks for the filing in part.

It changes an answer only if it failed with "invalid_request_error". It
sends nothing.
"""

import sys

from extraction.files import ANSWER_COLUMNS, answers_path, read_rows, write_rows
from extraction.service import TOO_LONG

REFUSED_BEFORE = "error from the service: invalid_request_error"


def mark(rows: list[dict], accession: str, model: str) -> int:
    """Gives the matching failed answers the reason TOO_LONG. Returns how many."""
    changed = 0
    for row in rows:
        if (
            row["accession"] == accession
            and row["model"] == model
            and row["status"] == "failed"
            and row["reason"] == REFUSED_BEFORE
        ):
            row["reason"] = TOO_LONG
            changed += 1
    return changed


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 3:
        print(
            "Usage: python -m extraction.too_long YYYY-MM-DD ACCESSION MODEL",
            file=sys.stderr,
        )
        return 2
    day, accession, model = args
    path = answers_path(day)
    rows = read_rows(path)
    changed = mark(rows, accession, model)
    if changed:
        write_rows(rows, path, ANSWER_COLUMNS)
    print(f"{changed} answer(s) marked as too long in {path.name}")
    return 0 if changed else 1


if __name__ == "__main__":
    sys.exit(main())
