"""Tests the data files of spec 001 against its rules. No network needed.

Usage:
    python -m source_check.check

Prints one line per rule, ending in "ok" or "FAILED". The exit code is 1 if
any rule failed.
"""

import csv
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from itertools import pairwise
from pathlib import Path

from source_check.crosscheck import CROSSCHECK_PATH
from source_check.sample import (
    GROUP_SEARCH,
    LABELLING_SET_PATH,
    draw,
    filings_of,
    labelling_set,
    read_hits,
)
from source_check.sec_client import LOG_PATH, MAX_REQUESTS_PER_RUN, PACKAGE_FOLDER

DATA_FOLDER = PACKAGE_FOLDER / "data"
LABELS_CLAUDE_PATH = DATA_FOLDER / "labels_claude.csv"
LABELS_Q_PATH = DATA_FOLDER / "labels_q.csv"

LABELS = {"yes", "borderline", "no"}
OTHER_PARTY = {"named", "described", "absent"}
AMOUNT = {"exact", "up to", "none"}
# "none": the filing reports no agreement, so there is no status to record
STATUS = {"definitive", "not binding", "change", "none"}
MAX_QUOTE_WORDS = 30

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", re.IGNORECASE)
PHONE = re.compile(r"\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


# Requests (criterion 5)


def requests_per_run(log: list[dict]) -> tuple[bool, str]:
    per_run = Counter(row["run"] for row in log)
    largest = max(per_run.values())
    return largest <= MAX_REQUESTS_PER_RUN, (
        f"{len(per_run)} runs, the largest sent {largest} of at most {MAX_REQUESTS_PER_RUN}"
    )


def shortest_gap(log: list[dict]) -> tuple[bool, str]:
    times = sorted(datetime.fromisoformat(row["sent_at"]) for row in log)
    gaps = [(later - earlier).total_seconds() for earlier, later in pairwise(times)]
    shortest = min(gaps)
    return shortest >= 1.0, f"{shortest:.3f} seconds between {len(times)} requests"


def repeated_addresses(log: list[dict]) -> tuple[bool, str]:
    addresses = defaultdict(Counter)
    for row in log:
        addresses[row["run"]][row["address"]] += 1
    repeated = [
        f"{run}: {address}"
        for run, counter in addresses.items()
        for address, count in counter.items()
        if count > 1
    ]
    return not repeated, "none" if not repeated else "; ".join(repeated)


# Cross-check (criterion 10)


def crosscheck_complete(rows: list[dict], day: str) -> tuple[bool, str]:
    if not rows:
        return False, "no rows"
    wrong_day = [row["accession"] for row in rows if row["day"] != day]
    no_items = [row["accession"] for row in rows if not row["items_on_index_page"]]
    on_pages = sum(row["item_101_on_index_page"] == "yes" for row in rows)
    by_search = sum(row["found_with_item_101_by_search"] == "yes" for row in rows)
    detail = (
        f"{day}, {len(rows)} filings. Item 1.01 on the index pages: {on_pages}, "
        f"found by the search: {by_search}"
    )
    if wrong_day or no_items:
        detail += f". Wrong day: {wrong_day}. No items read: {no_items}"
    return not wrong_day and not no_items, detail


# Labels (criteria 11 and 12)


def labels_complete(labelling: list[dict], labels: list[dict]) -> tuple[bool, str]:
    expected = {row["accession"] for row in labelling}
    labelled = [row["accession"] for row in labels]
    problems = []
    if set(labelled) != expected or len(labelled) != len(expected):
        missing = sorted(expected - set(labelled))
        extra = sorted(set(labelled) - expected)
        problems.append(f"missing {missing}, not in the set {extra}")
    for row in labels:
        problems.extend(label_row_problems(row))
    detail = f"{len(labels)} of {len(expected)} filings labelled"
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def label_row_problems(row: dict) -> list[str]:
    accession = row["accession"]
    problems = []
    for column, allowed in [
        ("label", LABELS),
        ("other_party", OTHER_PARTY),
        ("amount", AMOUNT),
        ("status", STATUS),
    ]:
        if row[column] not in allowed:
            problems.append(f"{accession}: {column} '{row[column]}'")
    words = len(row["quote"].split())
    if row["label"] in ("yes", "borderline") and words == 0:
        problems.append(f"{accession}: no quote")
    if words > MAX_QUOTE_WORDS:
        problems.append(f"{accession}: quote of {words} words")
    return problems


def q_labels_complete(labelling: list[dict], q_labels: list[dict]) -> tuple[bool, str]:
    expected = {row["accession"] for row in labelling if row["for_q"] == "yes"}
    labelled = {row["accession"] for row in q_labels}
    bad = [row["accession"] for row in q_labels if row["label"] not in LABELS]
    ok = labelled == expected and len(q_labels) == len(expected) and not bad
    return ok, f"{len(q_labels)} of {len(expected)} labelled by Q" + (
        f". Wrong label: {bad}" if bad else ""
    )


def sample_drawn_again(hits: list[dict], labelling: list[dict]) -> tuple[bool, str]:
    again = labelling_set(filings_of(hits, GROUP_SEARCH))
    same = again == labelling
    return same, f"{len(labelling)} filings, the same when drawn again: {same}"


# Personal data (criterion 12)


def contact_details(folder: Path) -> tuple[bool, str]:
    found = []
    for path in sorted(folder.glob("*.csv")):
        for number, line in enumerate(path.read_text().splitlines(), start=1):
            if EMAIL.search(line) or PHONE.search(line):
                found.append(f"{path.name} line {number}")
    return not found, "none found" if not found else ", ".join(found)


def main() -> int:
    log = read_csv(LOG_PATH)
    hits = read_hits()
    labelling = read_csv(LABELLING_SET_PATH)
    _, _, day = draw(filings_of(hits, GROUP_SEARCH))

    results = [
        ("requests per run", requests_per_run(log)),
        ("shortest gap", shortest_gap(log)),
        ("repeated addresses", repeated_addresses(log)),
        ("cross-check of one day", crosscheck_complete(read_csv(CROSSCHECK_PATH), day)),
        ("sample can be drawn again", sample_drawn_again(hits, labelling)),
    ]
    if LABELS_CLAUDE_PATH.exists():
        labels = read_csv(LABELS_CLAUDE_PATH)
        results.append(("labels complete", labels_complete(labelling, labels)))
    else:
        results.append(("labels complete", (False, "labels_claude.csv is missing")))
    if LABELS_Q_PATH.exists():
        q_labels = read_csv(LABELS_Q_PATH)
        results.append(("labels of Q complete", q_labels_complete(labelling, q_labels)))
    results.append(
        ("no contact details in the data files", contact_details(DATA_FOLDER))
    )

    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {'ok' if ok else 'FAILED'}")
    return 0 if all(ok for _, (ok, _) in results) else 1


if __name__ == "__main__":
    sys.exit(main())
