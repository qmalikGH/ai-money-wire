"""Where the extraction keeps its data, and the models with their prices (spec 004).

Since spec 014 it stores in the database (database/store.py):

- the table answers: the answers for the filings of the Collector
- the table answer_runs: the run log, one row per run
- the table name_checks: one row per quote that was checked for names
  (spec 008)
- the table pending_batches: a batch that was sent and not answered yet.
  The next run reads its answers and deletes the row
- the table sec_requests: one row per request to the SEC

The answers for the measurement set stay in the file
extraction/data/answers-measurement-set.csv, one row per filing and model.
The fetched filings go to extraction/cache, which git ignores. So do the
answers of the trial, which spec 004 does not keep.
"""

import csv
import hashlib
from pathlib import Path

from collector.files import append_row, read_rows, write_rows
from source_check.sec_client import SecClient

FOLDER = Path(__file__).parent
DATA_FOLDER = FOLDER / "data"
CACHE_FOLDER = FOLDER / "cache"
INSTRUCTIONS_PATH = FOLDER / "instructions.md"
PRICES_PATH = FOLDER.parent / "source_check" / "data" / "prices.csv"

# Spec 008: once a month has cost this many dollars, the daily run sends
# nothing more to the model. Spec 021 raised it from 15 to 20
MONTHLY_BUDGET = 20
# How the note of a run starts that read a batch an earlier run had sent
PICKED_UP = "picked up batch"
MEASUREMENT_SET_NAME = "answers-measurement-set.csv"
TRIAL_NAME = "answers-trial.csv"

ANSWER_COLUMNS = [
    "accession",
    # The short name of the model, for example "haiku"
    "model",
    # The checksum of the instructions the answer was given with
    "instructions",
    # "answered" or "failed"
    "status",
    # Why an answer failed. Empty for an answer
    "reason",
    # "yes", "borderline" or "no". Empty for a failed answer
    "label",
    "quote",
    # The file name of the document the quote comes from
    "document",
    # "found", "not found", "names a person" or "too long". The quote of the
    # last two is not stored. Empty for "no"
    "quote_check",
    # Tokens as the service reports them, also for a failed answer
    "tokens_in",
    "tokens_out",
]
RUN_COLUMNS = [
    "run",
    # "measurement-set", "trial" or a filing day
    "filings",
    "model",
    "listed",
    "answered",
    "failed",
    "sec_requests",
    "tokens_in",
    "tokens_out",
    # Dollars for the run's answers, at the prices of the Batch API
    "cost",
    "note",
]

# The models of spec 004: short name, model ID, and the name in prices.csv
MODELS = {
    "haiku": ("claude-haiku-5-5", "Claude Haiku 5.5"),
    "sonnet": ("claude-sonnet-5-5", "Claude Sonnet 5.5"),
    "opus": ("claude-opus-5-5", "Claude Opus 5.5"),
}

__all__ = ["append_row", "read_rows", "write_rows"]


def sec_client(program: str, contact_string: str, store) -> SecClient:
    """A client that logs into the store's table sec_requests and caches in the extraction's cache."""
    return SecClient(program, contact_string, cache_folder=CACHE_FOLDER, store=store)


def answers_path(
    filings: str, data_folder: Path = DATA_FOLDER, cache_folder: Path = CACHE_FOLDER
) -> Path:
    """The file that holds the answers for "measurement-set" or "trial".

    The answers for a filing day are in the table answers.
    """
    if filings == "measurement-set":
        return Path(data_folder) / MEASUREMENT_SET_NAME
    return Path(cache_folder) / TRIAL_NAME


def run_month(run: str) -> str:
    """The month a run started in. "answer-20261206T184622Z" gives "2026-12"."""
    stamp = run.rsplit("-", 1)[-1]
    return f"{stamp[:4]}-{stamp[4:6]}"


def paid_runs(runs: list[dict]) -> list[dict]:
    """The rows of the run log without those that read a batch again.

    A run that is put back leaves the note of its batch, and the next run reads
    the same answers again. They are paid for once, but each reading writes a
    row with their cost. A repeat has the note PICKED_UP and the same model,
    filings and tokens as an earlier row. A batch that is picked up for the
    first time has no such row, and counts (spec 023).
    """
    paid, read = [], set()
    for row in sorted(runs, key=lambda row: row["run"].rsplit("-", 1)[-1]):
        columns = ("model", "filings", "tokens_in", "tokens_out")
        batch = tuple(str(row[column]) for column in columns)
        if not (batch in read and row["note"].startswith(PICKED_UP)):
            paid.append(row)
        read.add(batch)
    return paid


def spent_in_month(month: str, store) -> float:
    """Dollars the runs of a month cost: the answers and the checks for names.
    A batch that was read again counts once."""
    rows = paid_runs(store.rows("answer_runs")) + store.rows("name_checks")
    return sum(float(row["cost"]) for row in rows if run_month(row["run"]) == month)


def checksum(text: str) -> str:
    """A short fingerprint of a text. If one character changes, it changes."""
    return hashlib.sha256(text.encode()).hexdigest()[:16]


# The prices


def read_prices(path: Path = PRICES_PATH) -> dict[str, dict]:
    with Path(path).open(newline="") as file:
        return {row["model"]: row for row in csv.DictReader(file)}


def answer_cost(
    model: str, tokens_in: int, tokens_out: int, batch: bool = True, prices=None
) -> float:
    """Dollars for one answer. A long prompt can have a higher price (Claude Haiku 5.5).

    The Batch API charges half of the usual price.
    """
    price = (prices or read_prices())[MODELS[model][1]]
    long_above = price["long_prompt_above_tokens"]
    if long_above and tokens_in > int(long_above):
        per_in = float(price["input_usd_per_million_tokens_long"])
        per_out = float(price["output_usd_per_million_tokens_long"])
    else:
        per_in = float(price["input_usd_per_million_tokens"])
        per_out = float(price["output_usd_per_million_tokens"])
    dollars = (tokens_in * per_in + tokens_out * per_out) / 1_000_000
    return dollars / 2 if batch else dollars
