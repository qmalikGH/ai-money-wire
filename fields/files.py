"""Where the fields of spec 009 keep their files.

Everything stored stays in fields/data:

- sets.csv: the 85 filings whose fields the reference records, and for each
  whether it is for writing the instructions or for the test
- reference.csv: the fields of these filings as Claude recorded them by
  hand, before a model was asked
- requests.csv: the request log, one row per request to the SEC

The fetched filings go to fields/cache, which git ignores.
"""

from pathlib import Path

from source_check.sec_client import SecClient

FOLDER = Path(__file__).parent
DATA_FOLDER = FOLDER / "data"
CACHE_FOLDER = FOLDER / "cache"

SETS_PATH = DATA_FOLDER / "sets.csv"
REFERENCE_PATH = DATA_FOLDER / "reference.csv"
REQUEST_LOG_PATH = DATA_FOLDER / "requests.csv"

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


def sec_client(program: str, contact_string: str) -> SecClient:
    """A client that logs to this package's request log and caches in its cache."""
    return SecClient(
        program,
        contact_string,
        log_path=REQUEST_LOG_PATH,
        cache_folder=CACHE_FOLDER,
    )
