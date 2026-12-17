"""Corrections of stored fields that were checked against their filing (spec 019).

The fields of a filing are written by the model and stored in the table
"fields". Where a check of the quote shows that a value is wrong, the table stays
as it is, and page/corrections.csv says which value the pages show instead, and
why. Every program that builds or checks a page reads the fields through
corrected(), so the pages and their checks see the same values.
"""

import csv
from pathlib import Path

CORRECTIONS = Path(__file__).parent / "corrections.csv"


def read_corrections(path: Path = CORRECTIONS) -> list[dict[str, str]]:
    """Each correction: accession, field, value and reason."""
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def corrected(rows: list[dict], path: Path = CORRECTIONS) -> list[dict]:
    """The rows of the table "fields" with every correction applied.

    A correction of a filing or a field that is not stored changes nothing.
    """
    changes: dict[str, dict[str, str]] = {}
    for row in read_corrections(path):
        changes.setdefault(row["accession"], {})[row["field"]] = row["value"]
    return [{**row, **changes.get(row["accession"], {})} for row in rows]
