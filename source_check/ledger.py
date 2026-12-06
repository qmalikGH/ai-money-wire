"""Question 3 of spec 001: read the AI Compute Deal Ledger once.

Usage:
    python -m source_check.ledger

Fetches the ledger's CSV file once, with one request. The site is not the SEC,
so the request does not go through SecClient: it sends only the generic name
"AI-Money-Map source check" as its User-Agent, and no contact details. The
original stays in the cache, which git ignores.

Writes:

- data/ledger_source.csv: the address, when it was read, the status, the size
  and checksum of the file, the licence and update day stated in the file, and
  the number of deals
- data/ledger.csv: a copy with attribution, as the licence CC BY 4.0 asks. Two
  changes, both written in the copy: the free-text columns "notes" and
  "conditions" are left out, because they can name people and coverage does
  not need them; and the column "sources" keeps only addresses at sec.gov,
  because addresses of news sites often carry names in their path.

Run again while the original is in the cache, it sends no request and writes
the same two files. Once the cache is deleted, it does not read the ledger a
second time unless data/ledger_source.csv is deleted first.
"""

import csv
import hashlib
import io
import re
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from source_check.sec_client import PACKAGE_FOLDER, TIMEOUT_SECONDS, path_in_cache

LEDGER_ADDRESS = "https://www.regardsofwallstreet.com/data/ai-deals.csv"
GENERIC_USER_AGENT = "AI-Money-Map source check"

LEDGER_SOURCE_PATH = PACKAGE_FOLDER / "data" / "ledger_source.csv"
LEDGER_PATH = PACKAGE_FOLDER / "data" / "ledger.csv"

LEFT_OUT_COLUMNS = ("notes", "conditions")
PARTY_COLUMNS = ("providers", "buyers", "financiers")
SOURCE_COLUMNS = [
    "address",
    "read_at",
    "status",
    "bytes",
    "sha256",
    "licence",
    "updated",
    "deals",
]


def split_ledger(text: str) -> tuple[list[str], list[dict]]:
    """The comment lines (starting with "#") and the rows of a ledger file."""
    lines = text.splitlines(keepends=True)
    comments = [line.rstrip("\n") for line in lines if line.startswith("#")]
    rows = list(csv.DictReader(line for line in lines if not line.startswith("#")))
    return comments, rows


def read_ledger(path: Path = LEDGER_PATH) -> list[dict]:
    return split_ledger(path.read_text(encoding="utf-8"))[1]


def stated(comments: list[str], name: str) -> str:
    """A value the comment lines state, like "License: CC BY 4.0 (...) |"."""
    for comment in comments:
        found = re.search(rf"{name}: ([^|]+)", comment)
        if found:
            return found.group(1).strip()
    return ""


def parties(row: dict) -> list[str]:
    """Every party of a deal, in the order providers, buyers, financiers."""
    return [
        party.strip()
        for column in PARTY_COLUMNS
        for party in row[column].split(";")
        if party.strip()
    ]


def sec_sources(sources: str) -> str:
    return " ".join(
        address
        for address in sources.split()
        if (urlsplit(address).hostname or "").endswith("sec.gov")
    )


def reduced(row: dict) -> dict:
    copy = {k: v for k, v in row.items() if k not in LEFT_OUT_COLUMNS}
    copy["sources"] = sec_sources(row["sources"])
    return copy


def copy_text(original: str, read_day: str) -> str:
    comments, rows = split_ledger(original)
    columns = [c for c in rows[0] if c not in LEFT_OUT_COLUMNS]
    out = io.StringIO()
    for comment in comments:
        out.write(comment + "\n")
    out.write(
        f"# Read by AI Money Map on {read_day}. Changed: the columns "
        f"{' and '.join(LEFT_OUT_COLUMNS)} are left out, and the column sources "
        "keeps only addresses at sec.gov.\n"
    )
    writer = csv.DictWriter(out, columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(reduced(row) for row in rows)
    return out.getvalue()


def fetch_once() -> tuple[bytes, dict]:
    """One request for the ledger. Returns the body and its row for ledger_source.csv."""
    read_at = datetime.now(UTC)
    request = urllib.request.Request(
        LEDGER_ADDRESS, headers={"User-Agent": GENERIC_USER_AGENT}
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as answer:
        status, body = answer.status, answer.read()
    if status != 200:
        raise RuntimeError(f"The ledger answered with status {status}")
    comments, rows = split_ledger(body.decode("utf-8"))
    return body, {
        "address": LEDGER_ADDRESS,
        "read_at": read_at.isoformat(timespec="seconds"),
        "status": status,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "licence": stated(comments, "License"),
        "updated": stated(comments, "Updated"),
        "deals": len(rows),
    }


def main() -> int:
    cache_path = path_in_cache(LEDGER_ADDRESS)
    if cache_path.exists():
        body = cache_path.read_bytes()
        with LEDGER_SOURCE_PATH.open(newline="") as file:
            source = next(csv.DictReader(file))
        if hashlib.sha256(body).hexdigest() != source["sha256"]:
            raise RuntimeError("The ledger in the cache is not the one recorded")
        print("The ledger is in the cache. No request sent.")
    elif LEDGER_SOURCE_PATH.exists():
        print(
            "The ledger was read before and is no longer in the cache. Delete "
            "data/ledger_source.csv to read it again. No request sent."
        )
        return 1
    else:
        body, source = fetch_once()
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(body)
        with LEDGER_SOURCE_PATH.open("w", newline="") as file:
            writer = csv.DictWriter(file, SOURCE_COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerow(source)
        print("The ledger was fetched with one request.")

    LEDGER_PATH.write_text(
        copy_text(body.decode("utf-8"), source["read_at"][:10]), encoding="utf-8"
    )
    print(
        f"{source['deals']} deals, licence {source['licence']}, updated "
        f"{source['updated']}, read {source['read_at']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
