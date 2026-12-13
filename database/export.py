"""Writes every table into data/, one CSV file per table (spec 014, In scope 4).

Usage:
    python -m database.export

The copy keeps the data rule of CLAUDE.md, "Every number shown on the page
can be recomputed from files in this repository", serves as the backup the
free plan does not offer, and lets git keep the history of every row. Each
file is written as the programs wrote theirs: the columns of the table
without its "id", the rows in the order a program gets them. The daily run
writes it after each run and commits it with the page.
"""

import sys
from pathlib import Path

from database.store import FolderStore, StoreError, open_store
from database.tables import TABLES

COPY_FOLDER = Path(__file__).parent.parent / "data"


def export(store, folder: Path = COPY_FOLDER) -> dict[str, int]:
    """Writes the copy of every table. Returns the rows per table.

    Every table is read before the first file is written, so a database that
    fails halfway leaves the copy as it was.
    """
    tables = {spec.name: store.rows(spec.name) for spec in TABLES}
    copy = FolderStore(folder)
    for name, rows in tables.items():
        copy.write(name, rows)
    return {name: len(rows) for name, rows in tables.items()}


def main() -> int:
    try:
        counts = export(open_store())
    except StoreError as problem:
        print(f"No copy written: {problem}", file=sys.stderr)
        return 1
    print(f"{sum(counts.values())} rows of {len(counts)} tables written to data/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
