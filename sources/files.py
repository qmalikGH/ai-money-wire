"""Where package 011 keeps its files (spec 011).

- data/requests.csv: the request log of the programs of this package that
  fetch on their own (T18 and the count of November 2026). The back-fill
  fetches through the Collector and logs in collector/data.
- data/t18.csv: for each quote of package 001 from a 10-Q, whether the filter
  kept it
- data/november.csv: the count of each form in November 2026, per filing day
- data/claude-labels.csv: Claude's labels of the new rows of the back-fill
- cache: the fetched files. Git ignores it, and it is deleted at the end of
  the package.
"""

from pathlib import Path

FOLDER = Path(__file__).parent
DATA_FOLDER = FOLDER / "data"
CACHE_FOLDER = FOLDER / "cache"

REQUESTS_PATH = DATA_FOLDER / "requests.csv"
T18_PATH = DATA_FOLDER / "t18.csv"
NOVEMBER_PATH = DATA_FOLDER / "november.csv"
CLAUDE_LABELS_PATH = DATA_FOLDER / "claude-labels.csv"

# The coverage of package 001, which names the 10-Qs of T18 and their quotes
COVERAGE_PATH = Path("source_check/data/coverage.csv")

# Spec 011, criterion 10: at most 4,000 requests to the SEC in this package,
# the back-fill included.
MAX_SEC_REQUESTS = 4_000
# The seed of the draw of 20 answers "no" with an AI word (spec 011)
SEED = 20261214
