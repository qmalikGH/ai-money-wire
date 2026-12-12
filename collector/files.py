"""Where the Collector keeps its files, and how it reads and writes them.

Everything it stores stays in collector/data:

- filings-YYYY-MM.csv: one file per month, one row per filing
- runs.csv: the run log, one row per run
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
    # "fetched" or "failed"
    "status",
    # Why a filing failed. Empty for a fetched filing
    "reason",
    # The types of the documents in the cut, for example "8-K EX-99.1"
    "documents",
    # The characters of plain text in the cut
    "characters",
]
RUN_COLUMNS = ["run", "day", "listed", "fetched", "failed", "requests", "note"]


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
