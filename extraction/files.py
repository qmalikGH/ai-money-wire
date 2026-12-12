"""Where the extraction keeps its files, and the models with their prices (spec 004).

Everything it stores stays in extraction/data:

- answers-measurement-set.csv: the answers for the measurement set, one row
  per filing and model
- answers-YYYY-MM.csv: the answers for the filings of the Collector, one
  file per month
- runs.csv: the run log, one row per run
- requests-YYYY-MM.csv: the request log, one row per request to the SEC,
  one file per month since spec 008
- name-checks.csv: one row per quote that was checked for names (spec 008)
- pending-MODEL-FILINGS.json: a batch that was sent and not answered yet.
  The next run reads its answers and deletes the file

The fetched filings go to extraction/cache, which git ignores. So do the
answers of the trial, which spec 004 does not keep.
"""

import csv
import hashlib
from pathlib import Path

from collector.files import (
    append_row,
    read_rows,
    request_log_path,
    request_log_rows,
    write_rows,
)
from source_check.sec_client import SecClient

FOLDER = Path(__file__).parent
DATA_FOLDER = FOLDER / "data"
CACHE_FOLDER = FOLDER / "cache"
INSTRUCTIONS_PATH = FOLDER / "instructions.md"
PRICES_PATH = FOLDER.parent / "source_check" / "data" / "prices.csv"

RUN_LOG_NAME = "runs.csv"
# Spec 008: once a month has cost this many dollars, the daily run sends
# nothing more to the model
MONTHLY_BUDGET = 15
NAME_CHECK_LOG_NAME = "name-checks.csv"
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

__all__ = ["append_row", "read_rows", "request_log_rows", "write_rows"]


def sec_client(program: str, contact_string: str) -> SecClient:
    """A client that logs to the extraction's request log and caches in its cache."""
    return SecClient(
        program,
        contact_string,
        log_path=request_log_path(DATA_FOLDER),
        cache_folder=CACHE_FOLDER,
    )


def answers_path(
    filings: str, data_folder: Path = DATA_FOLDER, cache_folder: Path = CACHE_FOLDER
) -> Path:
    """The file that holds the answers for "measurement-set", "trial" or a filing day."""
    if filings == "measurement-set":
        return Path(data_folder) / MEASUREMENT_SET_NAME
    if filings == "trial":
        return Path(cache_folder) / TRIAL_NAME
    return Path(data_folder) / f"answers-{filings[:7]}.csv"


def run_month(run: str) -> str:
    """The month a run started in. "answer-20261206T184622Z" gives "2026-12"."""
    stamp = run.rsplit("-", 1)[-1]
    return f"{stamp[:4]}-{stamp[4:6]}"


def spent_in_month(month: str, data_folder: Path = DATA_FOLDER) -> float:
    """Dollars the runs of a month cost: the answers and the checks for names."""
    rows = read_rows(Path(data_folder) / RUN_LOG_NAME)
    rows += read_rows(Path(data_folder) / NAME_CHECK_LOG_NAME)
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
