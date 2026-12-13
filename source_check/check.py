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
from datetime import date, datetime
from itertools import pairwise
from pathlib import Path

from source_check.coverage import (
    COVERAGE_SEARCHED_PATH,
    DAYS_AFTER_8K,
    DAYS_AFTER_OTHER,
    DAYS_BEFORE,
    EIGHT_K_FORMS,
    OTHER_FORMS,
    PROSPECTUS_FORMS,
)
from source_check.crosscheck import CROSSCHECK_PATH
from source_check.ledger import LEDGER_PATH, parties, read_ledger
from source_check.parties import LEDGER_PARTIES_PATH, NO_CIK
from source_check.probe_runs import (
    EVENTS,
    HOSTS,
    PROBE_RUNS_PATH,
    PROBE_SCHEDULE_PATH,
    all_answered_200,
    due_times,
    parse_time,
)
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
COVERAGE_PATH = DATA_FOLDER / "coverage.csv"

LABELS = {"yes", "borderline", "no"}
OTHER_PARTY = {"named", "described", "absent"}
AMOUNT = {"exact", "up to", "none"}
# "none": the filing reports no agreement, so there is no status to record
STATUS = {"definitive", "not binding", "change", "none"}
MAX_QUOTE_WORDS = 30
OUTCOMES = {"1", "2", "3", "4", "5"}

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


# Coverage of the ledger (criterion 16)


def parties_mapped(deals: list[dict], mapping: list[dict]) -> tuple[bool, str]:
    """Every party has one row with a CIK or "none", and a reason."""
    expected = {party for deal in deals for party in parties(deal)}
    rows = Counter(row["party"] for row in mapping)
    problems = []
    if set(rows) != expected or max(rows.values()) > 1:
        missing = sorted(expected - set(rows))
        extra = sorted(set(rows) - expected)
        problems.append(f"missing {missing}, not a party {extra}")
    for row in mapping:
        if not (row["cik"] == NO_CIK or row["cik"].isdigit()) or not row["reason"]:
            problems.append(
                f"{row['party']}: CIK '{row['cik']}', reason '{row['reason']}'"
            )
    with_cik = sum(row["cik"] != NO_CIK for row in mapping)
    detail = f"{len(mapping)} parties, {with_cik} with a CIK"
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def coverage_complete(
    deals: list[dict],
    ciks: dict[str, str],
    searched: list[dict],
    coverage: list[dict],
) -> tuple[bool, str]:
    expected = Counter(deal["id"] for deal in deals)
    decided = Counter(row["deal"] for row in coverage)
    problems = []
    if decided != expected:
        missing = sorted(set(expected) - set(decided))
        extra = sorted(set(decided) - set(expected))
        twice = sorted(deal for deal, count in decided.items() if count > 1)
        problems.append(f"missing {missing}, not in the ledger {extra}, twice {twice}")
    by_id = {deal["id"]: deal for deal in deals}
    candidates = {(r["deal"], r["accession"]) for r in searched if r["accession"]}
    for row in coverage:
        if row["deal"] in by_id:
            problems.extend(outcome_problems(row, by_id[row["deal"]], ciks, candidates))
    count = Counter(row["outcome"] for row in coverage)
    detail = f"{len(coverage)} of {len(deals)} deals with one outcome. " + ", ".join(
        f"outcome {outcome}: {count[outcome]}" for outcome in sorted(OUTCOMES)
    )
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def outcome_problems(
    row: dict, deal: dict, ciks: dict[str, str], candidates: set[tuple[str, str]]
) -> list[str]:
    """The rules of one outcome. Each must hold for its row."""
    name, outcome = row["deal"], row["outcome"]
    any_cik = any(ciks[party] != NO_CIK for party in parties(deal))
    if outcome not in OUTCOMES:
        return [f"{name}: outcome '{outcome}'"]
    if outcome == "5":
        return [f"{name}: outcome 5, but a party has a CIK"] if any_cik else []
    if outcome == "4":
        return [] if any_cik else [f"{name}: outcome 4, but no party has a CIK"]

    problems = []
    if (name, row["accession"]) not in candidates:
        problems.append(f"{name}: {row['accession']} is not a filing searched for it")
    days = (
        date.fromisoformat(row["filed"]) - date.fromisoformat(deal["announced"])
    ).days
    is_8k = row["form"] in EIGHT_K_FORMS
    has_101 = "1.01" in row["items"].split(",")
    if outcome == "1" and not (
        is_8k and has_101 and -DAYS_BEFORE <= days <= DAYS_AFTER_8K
    ):
        problems.append(f"{name}: outcome 1 needs an 8-K with item 1.01 within 30 days")
    if outcome == "2" and not (
        is_8k and not has_101 and -DAYS_BEFORE <= days <= DAYS_AFTER_8K
    ):
        problems.append(
            f"{name}: outcome 2 needs an 8-K without item 1.01 within 30 days"
        )
    if outcome == "3" and not (
        row["form"] in OTHER_FORMS + PROSPECTUS_FORMS
        and -DAYS_BEFORE <= days <= DAYS_AFTER_OTHER
    ):
        problems.append(f"{name}: outcome 3 needs another form within 120 days after")
    if row["party_not_named"] not in ("yes", "no"):
        problems.append(f"{name}: party_not_named '{row['party_not_named']}'")
    words = len(row["quote"].split())
    if not 0 < words <= MAX_QUOTE_WORDS:
        problems.append(f"{name}: quote of {words} words")
    return problems


