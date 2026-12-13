"""Where the Collector keeps its files, and how it reads and writes them.

Everything it stores stays in collector/data:

- filings-YYYY-MM.csv: one file per month, one row per filing
- runs.csv: the run log, one row per run
- listed-days.csv: each day the Collector listed, with the forms it listed
  (spec 011)
- requests-YYYY-MM.csv: the request log, one row per request to the SEC,
  one file per month since spec 008

The fetched filings go to collector/cache, which git ignores (spec 003,
"What happens to the full text of the filings").
"""

import csv
import json
from datetime import UTC, datetime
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
LISTED_DAYS_NAME = "listed-days.csv"
LISTED_DAYS_COLUMNS = ["day", "forms"]


def sec_client(program: str, contact_string: str) -> SecClient:
    """A client that logs to the Collector's request log and caches in its cache."""
    return SecClient(
        program,
        contact_string,
        log_path=request_log_path(DATA_FOLDER),
        cache_folder=CACHE_FOLDER,
    )


def request_log_path(data_folder: Path, now: datetime | None = None) -> Path:
    """The request log of the month that is running, for example requests-2026-12.csv."""
    now = now or datetime.now(UTC)
    return Path(data_folder) / f"requests-{now:%Y-%m}.csv"


def request_log_rows(data_folder: Path) -> list[dict]:
    """Every row of the request logs of a data folder, the oldest month first."""
    rows = []
    for path in sorted(Path(data_folder).glob("requests-*.csv")):
        rows += read_rows(path)
    return rows


def month_path(day: str, data_folder: Path = DATA_FOLDER) -> Path:
    """The file of the month a day belongs to, for example filings-2026-12.csv."""
    return Path(data_folder) / f"filings-{day[:7]}.csv"


def listed_forms(day: str, data_folder: Path = DATA_FOLDER) -> str:
    """The forms the day was last listed with, for example "8-K 8-K/A 6-K", or ""."""
    rows = read_rows(Path(data_folder) / LISTED_DAYS_NAME)
    return next((row["forms"] for row in rows if row["day"] == day), "")


def note_listed(day: str, data_folder: Path = DATA_FOLDER) -> None:
    """Notes that the day was listed with the forms the Collector lists now."""
    path = Path(data_folder) / LISTED_DAYS_NAME
    rows = [row for row in read_rows(path) if row["day"] != day]
    rows.append({"day": day, "forms": " ".join(FORMS)})
    write_rows(sorted(rows, key=lambda row: row["day"]), path, LISTED_DAYS_COLUMNS)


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
