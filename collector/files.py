"""What the Collector stores, and the helpers for CSV files.

Since spec 014 the Collector stores in the database (database/store.py):

- the table filings: one row per filing
- the table collector_runs: the run log, one row per run
- the table listed_days: each day the Collector listed, with the forms it
  listed (spec 011)
- the table sec_requests: one row per request to the SEC, of every program
  that works with the database

The fetched filings go to collector/cache, which git ignores (spec 003,
"What happens to the full text of the filings"). read_rows, write_rows and
append_row read and write the CSV files that stay files: the closed
measurements of packages 001 to 013.
"""

import csv
import json
from pathlib import Path

from source_check.sec_client import SecClient
from source_check.text import Document

FOLDER = Path(__file__).parent
DATA_FOLDER = FOLDER / "data"
CACHE_FOLDER = FOLDER / "cache"

RUN_LOG_NAME = "runs.csv"

FILING_COLUMNS = [
    "day",
    "accession",
    "form",
    "cik",
    "company",
    # "fetched", "failed", or for a 10-Q "nothing kept": the filter of spec 011
    # kept no paragraph, so there is nothing to ask the model
    "status",
    # Why a filing failed. Empty for a fetched filing
    "reason",
    # The types of the documents in the cut, for example "8-K EX-99.1"
    "documents",
    # The characters of plain text in the cut
    "characters",
    # For a filing that goes through the filter of spec 011, the characters
    # before the filter: of a 10-Q its main document, of a long 6-K its cut.
    # Empty for the other filings
    "main_characters",
]
# The forms the Collector lists. The 6-K and the 10-Q since spec 011
FORMS = ("8-K", "8-K/A", "6-K", "6-K/A", "10-Q", "10-Q/A")
# The forms whose main document goes through the filter of spec 011
FILTERED_FORMS = ("10-Q", "10-Q/A")
# A 6-K whose cut is longer than the filter's limit goes through it too,
# decided by Q on 2026-12-13 (spec 011)
LONG_FORMS = ("6-K", "6-K/A")
# The status of a filtered filing of which the filter kept nothing. It is
# fetched for good and not fetched again (spec 011)
NOTHING_KEPT = "nothing kept"
NO_PARAGRAPH = "the filter kept no paragraph"

RUN_COLUMNS = ["run", "day", "listed", "fetched", "failed", "requests", "note"]


def sec_client(program: str, contact_string: str, store) -> SecClient:
    """A client that logs into the store's table sec_requests and caches in the Collector's cache."""
    return SecClient(program, contact_string, cache_folder=CACHE_FOLDER, store=store)


def filings_of_day(day: str, store) -> list[dict]:
    """The stored filings of one day."""
    return [row for row in store.rows("filings") if row["day"] == day]


def listed_forms(day: str, store) -> str:
    """The forms the day was last listed with, for example "8-K 8-K/A 6-K", or ""."""
    rows = store.rows("listed_days")
    return next((row["forms"] for row in rows if row["day"] == day), "")


def note_listed(day: str, store) -> None:
    """Notes that the day was listed with the forms the Collector lists now."""
    rows = [row for row in store.rows("listed_days") if row["day"] != day]
    rows.append({"day": day, "forms": " ".join(FORMS)})
    store.replace({"listed_days": rows})


def text_folder(cache_folder: Path) -> Path:
    """Where the plain text of each cut is kept, one file per filing."""
    return Path(cache_folder) / "text"


# The cut of a filing, with its documents apart. The Collector stores it, and
# the answer program reads it, so a filing is fetched once (spec 008).


def cut_path(cache_folder: Path, accession: str) -> Path:
    return Path(cache_folder) / "cuts" / f"{accession}.json"


def store_cut(cache_folder: Path, accession: str, docs: list[Document]) -> None:
    path = cut_path(cache_folder, accession)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([doc.__dict__ for doc in docs]))


def cached_cut(cache_folder: Path, accession: str) -> list[Document] | None:
    path = cut_path(cache_folder, accession)
    if not path.exists():
        return None
    return [Document(**doc) for doc in json.loads(path.read_text())]


def read_rows(path: Path) -> list[dict]:
    """The rows of a CSV file. A file that does not exist yet has none."""
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def write_rows(rows: list[dict], path: Path, columns: list[str]) -> None:
    """Write the whole file. A side file first, so a stopped run leaves no half file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    part_path = path.with_suffix(".part")
    with part_path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    part_path.replace(path)


def append_row(row: dict, path: Path, columns: list[str]) -> None:
    """Add one row at the end of a file, with the header if the file is new."""
    path = Path(path)
    is_new_file = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns, lineterminator="\n")
        if is_new_file:
            writer.writeheader()
        writer.writerow(row)
