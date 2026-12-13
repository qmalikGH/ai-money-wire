"""The data of package 012, "Deals and company names".

In the database (spec 014):

- the table companies: one row per name as a filing, the SEC's index or a
  public list writes it, with the key of its company and the name the page
  shows. A program adds a row for every new name. Claude puts a name under
  its group by hand, and such a row says "Claude" in the column "by"
- the table earlier_names: for each value of the columns provider, buyer and
  financiers of the earlier deals (the table earlier_deals), the names of
  companies it holds, read by Claude, or "unnamed" where it names none
- the table deals: one row per deal, written by deals.group
- the table deal_filings: which filing belongs to which deal, written by
  deals.group
- the table sec_requests: the log of every request to the SEC

The cache, deals/cache, holds the SEC's list of companies with a ticker. Git
ignores it, and it is deleted when the package is done.
"""

from pathlib import Path

from source_check.sec_client import SecClient

PACKAGE_FOLDER = Path(__file__).parent
DATA_FOLDER = PACKAGE_FOLDER / "data"
CACHE_FOLDER = PACKAGE_FOLDER / "cache"

SPEC = Path("specs/012-deals-and-company-names.md")
RESULTS_PATH = Path("docs/deals.md")

COMPANY_COLUMNS = ["name", "key", "shown", "by"]
EARLIER_NAME_COLUMNS = ["value", "names"]
DEAL_COLUMNS = ["deal", "companies", "filings", "first_day", "last_day"]
DEAL_FILING_COLUMNS = ["deal", "accession", "day", "filer", "other_party"]

# Where a key comes from, in the column "by" of the table companies
BY_INDEX = "daily index"
BY_SEC_LIST = "SEC list"
BY_NAME = "name"
BY_CLAUDE = "Claude"

# The SEC's list of companies with a ticker: one file, fetched at most once a run
SEC_LIST_ADDRESS = "https://www.sec.gov/files/company_tickers.json"
# Requests to the SEC the package may send (spec 012, criterion 8)
MAX_SEC_REQUESTS = 20

# When two rows are one deal (spec 012, "When two rows are the same deal")
AMOUNT_TOLERANCE = 0.01
MAX_DAYS_APART = 120

# What the table earlier_names says for a value that names no company
UNNAMED = "unnamed"


def sec_client(program: str, contact_string: str, store) -> SecClient:
    """A client that logs into the store's table sec_requests and caches in this package's cache."""
    return SecClient(program, contact_string, cache_folder=CACHE_FOLDER, store=store)
