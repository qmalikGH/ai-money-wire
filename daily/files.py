"""Where the daily run keeps its log, and what a row of it holds (spec 008).

daily/data/runs.csv has one row per run of the chain, also for a run that
failed or found nothing new.
"""

from pathlib import Path

FOLDER = Path(__file__).parent
DATA_FOLDER = FOLDER / "data"
RUN_LOG_PATH = DATA_FOLDER / "runs.csv"

RUN_COLUMNS = [
    # The time the run started, for example "daily-20261214T072301Z"
    "run",
    # "schedule" or "hand"
    "started_by",
    # The first and the last day the run looked at
    "first_day",
    "last_day",
    # Filings newly fetched, answers newly stored, and of the new answers the
    # "yes" and "borderline" with a quote: the new rows of the page
    "fetched",
    "answered",
    "new_rows",
    # Filings not fetched and answers that failed in this run
    "failed",
    "sec_requests",
    # Dollars for the answers and the checks for names of this run
    "cost",
    # How the run ended, one of the values below
    "outcome",
    "note",
]

BY_SCHEDULE = "schedule"
BY_HAND = "hand"

# How a run can end
PUBLISHED = "published"
NOTHING_NEW = "nothing new"
WAITING = "waiting"
FAILED_CHECK = "failed check"
STOPPED_BUDGET = "stopped: budget"
STOPPED_AFTER_FAILED_CHECK = "stopped: a check failed before"
FAILED = "failed"
