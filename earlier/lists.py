"""Read the two public lists once and copy them, with attribution (spec 010).

Usage:
    python -m earlier.lists

The lists:

- the AI Compute Deal Ledger of Regards of Wallstreet. Its file states the
  licence CC BY 4.0
- the deals of the AI data center buildout and funding tracker of Carbon
  Neutral Data Center. Its page states the licence: "Data is free to reuse
  with attribution (CC BY 4.0)". The program reads the page too and copies
  the list only if the page still says so

Three requests in all, none to the SEC. They send only a generic name as
User-Agent, and no contact details.

The copies leave out the free-text columns, which can name people, and keep
in the column of sources only addresses at sec.gov, because addresses of news
sites often carry names in their path. Each copy says so in its first lines.

Writes earlier/data/sources.csv, ledger.csv and tracker.csv. Run again, it
sends nothing while sources.csv exists.
"""

import csv
import hashlib
import io
import sys
import urllib.request
from datetime import UTC, datetime

from earlier.files import LEDGER_PATH, SOURCES_PATH, TRACKER_PATH
from source_check.ledger import sec_sources, split_ledger, stated

LEDGER_ADDRESS = "https://www.regardsofwallstreet.com/data/ai-deals.csv"
TRACKER_PAGE = "https://carbonneutraldatacenter.com/tracker"
TRACKER_ADDRESS = "https://carbonneutraldatacenter.com/tracker/deals.csv"
TRACKER_LICENCE = "Data is free to reuse with attribution (CC BY 4.0)"

USER_AGENT = "AI Money Wire earlier deals"
TIMEOUT_SECONDS = 30

LEDGER_LEFT_OUT = ("notes", "conditions")
TRACKER_LEFT_OUT = ("purpose",)

SOURCE_COLUMNS = [
    "list",
    "address",
    "read_at",
    "status",
    "bytes",
    "sha256",
    "licence",
    "licence_stated_at",
    "updated",
    "deals",
]


def fetch(address: str) -> tuple[int, bytes, str]:
    """One request. Returns the status, the body and the time it was read."""
    read_at = datetime.now(UTC).isoformat(timespec="seconds")
    request = urllib.request.Request(address, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as answer:
        return answer.status, answer.read(), read_at


def reduced_rows(rows: list[dict], left_out: tuple, sources: str) -> list[dict]:
    reduced = []
    for row in rows:
        copy = {k: v for k, v in row.items() if k not in left_out}
        copy[sources] = sec_sources(row[sources])
        reduced.append(copy)
    return reduced


def left_out_words(left_out: tuple) -> str:
    if len(left_out) == 1:
        return f"the column {left_out[0]} is"
    return f"the columns {' and '.join(left_out)} are"


def copy_text(
    comments: list[str], rows: list[dict], left_out: tuple, sources: str, day: str
) -> str:
    """The copy: the list's own first lines, one line on what changed, the rows."""
    columns = [c for c in rows[0] if c not in left_out]
    out = io.StringIO()
    for comment in comments:
        out.write(comment + "\n")
    out.write(
        f"# Read by AI Money Wire on {day}. Changed: {left_out_words(left_out)}"
        f" left out, and the column {sources} keeps only addresses at sec.gov.\n"
    )
    writer = csv.DictWriter(out, columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(reduced_rows(rows, left_out, sources))
    return out.getvalue()


def source_row(
    name, address, status, body, read_at, licence, stated_at, updated, deals
):
    return {
        "list": name,
        "address": address,
        "read_at": read_at,
        "status": status,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "licence": licence,
        "licence_stated_at": stated_at,
        "updated": updated,
        "deals": deals,
    }


def ledger_copy(day: str) -> tuple[str, dict]:
    status, body, read_at = fetch(LEDGER_ADDRESS)
    comments, rows = split_ledger(body.decode("utf-8"))
    licence = stated(comments, "License")
    if not licence.startswith("CC BY 4.0"):
        raise RuntimeError("The ledger no longer states the licence CC BY 4.0")
    text = copy_text(comments, rows, LEDGER_LEFT_OUT, "sources", day)
    row = source_row(
        "ledger",
        LEDGER_ADDRESS,
        status,
        body,
        read_at,
        "CC BY 4.0",
        LEDGER_ADDRESS,
        stated(comments, "Updated"),
        len(rows),
    )
    return text, row


def tracker_copy(day: str) -> tuple[str, dict]:
    _, page, _ = fetch(TRACKER_PAGE)
    if TRACKER_LICENCE not in page.decode("utf-8", errors="replace"):
        raise RuntimeError("The tracker's page no longer states the licence")
    status, body, read_at = fetch(TRACKER_ADDRESS)
    rows = list(csv.DictReader(io.StringIO(body.decode("utf-8-sig"))))
    comments = [
        (
            "# AI data center buildout and funding tracker, Carbon Neutral Data "
            f"Center, {TRACKER_PAGE}"
        ),
        f'# License: CC BY 4.0, stated on {TRACKER_PAGE}: "{TRACKER_LICENCE}."',
    ]
    text = copy_text(comments, rows, TRACKER_LEFT_OUT, "source", day)
    row = source_row(
        "tracker",
        TRACKER_ADDRESS,
        status,
        body,
        read_at,
        "CC BY 4.0",
        TRACKER_PAGE,
        "",
        len(rows),
    )
    return text, row


def main() -> int:
    if SOURCES_PATH.exists():
        print("The lists were read before. No request sent.")
        return 0
    day = f"{datetime.now(UTC):%Y-%m-%d}"
    ledger_text, ledger_row = ledger_copy(day)
    tracker_text, tracker_row = tracker_copy(day)

    SOURCES_PATH.parent.mkdir(parents=True, exist_ok=True)
    LEDGER_PATH.write_text(ledger_text, encoding="utf-8")
    TRACKER_PATH.write_text(tracker_text, encoding="utf-8")
    with SOURCES_PATH.open("w", newline="") as file:
        writer = csv.DictWriter(file, SOURCE_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows([ledger_row, tracker_row])
    print(f"ledger: {ledger_row['deals']} deals, tracker: {tracker_row['deals']} deals")
    return 0


if __name__ == "__main__":
    sys.exit(main())
