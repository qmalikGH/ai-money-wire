"""Where the programs of package 002 keep their files, and how they read and write them.

Everything this package writes stays in labelled_set/. The request log is its
own, data/requests.csv, so the log of package 001 is not changed. The fetched
filings go to labelled_set/cache, which git ignores.
"""

import csv
from pathlib import Path

from source_check.sec_client import SecClient

FOLDER = Path(__file__).parent
DATA_FOLDER = FOLDER / "data"
CACHE_FOLDER = FOLDER / "cache"
TEXT_FOLDER = CACHE_FOLDER / "text"

LOG_PATH = DATA_FOLDER / "requests.csv"
SOURCE_PATH = DATA_FOLDER / "source.csv"
SET_PATH = DATA_FOLDER / "labelled_set.csv"
CUT_PATH = DATA_FOLDER / "cut.csv"
Q_LIST_PATH = DATA_FOLDER / "q_list.csv"
LABELS_CLAUDE_PATH = DATA_FOLDER / "labels_claude.csv"
LABELS_Q_PATH = DATA_FOLDER / "labels_q.csv"

# The files of package 001 that this package reads
COVERAGE_PATH = Path("source_check") / "data" / "coverage.csv"
COVERAGE_SEARCHED_PATH = Path("source_check") / "data" / "coverage_searched.csv"
LABELLING_SET_001_PATH = Path("source_check") / "data" / "labelling_set.csv"


def sec_client(program: str, contact_string: str) -> SecClient:
    """A client that logs to this package's request log and caches in its cache."""
    return SecClient(
        program, contact_string, log_path=LOG_PATH, cache_folder=CACHE_FOLDER
    )


def read_rows(path: Path) -> list[dict]:
    with Path(path).open(newline="") as file:
        return list(csv.DictReader(file))


def write_rows(rows: list[dict], path: Path, columns: list[str]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
