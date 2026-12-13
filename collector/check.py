"""Tests the data of spec 003 against its criteria 1, 2, 4, 5 and 7.

Usage:
    python -m collector.check

Prints one line per rule, ending in "ok" or "FAILED". The exit code is 1 if
any rule failed.

The data are the Collector's tables in the database (spec 014).

Criterion 1 compares every stored day with the SEC's daily index of that day.
The check reads the index from collector/cache, or else fetches it: one
request per day, so it needs SEC_USER_AGENT like the Collector. The other
rules need no network.

Criterion 2 also says that the accession number in each fetched file is the
one asked for. The Collector checks that when it fetches the file, and keeps
no copy of the file, so this program cannot check it again.
"""

import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from itertools import pairwise

from collector.collect import daily_index_address, main_types
from collector.files import (
    NO_PARAGRAPH,
    NOTHING_KEPT,
    listed_forms,
    sec_client,
)
from database.store import StoreError, open_store
from source_check.check import (
    contact_details_in,
    repeated_addresses,
    requests_per_run,
)
from source_check.sec_client import ContactStringMissing, read_contact_string

# A line of the daily index for a form the Collector lists, read with a
# pattern of its own and not with the Collector's code, so a mistake there
# shows up here. In the index sorted by company name, the form stands after
# the name and before the CIK: "EXAMPLE CORP   8-K   1234567   20261201   edgar/data/...".
INDEX_LINE = re.compile(
    r".*\s(?<!\sNT\s)(8-K|8-K/A|6-K|6-K/A|10-Q|10-Q/A)\s+\d+\s+(\d{8})\s+"
    r"edgar/data/\d+/(\S+)\.txt\s*"
)
# "(?<!\sNT\s)": the form "NT 10-Q", the notice that a 10-Q comes late, is left out
# The forms of a day that was listed before spec 011 and not again since
FORMS_BEFORE_011 = ("8-K", "8-K/A")

COUNT_COLUMNS = ("listed", "fetched", "failed", "requests")


# Criterion 1


def index_accessions(
    day: str, index_text: str, forms: tuple[str, ...] = FORMS_BEFORE_011
) -> set[str]:
    """The accession numbers of the filings of the forms filed on the day."""
    found = set()
    for line in index_text.splitlines():
        match = INDEX_LINE.fullmatch(line)
        if match and match.group(1) in forms and match.group(2) == day.replace("-", ""):
            found.add(match.group(3))
    return found


def forms_text(forms: tuple[str, ...]) -> str:
    """For example "8-K and 8-K/A", or "8-K, 8-K/A, 6-K and 6-K/A"."""
    return (
        " and ".join([", ".join(forms[:-1]), forms[-1]]) if len(forms) > 1 else forms[0]
    )


def day_matches_index(
    day: str,
    stored: list[str],
    index_text: str,
    forms: tuple[str, ...] = FORMS_BEFORE_011,
) -> tuple[bool, str]:
    """The stored filings of a day are exactly those of its daily index, each once."""
    expected = index_accessions(day, index_text, forms)
    once = len(stored) == len(set(stored))
    missing = expected - set(stored)
    extra = set(stored) - expected
    detail = (
        f"{day}: {len(stored)} stored, {len(expected)} {forms_text(forms)} "
        "in the daily index"
    )
    if not once:
        detail += ", a filing is stored twice"
    if missing or extra:
        detail += f", {len(missing)} missing, {len(extra)} not in the index"
    return once and not missing and not extra, detail


def each_once(rows: list[dict]) -> tuple[bool, str]:
    """No filing is stored twice, also not on two days."""
    twice = sorted(a for a, n in Counter(r["accession"] for r in rows).items() if n > 1)
    return not twice, f"{len(rows)} filings, stored twice: {twice or 'none'}"


# Criterion 2


def filings_complete(rows: list[dict]) -> tuple[bool, str]:
    """Every filing is fetched, with a main document and text, or failed with a reason."""
    problems = []
    for row in rows:
        accession = row["accession"]
        if row["status"] == "fetched":
            main = main_types(row.get("form", "8-K"))
            if not any(t in main for t in row["documents"].split()):
                problems.append(
                    f"{accession}: no main document of type {main[0]} or {main[1]}"
                )
            if not row["characters"].isdigit() or int(row["characters"]) == 0:
                problems.append(f"{accession}: the cut holds no text")
        elif row["status"] == NOTHING_KEPT:
            if row["reason"] != NO_PARAGRAPH or not row.get("main_characters"):
                problems.append(f"{accession}: {NOTHING_KEPT} without the filter")
        elif row["status"] == "failed":
            if not row["reason"]:
                problems.append(f"{accession}: failed without a reason")
        else:
            problems.append(f"{accession}: status {row['status']!r}")
    fetched = sum(row["status"] == "fetched" for row in rows)
    failed = sum(row["status"] == "failed" for row in rows)
    nothing = sum(row["status"] == NOTHING_KEPT for row in rows)
    detail = f"{fetched} fetched, {failed} failed with a reason"
    if nothing:
        detail += f", {nothing} 10-Qs of which the filter kept nothing"
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


