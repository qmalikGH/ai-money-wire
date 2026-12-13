"""Fetch a list of SEC addresses into earlier/cache (spec 010).

Usage:
    python -m earlier.fetch LIST_FILE

LIST_FILE holds one address per line; empty lines and lines that start with
# are skipped. Each address is fetched once, through the SEC client of
package 001, which keeps the rules in CLAUDE.md, and logged in
earlier/data/requests.csv. The program does not follow links. It sends no
request once the log holds the 100 requests that spec 010 allows.
"""

import csv
import sys
from collections import Counter
from pathlib import Path

from earlier.files import CACHE_FOLDER, MAX_SEC_REQUESTS, REQUESTS_PATH
from source_check.fetch import read_list
from source_check.sec_client import (
    ContactStringMissing,
    RunEnded,
    SecClient,
    read_contact_string,
)


def requests_so_far(path: Path = REQUESTS_PATH) -> int:
    if not path.exists():
        return 0
    with path.open(newline="") as file:
        return sum(1 for _ in csv.DictReader(file))


def main(arguments: list[str]) -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2
    if len(arguments) != 1:
        print(__doc__, file=sys.stderr)
        return 2

    left = MAX_SEC_REQUESTS - requests_so_far()
    client = SecClient(
        "earlier",
        contact_string,
        log_path=REQUESTS_PATH,
        cache_folder=CACHE_FOLDER,
        max_requests=max(left, 0),
    )
    results = Counter()
    for address in read_list(Path(arguments[0])):
        try:
            response = client.fetch(address)
        except RunEnded as reason:
            print(reason, file=sys.stderr)
            return 1
        if response.from_cache:
            results["from the cache"] += 1
        else:
            results[f"status {response.status}"] += 1
    print(", ".join(f"{count} {kind}" for kind, count in sorted(results.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