# The probe on GitHub (criterion 7)


def probe_runs_complete(rows: list[dict]) -> tuple[bool, str]:
    """No run twice, a known event, and green exactly when all hosts said 200."""
    problems = []
    runs = Counter(row["run_id"] for row in rows)
    twice = sorted(run for run, count in runs.items() if count > 1)
    if twice:
        problems.append(f"listed twice: {twice}")
    for row in rows:
        if row["event"] not in EVENTS:
            problems.append(f"run {row['run_id']}: started by {row['event']}")
        if (row["conclusion"] == "success") != all_answered_200(row):
            statuses = ", ".join(f"{host} {row[host] or '-'}" for host in HOSTS)
            problems.append(
                f"run {row['run_id']}: conclusion {row['conclusion']}, {statuses}"
            )
    events = Counter(row["event"] for row in rows)
    detail = (
        f"{len(runs)} runs, {events['push']} started by a push, "
        f"{events['schedule']} by the schedule"
    )
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def probe_schedule_complete(schedule: list[dict]) -> tuple[bool, str]:
    """The cron lines on main cover one stretch of time, without a gap."""
    if not schedule:
        return False, "no cron line"
    problems = []
    stretches = sorted(
        {(row["in_force_from"], row["in_force_until"]) for row in schedule}
    )
    for start, end in stretches:
        if parse_time(start) >= parse_time(end):
            problems.append(f"{start} is not before {end}")
    for (_, end), (start, _) in pairwise(stretches):
        if end != start:
            problems.append(f"gap or overlap between {end} and {start}")
    try:
        due = due_times(schedule)
    except ValueError as error:
        return False, str(error)
    detail = f"{len(due)} times due between {stretches[0][0]} and {stretches[-1][1]}"
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


# Personal data (criterion 12)


def contact_details(folder: Path) -> tuple[bool, str]:
    found = []
    for path in sorted(folder.glob("*.csv")):
        for number, line in enumerate(path.read_text().splitlines(), start=1):
            if EMAIL.search(line) or PHONE.search(line):
                found.append(f"{path.name} line {number}")
    return not found, "none found" if not found else ", ".join(found)


def contact_details_in(tables: dict[str, list[dict]]) -> tuple[bool, str]:
    """As contact_details, for the rows of tables of the database (spec 014)."""
    found = []
    for name, rows in tables.items():
        for number, row in enumerate(rows, start=1):
            line = ",".join(row.values())
            if EMAIL.search(line) or PHONE.search(line):
                found.append(f"{name} row {number}")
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
    if COVERAGE_PATH.exists():
        deals = read_ledger(LEDGER_PATH)
        mapping = read_csv(LEDGER_PARTIES_PATH)
        mapped = parties_mapped(deals, mapping)
        results.append(("every party of the ledger is mapped", mapped))
        if mapped[0]:
            ciks = {row["party"]: row["cik"] for row in mapping}
            searched = read_csv(COVERAGE_SEARCHED_PATH)
            coverage = coverage_complete(deals, ciks, searched, read_csv(COVERAGE_PATH))
            results.append(("every deal has one outcome", coverage))
    if PROBE_RUNS_PATH.exists():
        results.append(("probe runs", probe_runs_complete(read_csv(PROBE_RUNS_PATH))))
    if PROBE_SCHEDULE_PATH.exists():
        schedule = read_csv(PROBE_SCHEDULE_PATH)
        results.append(("probe schedule", probe_schedule_complete(schedule)))
    results.append(
        ("no contact details in the data files", contact_details(DATA_FOLDER))
    )

    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {'ok' if ok else 'FAILED'}")
    return 0 if all(ok for _, (ok, _) in results) else 1


if __name__ == "__main__":
    sys.exit(main())
