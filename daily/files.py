"""What a row of the daily run's log holds, and how a run can end (spec 008).

The table daily_runs (spec 014) has one row per run of the chain, also for a
run that failed or found nothing new. Only a run that ended as "busy" has no
row: it changed nothing.
"""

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
    # Deals that are new, and deals that got a new filing, in this run (spec
    # 012). Empty in the rows of runs before spec 012
    "new_deals",
    "joined_deals",
    # Filings not fetched and answers that failed in this run
    "failed",
    "sec_requests",
    # Dollars for the answers and the checks for names of this run
    "cost",
    # Of these, the dollars for the labels and the fields of the filings of
    # each form, each with its amendment (spec 011). The checks for names are
    # not split. Empty in the rows of runs before spec 011
    "cost_8k",
    "cost_6k",
    "cost_10q",
    # How the run ended, one of the values below
    "outcome",
    "note",
]

BY_SCHEDULE = "schedule"
BY_HAND = "hand"

# How a run can end.
# It stored new filings or answers, and the tests and check programs passed
PUBLISHED = "published"
# It found nothing to fetch and nothing to ask
NOTHING_NEW = "nothing new"
# It found nothing new, and the newest filing day it knows is more than five
# days old (spec 009). The run shows as failed on GitHub, so that someone looks
NO_FILING_DAY = "no filing day"
# A batch it sent, or an earlier run sent, has not ended. The next run reads it
WAITING = "waiting"
# The month has cost its budget, so nothing more was sent to the model
STOPPED_BUDGET = "stopped: budget"
# The tests or a check program failed on what it wrote. Only its logs are kept
FAILED_CHECK = "failed check"
# The program met an error it does not handle. Only its logs are kept
BROKE_OFF = "broke off"
# An earlier run failed a check or broke off, and the schedule started this
# one. It did nothing. A run started by hand works again
RESTING = "resting"
# Another program held the lock of the database. The run changed nothing and
# added no row to the log (spec 014, criterion 9)
BUSY = "busy"

# The outcomes of a run whose files passed the tests and the check programs
PASSED = (PUBLISHED, NOTHING_NEW, NO_FILING_DAY, WAITING, STOPPED_BUDGET)
# After a run that ended like this, the runs of the schedule rest
STOPS_THE_SCHEDULE = (FAILED_CHECK, BROKE_OFF, RESTING)
