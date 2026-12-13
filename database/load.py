"""Writes the rows of the 19 files into the tables, once (spec 014, In scope 3).

Usage:
    python -m database.load            into the database
    python -m database.load data       into a folder of CSV files, here data/

The files are those of the table "The tables, and the files they replace" in
the spec, named in database/tables.py, and the notes of batches that wait,
extraction/data/pending-MODEL-FILINGS.json. The rows of the four request logs
go into one table, sorted by the time they were sent.

The load writes only into empty tables: it stops before it writes anything if
one holds a row. It sends no request to the SEC and asks no model.
"""

import csv
import json
import sys
from pathlib import Path

from database.store import FolderStore, StoreError, open_store
from database.tables import TABLES, text_row

ROOT = Path(__file__).parent.parent
PENDING_FOLDER = Path("extraction") / "data"


def file_rows(root: Path = ROOT) -> dict[str, list[dict[str, str]]]:
    """The rows of every table, as the files at the root hold them."""
    found = {}
    for spec in TABLES:
        rows = []
        for name in spec.files:
            with (Path(root) / name).open(newline="", encoding="utf-8") as file:
                rows += [text_row(spec, row) for row in csv.DictReader(file)]
        if spec.name == "sec_requests":
            # Stable: rows sent in the same millisecond keep the order of their logs
            rows.sort(key=lambda row: row["sent_at"])
        found[spec.name] = rows
    found["pending_batches"] = pending_rows(Path(root) / PENDING_FOLDER)
    return found


def pending_rows(folder: Path) -> list[dict[str, str]]:
    """One row per note of a batch that waits, from its file name and its text."""
    spec = next(spec for spec in TABLES if spec.name == "pending_batches")
    rows = []
    for path in sorted(Path(folder).glob("pending-*.json")):
        _, model, filings = path.stem.split("-", 2)
        note = json.loads(path.read_text())
        rows.append(text_row(spec, {"model": model, "filings": filings, "note": note}))
    return rows


def load(store, rows: dict[str, list[dict[str, str]]]) -> dict[str, int]:
    """Writes the rows into the tables of the store. Returns the rows per table."""
    held = [spec.name for spec in TABLES if store.rows(spec.name)]
    if held:
        raise StoreError("the load writes only into empty tables: " + ", ".join(held))
    for spec in TABLES:
        if spec.is_log:
            store.add(spec.name, rows.get(spec.name, []))
    store.replace(
        {spec.name: rows.get(spec.name, []) for spec in TABLES if not spec.is_log}
    )
    return {spec.name: len(rows.get(spec.name, [])) for spec in TABLES}


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1:
        print("Usage: python -m database.load [FOLDER]", file=sys.stderr)
        return 2
    try:
        store = FolderStore(ROOT / args[0]) if args else open_store()
        counts = load(store, file_rows())
    except (StoreError, OSError) as problem:
        print(f"Nothing loaded: {problem}", file=sys.stderr)
        return 1
    for name, count in counts.items():
        print(f"{name}: {count} rows")
    print(f"{sum(counts.values())} rows loaded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
