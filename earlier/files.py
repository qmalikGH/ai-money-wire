"""The files of package 010, "Earlier deals from public lists".

In earlier/data/:

- sources.csv: one row per list that was read, with its address, when it was
  read, its size and checksum, its licence and where the licence is stated
- ledger.csv: the copy of the AI Compute Deal Ledger, with attribution
- tracker.csv: the copy of the deals of the AI data center buildout and
  funding tracker, with attribution
- merges.csv: the rows of the two lists that are the same deal, decided by
  Claude by hand, each with a reason
- sample.csv: the 20 deals drawn for the check, written by earlier.sample
- sample-checks.csv: Claude's check of each deal of the sample against a
  filing at the SEC, written by earlier.write_checks
- quote-checks.csv: for each quote of the check, the checksum of its filing
  and whether the quote stands in it word for word, written by earlier.quotes
- names-read.csv: every value of the columns provider, buyer and financiers
  of the earlier deals, as Claude read it on 2026-12-13, and what it names:
  companies or a description, never a person
- requests.csv: the log of every request to the SEC

The earlier deals, one row per deal, are in the table earlier_deals of the
database, written by earlier.merge (spec 014). Until then they were
earlier/data/deals.csv.

The cache, earlier/cache, holds the fetched filings. Git ignores it, and it is
deleted when the package is done.
"""

from pathlib import Path

PACKAGE_FOLDER = Path(__file__).parent
DATA_FOLDER = PACKAGE_FOLDER / "data"
CACHE_FOLDER = PACKAGE_FOLDER / "cache"

SOURCES_PATH = DATA_FOLDER / "sources.csv"
LEDGER_PATH = DATA_FOLDER / "ledger.csv"
TRACKER_PATH = DATA_FOLDER / "tracker.csv"
MERGES_PATH = DATA_FOLDER / "merges.csv"
SAMPLE_PATH = DATA_FOLDER / "sample.csv"
CHECKS_PATH = DATA_FOLDER / "sample-checks.csv"
QUOTES_PATH = DATA_FOLDER / "quote-checks.csv"
REQUESTS_PATH = DATA_FOLDER / "requests.csv"
NAMES_PATH = DATA_FOLDER / "names-read.csv"

SPEC = Path("specs/010-earlier-deals-from-public-lists.md")
NUMBERS_PATH = Path("docs/earlier-numbers.md")

# A deal counts as earlier when it was announced before the page starts
PAGE_STARTS = "2026-12-01"

# The lists that joined: their name, who keeps them, their page and licence
LICENCE_ADDRESS = "https://creativecommons.org/licenses/by/4.0/"
LISTS = {
    "ledger": {
        "name": "AI Compute Deal Ledger",
        "keeper": "Regards of Wallstreet",
        "page": "https://www.regardsofwallstreet.com/data/ai-deals",
    },
    "tracker": {
        "name": "AI data center buildout and funding tracker",
        "keeper": "Carbon Neutral Data Center",
        "page": "https://carbonneutraldatacenter.com/tracker",
    },
}

# Spec 010, "Other decisions"
SEED = 20261213
SAMPLE_SIZE = 20
MAX_SEC_REQUESTS = 100
