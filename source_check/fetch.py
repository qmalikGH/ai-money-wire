"""Fetch a list of SEC addresses into the cache, source_check/cache.

Usage:
    python -m source_check.fetch LIST_FILE

LIST_FILE holds one address per line. Empty lines and lines that start with #
are skipped. Each address is fetched once, through the SEC client, which keeps
the rules in CLAUDE.md. The program fetches the list and nothing else: it does
not follow links. An address that is already in the cache is not fetched again.
"""

import sys
from collections import Counter
from pathlib import Path

from source_check.sec_client import (
    ContactStringMissing,
    RunEnded,
    SecClient,
    read_contact_string,
)


def read_list(path: Path) -> list[str]:
    """The addresses in the list file, in their order, each one once."""
    addresses = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and line not in addresses:
            addresses.append(line)
    return addresses


def main(arguments: list[str]) -> int:
    # The contact string comes first: without it, nothing else happens.
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2

    if len(arguments) != 1:
        print(__doc__, file=sys.stderr)
        return 2

    addresses = read_list(Path(arguments[0]))
    client = SecClient("fetch", contact_string)
    results = Counter()
    exit_code = 0
    for address in addresses:
        try:
            response = client.fetch(address)
        except RunEnded as reason:
            print(reason, file=sys.stderr)
            exit_code = 1
            break
        if response.from_cache:
            results["from the cache"] += 1
        elif response.status is None:
            results["no answer"] += 1
        else:
            results[f"status {response.status}"] += 1

    # One line per run, as the conventions in CLAUDE.md ask
    summary = ", ".join(
        f"{count} {result}" for result, count in sorted(results.items())
    )
    print(
        f"Run {client.run}: {len(addresses)} addresses. {summary or 'nothing fetched'}"
    )
    return exit_code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
