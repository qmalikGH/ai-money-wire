"""Where the fields of spec 009 keep their data.

The data the daily run reads and writes are in the database (spec 014):

- the table fields: the fields of the rows of the page, one row per filing
- the table field_runs: the run log, one row per run that asked a model for
  fields
- the table field_name_checks: one row per quote and per name that was
  checked for the name of a person. It holds no quote and no name
- the table sec_requests: the request log, one row per request to the SEC

The files of the measurement stay in fields/data:

- sets.csv: the 85 filings whose fields the reference records, and for each
  whether it is for writing the instructions or for the test
- reference.csv: the fields of these filings as Claude recorded them by
  hand, before a model was asked
- answers-sets.csv: the fields a model gave for the filings of the sets, one
  row per filing and model. The measurement of T13 and T14 reads it
- pending-MODEL-USE.json: a batch of the measurement that was sent and not
  answered yet

The fetched filings go to fields/cache, which git ignores.
"""

from pathlib import Path

from extraction.files import run_month
from source_check.sec_client import SecClient

FOLDER = Path(__file__).parent
DATA_FOLDER = FOLDER / "data"
CACHE_FOLDER = FOLDER / "cache"

SETS_PATH = DATA_FOLDER / "sets.csv"
REFERENCE_PATH = DATA_FOLDER / "reference.csv"
INSTRUCTIONS_PATH = FOLDER / "instructions.md"
# The instructions of the check for a person in the name of the other party
PARTY_CHECK_PATH = FOLDER / "name_check.md"

SETS_ANSWERS_NAME = "answers-sets.csv"
# What the run log says in "filings" for a run that asked for the rows of the page
PAGE_RUN = "page"

# The model that answers the fields of the rows of the page: the short name
# of extraction.files.MODELS. Chosen by the measurement of T13 and T14 on
# 2026-12-13: the cheapest model that passed both with all five fields
# (docs/fields-numbers.md, "The model for the fields").
MODEL = "sonnet"

# The seed of every draw of this package (spec 009, "Other decisions")
SEED = 20261213

SET_COLUMNS = [
    "accession",
    "cik",
    # The month the filing was filed in, for example "2026-11"
    "month",
    # The label the model gave in the first request: "yes" or "borderline"
    "label",
    # "instructions": Claude may look at it while writing the instructions.
    # "test": the accuracy is counted on it
    "use",
]

# One row per filing. What each column may hold is in docs/fields.md and in
# fields/values.py.
REFERENCE_COLUMNS = [
    "accession",
    # The name of the other party. More than one spelling is divided by " | "
    "other_party",
    "other_party_quote",
    "other_party_document",
    "who_pays",
    "who_pays_quote",
    "who_pays_document",
    "kind",
    "kind_quote",
    "kind_document",
    # "exact", "up to" or "none"
    "amount_stated",
    # The number in full, and its unit: "USD", another currency, or "MW"
    "amount",
    "amount_unit",
    "amount_quote",
    "amount_document",
    "status",
    "status_quote",
    "status_document",
    # "yes" if the filing reports at least one more agreement
    "further_agreements",
    # One sentence on which agreement was recorded and why. No name of a person
    "note",
]

FOR_INSTRUCTIONS = "instructions"
FOR_TEST = "test"


def sec_client(program: str, contact_string: str, store) -> SecClient:
    """A client that logs into the store's table sec_requests and caches in this package's cache."""
    return SecClient(program, contact_string, cache_folder=CACHE_FOLDER, store=store)


# What a model answered for one filing, after the checks. The value of a
# field is stored only if its check says "found", or if the value needs no
# quote. Otherwise the cells of the field are empty and the check says why.
ANSWER_COLUMNS = [
    "accession",
    # The short name of the model, for example "haiku"
    "model",
    # The checksum of the instructions the answer was given with
    "instructions",
    # "answered" or "failed". Not the status of the agreement, which is the
    # field "status" below
    "state",
    # Why an answer failed. "read in part" for an answer to the beginning of
    # a filing that is too long for the model
    "reason",
    "other_party",
    "other_party_quote",
    "other_party_document",
    # "found", "not found", "too long", "no quote", "names a person" or "not
    # in the fixed form". Empty for a value that needs no quote
    "other_party_check",
    "who_pays",
    "who_pays_quote",
    "who_pays_document",
    "who_pays_check",
    "kind",
    "kind_quote",
    "kind_document",
    "kind_check",
    "amount_stated",
    "amount",
    "amount_unit",
    "amount_quote",
    "amount_document",
    "amount_check",
    "status",
    "status_quote",
    "status_document",
    "status_check",
    "further_agreements",
    # Tokens as the service reports them, also for a failed answer
    "tokens_in",
    "tokens_out",
]


def spent_in_month(month: str, store) -> float:
    """Dollars the fields of the rows of the page cost in a month.

    The requests for the fields and the checks for names. The measurement
    on the sets and the second reading are not counted: they had a budget
    of their own (spec 009, "Other decisions").
    """
    runs = store.rows("field_runs")
    rows = [row for row in runs if row["filings"] == PAGE_RUN]
    rows += store.rows("field_name_checks")
    return sum(float(row["cost"]) for row in rows if run_month(row["run"]) == month)
