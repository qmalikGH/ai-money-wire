"""The probe: one request to each of the three SEC hosts, to see whether access works.

It ran on GitHub in package 001, from the workflow .github/workflows/sec-probe.yml,
which that package removed again: GitHub's schedule started no run, only a push
did (see docs/source-check.md, question 4). It can also run from a cloud session.
It prints one line per host with the status of the answer, and never the contact
string. The exit code is 0 if all three hosts answered with status 200, and 1
otherwise, so each run on GitHub was green or red.

Usage:
    python -m source_check.probe
"""

import sys
import tempfile
from urllib.parse import urlsplit

from source_check.sec_client import (
    ContactStringMissing,
    RunEnded,
    SecClient,
    read_contact_string,
)

# One small address per host, the same three in every run.
ADDRESSES = [
    # The list of the daily index files of the fourth quarter of 2026
    "https://www.sec.gov/Archives/edgar/daily-index/2026/QTR4/index.json",
    # The list of filings of one company, AMD, from the SEC's JSON service
    "https://data.sec.gov/submissions/CIK0000002488.json",
    # The full-text search: "artificial intelligence" in 8-K filings of one day
    (
        "https://efts.sec.gov/LATEST/search-index?q=%22artificial%20intelligence%22"
        "&forms=8-K&dateRange=custom&startdt=2026-11-02&enddt=2026-11-02"
    ),
]


def run_probe(client: SecClient) -> bool:
    """Sends the three requests. True if all three hosts answered with status 200."""
    all_answered_200 = True
    for address in ADDRESSES:
        host = urlsplit(address).hostname
        try:
            response = client.fetch(address)
        except RunEnded as reason:
            print(f"{host}: not asked. {reason}")
            all_answered_200 = False
            continue
        print(f"{host}: {'no answer' if response.status is None else response.status}")
        if response.status != 200:
            all_answered_200 = False
    return all_answered_200


def main() -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2

    # An empty cache that is deleted afterwards, so every run really asks the SEC.
    with tempfile.TemporaryDirectory() as empty_cache:
        client = SecClient(
            "probe",
            contact_string,
            cache_folder=empty_cache,
            max_requests=len(ADDRESSES),
        )
        all_answered_200 = run_probe(client)

    answer = "yes" if all_answered_200 else "no"
    print(f"Run {client.run}: all three answered 200: {answer}")
    return 0 if all_answered_200 else 1


if __name__ == "__main__":
    sys.exit(main())