# Criterion 4


def run_log_complete(runs: list[dict], request_log: list[dict]) -> tuple[bool, str]:
    """One row per run of the Collector, with its counts. Its requests match the request log."""
    sent = Counter(row["run"] for row in request_log)
    names = [row["run"] for row in runs]
    problems = []
    if len(names) != len(set(names)):
        problems.append("a run has more than one row")
    for row in runs:
        if not row["day"] or not all(row[c].isdigit() for c in COUNT_COLUMNS):
            problems.append(f"{row['run']}: the day or a count is missing")
        elif int(row["requests"]) != sent[row["run"]]:
            problems.append(
                f"{row['run']}: {row['requests']} requests in the run log, "
                f"{sent[row['run']]} in the request log"
            )
    without_row = [r for r in sent if r.startswith("collect-") and r not in names]
    if without_row:
        problems.append(f"runs without a row in the run log: {without_row}")
    detail = f"{len(runs)} runs of the Collector"
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


# Criterion 5


def seconds_within_runs(log: list[dict]) -> tuple[bool, str]:
    """At least one second between two requests of the same run.

    "Talking to the SEC" in CLAUDE.md sets the limit for each program, and Q
    decided on 2026-12-06 that criterion 5 counts it within each run. Gaps
    under a second between the last request of one run and the first of the
    next are named, so they stay visible.
    """
    sent = [(datetime.fromisoformat(row["sent_at"]), row["run"]) for row in log]
    times_of_run = defaultdict(list)
    for time, run in sent:
        times_of_run[run].append(time)
    within = [
        (later - earlier).total_seconds()
        for times in times_of_run.values()
        for earlier, later in pairwise(sorted(times))
    ]
    between = [
        f"{(later - earlier).total_seconds():.3f}"
        for (earlier, run), (later, next_run) in pairwise(sorted(sent))
        if run != next_run and (later - earlier).total_seconds() < 1.0
    ]
    shortest = min(within, default=None)
    detail = (
        "no run sent two requests"
        if shortest is None
        else f"shortest within a run {shortest:.3f} seconds"
    )
    detail += f", {len(log)} requests in {len(times_of_run)} runs. Between two runs, "
    detail += f"under a second: {', '.join(between) if between else 'none'}"
    return shortest is None or shortest >= 1.0, detail


def main() -> int:
    try:
        store = open_store()
        results = checked(store)
    except StoreError as problem:
        print(f"database: {problem} ... FAILED")
        return 1
    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {'ok' if ok else 'FAILED'}")
    return 0 if all(ok for _, (ok, _) in results) else 1


def checked(store) -> list[tuple[str, tuple[bool, str]]]:
    rows = store.rows("filings")
    days = sorted({row["day"] for row in rows})
    results = []

    try:
        contact_string = read_contact_string()
    except ContactStringMissing:
        results.append(("1 days", (False, "not checked, SEC_USER_AGENT is not set")))
    else:
        client = sec_client("check", contact_string, store)
        for day in days:
            index = client.fetch(daily_index_address(day))
            if index.status != 200:
                result = (False, f"{day}: daily index, status {index.status}")
            else:
                stored = [row["accession"] for row in rows if row["day"] == day]
                forms = tuple(listed_forms(day, store).split()) or FORMS_BEFORE_011
                result = day_matches_index(
                    day, stored, index.body.decode("latin-1"), forms
                )
            results.append(("1 day as in its daily index", result))
    results.append(("1 each filing once", each_once(rows)))
    results.append(("2 every filing fetched or failed", filings_complete(rows)))

    # Read after criterion 1, so the requests of this check count too.
    request_log = store.rows("sec_requests")
    runs = store.rows("collector_runs")
    results.append(("4 run log", run_log_complete(runs, request_log)))
    if request_log:
        results.append(("5 requests per run", requests_per_run(request_log)))
        results.append(("5 seconds between requests", seconds_within_runs(request_log)))
        results.append(("5 address twice in one run", repeated_addresses(request_log)))
    else:
        results.append(("5 requests", (False, "the request log is missing")))
    tables = ("filings", "listed_days", "collector_runs", "sec_requests")
    found = {name: store.rows(name) for name in tables}
    results.append(("7 no contact details", contact_details_in(found)))
    return results


if __name__ == "__main__":
    sys.exit(main())
