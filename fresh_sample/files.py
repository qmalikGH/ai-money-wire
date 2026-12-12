"""Where the fresh sample of spec 007 keeps its files.

Everything it stores stays in fresh_sample/data:

- draw.csv: one row that says what was drawn from: the seed, the model, the
  checksum of its instructions, and how many answers "no" there were
- cut.csv: every filing the draw looked at, in the order it looked: whether
  the text holds an AI word, and the documents of the cut
- sample.csv: the 40 filings of the sample, in the mixed order of Q's list
- labels_q.csv: Q's labels
- requests.csv: the request log, one row per request to the SEC

The list Q labels from is docs/fresh-sample-list.md. The fetched filings go to
fresh_sample/cache, which git ignores.
"""

from pathlib import Path

from collector.files import append_row, read_rows, write_rows
from source_check.sec_client import SecClient

FOLDER = Path(__file__).parent
DATA_FOLDER = FOLDER / "data"
CACHE_FOLDER = FOLDER / "cache"

DRAW_PATH = DATA_FOLDER / "draw.csv"
CUT_PATH = DATA_FOLDER / "cut.csv"
SAMPLE_PATH = DATA_FOLDER / "sample.csv"
LABELS_Q_PATH = DATA_FOLDER / "labels_q.csv"
REQUEST_LOG_PATH = DATA_FOLDER / "requests.csv"
LIST_PATH = FOLDER.parent / "docs" / "fresh-sample-list.md"

# The draw may send this many requests to the SEC (spec 007, criterion 11)
MAX_REQUESTS = 150

DRAW_COLUMNS = ["seed", "model", "instructions", "answers_no", "answers_no_sha256"]
CUT_COLUMNS = [
    "accession",
    # "yes" if the text of the cut holds an AI word of package 002
    "ai_word",
    # The documents of the cut, as "type=file name", with a space between two
    "documents",
]
SAMPLE_COLUMNS = [
    # The number of the filing in Q's list, 1 to 40
    "position",
    "accession",
    "cik",
    "day",
    "company",
    "form",
    # "row", "no with AI word" or "no without AI word"
    "group",
]
# The groups of the sample, as the column "group" names them
# The filing days the sample of spec 007 was drawn from
SAMPLE_DAYS = ("2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04")

ROW = "row"
NO_WITH = "no with AI word"
NO_WITHOUT = "no without AI word"

LABEL_COLUMNS = [
    "position",
    "accession",
    # Q's label before he knew the model's answer
    "label",
    # Q's label after the second look. Empty until then, and where both agree
    "second_look",
]

__all__ = ["append_row", "read_rows", "write_rows"]


def sec_client(program: str, contact_string: str) -> SecClient:
    """A client that logs to this package's request log and caches in its cache."""
    return SecClient(
        program,
        contact_string,
        log_path=REQUEST_LOG_PATH,
        cache_folder=CACHE_FOLDER,
        max_requests=MAX_REQUESTS,
    )
