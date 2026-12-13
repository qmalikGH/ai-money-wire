"""Draw the filings whose fields the reference records (spec 009, "In scope" 4).

Usage:
    python -m fields.sets

The reference covers every filing that the model labelled "yes" or
"borderline" in the first request:

- the 35 rows of the filing days 2026-12-01 to 2026-12-11
- the 51 filings of the measurement set of package 004. Most were filed in
  November 2026, the deals of part K also earlier

One filing is in both groups: a lease that was filed on 2026-12-01 and is a
deal of part K. It counts once, as a row of December. So the reference holds
85 filings.

Of the 50 other filings of the measurement set, 14 are drawn with the seed.
Claude may look at these while writing the instructions for the fields. The
other 71 filings are the test set: the accuracy of a field is counted on
them, and the instructions are written without looking at them.

The program sends no request to the SEC. It reads the answers and the
filings of the filing days from the database (spec 014). Run twice, it
writes the same file.
"""

import random
import sys
from pathlib import Path

from collector.files import read_rows, write_rows
from database.store import StoreError, open_store
from extraction.files import DATA_FOLDER as EXTRACTION_DATA_FOLDER
from extraction.files import MEASUREMENT_SET_NAME
from fields.files import FOR_INSTRUCTIONS, FOR_TEST, SEED, SET_COLUMNS, SETS_PATH

LABELLED_SET_PATH = (
    Path(__file__).parent.parent / "labelled_set" / "data" / "labelled_set.csv"
)

MODEL = "haiku"
ROW_LABELS = ("yes", "borderline")
# The filing days whose rows are in the reference
FIRST_DAY = "2026-12-01"
LAST_DAY = "2026-12-11"
# Package 009 measured the 8-Ks. The 6-Ks and 10-Qs of these days came with
# spec 011, after the measurement
MEASURED_FORMS = ("8-K", "8-K/A")
# How many filings of the measurement set are for writing the instructions
FOR_INSTRUCTIONS_COUNT = 14


def is_row(answer: dict) -> bool:
    """True for an answer of the model that the page shows as a row."""
    return (
        answer["model"] == MODEL
        and answer["status"] == "answered"
        and answer["label"] in ROW_LABELS
    )


def december_rows(answers: list[dict], filings: list[dict]) -> list[dict]:
    """The rows of the filing days of the reference, with the number of the company."""
    by_accession = {f["accession"]: f for f in filings}
    rows = []
    for answer in answers:
        filing = by_accession.get(answer["accession"])
        if filing is None or not is_row(answer):
            continue
        if (
            FIRST_DAY <= filing["day"] <= LAST_DAY
            and filing.get("form", "8-K") in MEASURED_FORMS
        ):
            rows.append(
                {
                    "accession": answer["accession"],
                    "cik": filing["cik"],
                    "month": filing["day"][:7],
                    "label": answer["label"],
                    "use": FOR_TEST,
                }
            )
    return rows


def measurement_rows(
    answers: list[dict], labelled_set: list[dict], already: set[str]
) -> list[dict]:
    """The measurement set's "yes" and "borderline", 14 of them for the instructions.

    A filing in `already` is a row of December and is left out here.
    """
    by_accession = {f["accession"]: f for f in labelled_set}
    rows = [
        {
            "accession": answer["accession"],
            "cik": by_accession[answer["accession"]]["cik"],
            "month": by_accession[answer["accession"]]["filed"][:7],
            "label": answer["label"],
            "use": FOR_TEST,
        }
        for answer in answers
        if is_row(answer) and answer["accession"] not in already
    ]
    # Sorted before the draw, so the same files always give the same filings
    drawn = random.Random(SEED).sample(
        sorted(row["accession"] for row in rows), FOR_INSTRUCTIONS_COUNT
    )
    for row in rows:
        if row["accession"] in drawn:
            row["use"] = FOR_INSTRUCTIONS
    return rows


def set_rows(
    december_answers: list[dict],
    filings: list[dict],
    measurement_answers: list[dict],
    labelled_set: list[dict],
) -> list[dict]:
    december = december_rows(december_answers, filings)
    measurement = measurement_rows(
        measurement_answers, labelled_set, {row["accession"] for row in december}
    )
    return sorted(december + measurement, key=lambda row: row["accession"])


def main() -> int:
    try:
        store = open_store()
        rows = set_rows(
            store.rows("answers"),
            store.rows("filings"),
            read_rows(EXTRACTION_DATA_FOLDER / MEASUREMENT_SET_NAME),
            read_rows(LABELLED_SET_PATH),
        )
    except StoreError as problem:
        print(f"{problem}. Nothing was written.", file=sys.stderr)
        return 1
    write_rows(rows, SETS_PATH, SET_COLUMNS)
    test = sum(row["use"] == FOR_TEST for row in rows)
    print(
        f"{len(rows)} filings: {len(rows) - test} for the instructions, "
        f"{test} for the test. Written to {SETS_PATH.name}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
