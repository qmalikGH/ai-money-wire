"""Tests the files of spec 008 against its criteria 1, 2, 4, 6, 7, 10 and 14.

Usage:
    python -m daily.check

Prints one line per rule, ending in "ok", "FAILED" or "not checked". The exit
code is 1 if any rule failed. It reads the data from the database (spec 014),
so it needs SUPABASE_URL, and no key for the model.

Some rules read the history of git: whether the thresholds of the spec are as
approved, whether the days of the sample of package 007 are untouched, and
what the commits of the daily run changed. Where the history is not there, as
on a machine at GitHub, these lines end in "not checked".

The criteria that are not here: 3, 5, 8, 9 and 13 are checked by the tests,
11 and 12 by `python -m page.check`, 15 and 16 after the merge.
"""

import csv
import io
import subprocess
import sys
from datetime import date, datetime
from itertools import pairwise
from pathlib import Path

from collector.files import read_rows
from daily.commit import may_be_committed
from daily.run import FIRST_DAY, MODEL, WINDOW_DAYS
from database.store import StoreError, open_store
from database.tables import table
from extraction import names_measure
from extraction.check import ending, exit_code
from extraction.files import DATA_FOLDER as EXTRACTION_DATA_FOLDER
from extraction.files import MEASUREMENT_SET_NAME
from extraction.names import NO_PERSON
from extraction.report import run_day
from fresh_sample.check import (
    git,
    history_is_here,
    is_older,
    part_of,
    result,
    versions,
)
from fresh_sample.files import SAMPLE_DAYS
from source_check.check import repeated_addresses
from source_check.sec_client import requests_of

ROOT = Path(__file__).parent.parent
SPEC = "specs/008-schedule.md"
# The parts of the spec that stay fixed once it is approved (criterion 1)
FIXED_PARTS = (
    "T11: does the check for names work",
    "T12: does GitHub's schedule start the runs",
)
SETS = f"extraction/data/{names_measure.SETS_NAME}"
MEASUREMENT = f"extraction/data/{names_measure.RESULTS_NAME}"
# The files of the filings and the answers until spec 014, as the tables that
# replaced them name them. Their history in git says what a row was before
(FILINGS,) = table("filings").files
(ANSWERS,) = table("answers").files
# The programs whose requests stood in the request logs of the Collector and
# of the answers, which this check read until spec 014
LOGGED_PROGRAMS = ("collect", "check", "answer")
# The newest commit of main before this package, the end of package 007
BEFORE_PACKAGE = "c9a5c04408f708921e54d2d2951dd168c0f832de"
# A run whose name holds this day or a later one belongs to this package
PACKAGE_START = "20261212"
# The rehearsal: the days it filled, and the last day one of its runs started
REHEARSAL_DAYS = [f"2026-12-{day:02}" for day in range(7, 12)]
REHEARSAL_UNTIL = "20261212"
NO_REPLY = "@users.noreply.github.com"
# What a commit of the daily run could change while the data lay in the
# folders of the packages, before spec 014 put them into the database. A
# commit whose tree holds no copy of the tables is from that time
FOLDERS_BEFORE_014 = (
    "collector/data/",
    "extraction/data/",
    "fields/data/",
    "deals/data/",
    "daily/data/",
)
COPY_OF_THE_LOG = "data/daily_runs.csv"


def csv_rows(text: str) -> list[list[str]]:
    """The lines of a CSV text, each as it stands. Enough to compare two versions."""
    return [line for line in text.splitlines()[1:] if line]


def csv_lines(rows: list[dict], columns: list[str]) -> list[str]:
    """Rows as the lines of a CSV file with these columns, without the header."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    for row in rows:
        writer.writerow([row[column] for column in columns])
    return out.getvalue().splitlines()


# Criterion 1


def spec_unchanged(root: Path) -> tuple[bool | None, str]:
    """The parts T11 and T12 are as in the commit that approved the spec."""
    if not history_is_here(root):
        return None, "the history of git is not here"
    approved = [
        (commit, text)
        for commit, text in versions(root, SPEC)
        if "\nStatus: approved\n" in text
    ]
    if not approved:
        return False, "no commit approves the spec"
    commit, text = approved[0]
    now = (root / SPEC).read_text()
    problems = [
        f'"{heading}" changed after the approval'
        for heading in FIXED_PARTS
        if not part_of(text, heading) or part_of(text, heading) != part_of(now, heading)
    ]
    return result(
        problems, f"approved in {commit[:7]}, {len(FIXED_PARTS)} parts compared"
    )


def sets_before_numbers(root: Path) -> tuple[bool | None, str]:
    """The two test sets were committed before the first verdict, and not changed since."""
    if not history_is_here(root):
        return None, "the history of git is not here"
    sets, measured = versions(root, SETS), versions(root, MEASUREMENT)
    if not sets:
        return False, "no commit holds the test sets"
    if not measured:
        return None, "nothing is measured yet"
    problems = []
    if not is_older(root, sets[0][0], measured[0][0]):
        problems.append("the sets are not older than the first verdicts")
    if len(sets) > 1:
        problems.append(f"the sets changed in {sets[-1][0][:7]}")
    detail = f"sets in {sets[0][0][:7]}, first verdicts in {measured[0][0][:7]}"
    return result(problems, detail)


# Criterion 2


def as_before(
    root: Path, commit: str, path: str, of_days, filings: list[dict]
) -> list[str]:
    """The filings of the days as they stand now, with the columns the file
    had at the commit, and only the filings it held then.

    Spec 011 added a column to the files of filings, and the 6-Ks and 10-Qs of
    these days. Neither changes a row that was there. The rows now are those
    of the table filings (spec 014).
    """
    old = git(root, "show", f"{commit}:{path}").splitlines()
    header = old[0].split(",")
    held = {line.split(",")[1] for line in of_days(old[1:])}
    rows = [row for row in filings if row["accession"] in held]
    return of_days(csv_lines(rows, header))


def answers_as_before(root: Path, commit: str, answers: list[dict]) -> list[str]:
    """The answers as they stand now, as lines with the columns their file had
    at the commit."""
    header = git(root, "show", f"{commit}:{ANSWERS}").splitlines()[0].split(",")
    return csv_lines(answers, header)


def sample_days_untouched(
    root: Path, filings: list[dict], answers: list[dict]
) -> tuple[bool | None, str]:
    """No row of the four days of the sample changed in the filings or the answers."""
    if not history_is_here(root):
        return None, "the history of git is not here"
    filings_before = csv_rows(git(root, "show", f"{BEFORE_PACKAGE}:{FILINGS}"))
    of_sample = [line for line in filings_before if line.startswith(SAMPLE_DAYS)]
    # A row of the answers starts with its accession number, a row of the
    # filings with its day and then the accession number
    accessions = tuple(line.split(",")[1] for line in of_sample)
    answers_before = csv_rows(git(root, "show", f"{BEFORE_PACKAGE}:{ANSWERS}"))
    answers_of_sample = [line for line in answers_before if line.startswith(accessions)]

    problems = []
    # Spec 011 added a column and the 6-Ks and 10-Qs of these days: the rows
    # that were there are compared on the columns they had
    filings_now = as_before(
        root,
        BEFORE_PACKAGE,
        FILINGS,
        lambda lines: [line for line in lines if line.startswith(SAMPLE_DAYS)],
        filings,
    )
    if filings_now != of_sample:
        problems.append("a filing of these days changed")
    answers_now = answers_as_before(root, BEFORE_PACKAGE, answers)
    if [
        line for line in answers_now if line.startswith(accessions)
    ] != answers_of_sample:
        problems.append("an answer of these days changed")
    detail = (
        f"{len(of_sample)} filings and {len(answers_of_sample)} answers of "
        f"{SAMPLE_DAYS[0]} to {SAMPLE_DAYS[-1]}, as in {BEFORE_PACKAGE[:7]}"
    )
    return result(problems, detail)


# The back-fill of spec 011 read the 6-Ks and 10-Qs from this day on, by hand
BACKFILL_FIRST_DAY = "2026-12-01"


def windows_as_decided(daily_runs: list[dict]) -> tuple[bool, str]:
    """Every run looked at seven days at most, and at none before FIRST_DAY.
    The runs of the back-fill of spec 011 are not counted."""
    problems = []
    backfill = [
        row
        for row in daily_runs
        if row.get("started_by") == "hand" and row["first_day"] == BACKFILL_FIRST_DAY
    ]
    for row in daily_runs:
        if not row["first_day"] or row in backfill:
            continue
        first, last = (date.fromisoformat(row[c]) for c in ("first_day", "last_day"))
        if row["first_day"] < FIRST_DAY or not 0 <= (last - first).days < WINDOW_DAYS:
            problems.append(f"{row['run']}: {row['first_day']} to {row['last_day']}")
    return result(
        problems,
        f"{len(daily_runs)} runs, none before {FIRST_DAY}, apart from the "
        f"{len(backfill)} runs of the back-fill of spec 011",
    )


# Criterion 4


def rehearsal_runs(answer_runs: list[dict]) -> list[dict]:
    """The runs of the answer program in the rehearsal."""
    return [
        row
        for row in answer_runs
        if row["filings"] in REHEARSAL_DAYS
        and PACKAGE_START <= run_day(row["run"]) <= REHEARSAL_UNTIL
    ]


def answer_program_fetched_nothing(answer_runs: list[dict]) -> tuple[bool, str]:
    """In the rehearsal, the answer program read every cut the Collector had fetched."""
    runs = rehearsal_runs(answer_runs)
    if not runs:
        return False, "no run of the rehearsal yet"
    requests = sum(int(row["sec_requests"]) for row in runs)
    problems = [] if requests == 0 else [f"{requests} requests to the SEC"]
    return result(problems, f"{len(runs)} runs of the answer program, 0 requests")


# Criterion 6


def later_days(filings: list[dict]) -> dict[str, str]:
    """The day of every filing from FIRST_DAY on, by accession number."""
    return {row["accession"]: row["day"] for row in filings if row["day"] >= FIRST_DAY}


def quotes_passed_the_check(
    answers: list[dict], days: dict[str, str], checks: list[dict]
) -> tuple[bool, str]:
    """Every stored quote of a day from FIRST_DAY on has a check that found no person."""
    passed = {row["accession"] for row in checks if row["verdict"] == NO_PERSON}
    quoted = [row for row in answers if row["accession"] in days and row["quote"]]
    problems = [
        f"{row['accession']}: a quote without a passed check"
        for row in quoted
        if row["accession"] not in passed
    ]
    detail = f"{len(quoted)} stored quotes from {FIRST_DAY} on, {len(checks)} checks"
    return result(problems, detail)


def log_holds_no_quote(log: list[dict], quotes: list[str]) -> tuple[bool, str]:
    """The log of the check holds none of the stored quotes.

    The log is a table, so its columns are those of the migration, and a
    test compares them with the check's (spec 014).
    """
    values = [value for row in log for value in row.values() if value]
    held = sum(any(quote in value for value in values) for quote in quotes)
    problems = [f"{held} stored quotes stand in the log"] if held else []
    return result(problems, f"{len(quotes)} stored quotes looked for")


# Criterion 7


def numbers_are_the_report(store) -> tuple[bool, str]:
    """docs/name-check-numbers.md is what the program writes from the data."""
    path = names_measure.NUMBERS_PATH
    if not path.exists():
        return False, f"{path.name} does not exist yet"
    same = path.read_text() == names_measure.build_report(store)
    return same, "as the program writes it" if same else "differs from the program"


# Criterion 10


def holds(root: Path, commit: str, path: str) -> bool:
    """True if the tree of the commit holds the file."""
    found = subprocess.run(
        ["git", "cat-file", "-e", f"{commit}:{path}"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return found.returncode == 0


def run_commits(root: Path) -> tuple[bool | None, str]:
    """A commit of the daily run changes only what it may, under a no-reply address."""
    if not history_is_here(root):
        return None, "the history of git is not here"
    problems, count = [], 0
    for line in git(root, "log", "--format=%H %ae %ce %s").splitlines():
        commit, author, committer, subject = line.split(" ", 3)
        if not subject.startswith("run:"):
            continue
        count += 1
        changed = git(root, "show", "--name-only", "--format=", commit).split("\n")
        before_014 = not holds(root, commit, COPY_OF_THE_LOG)
        other = [
            path
            for path in changed
            if path
            and not may_be_committed(path)
            and not (before_014 and path.startswith(FOLDERS_BEFORE_014))
        ]
        if other:
            problems.append(f"{commit[:7]} changed {', '.join(other)}")
        if not (author.endswith(NO_REPLY) and committer.endswith(NO_REPLY)):
            problems.append(f"{commit[:7]} carries another address")
    return result(problems, f"{count} commits of the daily run")


# Criterion 14


def rehearsal_complete(
    filings: list[dict], answers: list[dict], pending: list[dict]
) -> tuple[bool, str]:
    """Every filing of the days of the rehearsal is fetched and has an answer.

    An answer that failed counts if its reason is stored, and the line says
    how many there are. The spec asks for an answer to every filing. Q
    decided on 2026-12-12 to let a filing stand as failed that is too long
    for the model.
    """
    of_model = [row for row in answers if row["model"] == MODEL]
    failed = {
        row["accession"]
        for row in of_model
        if row["status"] == "failed" and row["reason"]
    }
    answered = {
        row["accession"] for row in of_model if row["status"] == "answered"
    } | failed
    problems, total, failed_here = [], 0, 0
    for day in REHEARSAL_DAYS:
        # The rehearsal collected the 8-Ks. The 6-Ks and 10-Qs of these days
        # came with spec 011
        of_day = [
            row
            for row in filings
            if row["day"] == day and row.get("form", "8-K") in ("8-K", "8-K/A")
        ]
        total += len(of_day)
        failed_here += sum(row["accession"] in failed for row in of_day)
        not_fetched = sum(row["status"] != "fetched" for row in of_day)
        no_answer = sum(
            row["status"] == "fetched" and row["accession"] not in answered
            for row in of_day
        )
        if not of_day:
            problems.append(f"{day}: no filing stored")
        if not_fetched or no_answer:
            problems.append(
                f"{day}: {not_fetched} not fetched, {no_answer} not answered"
            )
    if pending:
        problems.append(f"{len(pending)} batches wait for their answers")
    detail = f"{total} filings of {REHEARSAL_DAYS[0]} to {REHEARSAL_DAYS[-1]}"
    detail += f", {failed_here} of them failed with a reason"
    return result(problems, detail)


def seconds_between_requests(request_log: list[dict]) -> tuple[bool, str]:
    """No two requests of this package were less than a second apart, whichever run sent them."""
    times = sorted(
        datetime.fromisoformat(row["sent_at"])
        for row in request_log
        if run_day(row["run"]) >= PACKAGE_START
    )
    if len(times) < 2:
        return False, "no requests of this package yet"
    shortest = min(
        (later - earlier).total_seconds() for earlier, later in pairwise(times)
    )
    problems = [] if shortest >= 1.0 else ["two requests were less than a second apart"]
    detail = f"{len(times)} requests, the shortest gap {shortest:.3f} seconds"
    return result(problems, detail)


def main() -> int:
    try:
        results = checked(open_store())
    except StoreError as problem:
        print(f"database: {problem} ... FAILED")
        return 1
    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {ending(ok)}")
    return exit_code(results)


def checked(store) -> list[tuple[str, tuple[bool | None, str]]]:
    filings = store.rows("filings")
    answers = store.rows("answers")
    answer_runs = store.rows("answer_runs")
    request_log = requests_of(store, LOGGED_PROGRAMS)
    check_log = store.rows("name_checks")
    measurement_set = read_rows(EXTRACTION_DATA_FOLDER / MEASUREMENT_SET_NAME)
    quotes = [row["quote"] for row in answers + measurement_set if row["quote"]]
    pending = store.rows("pending_batches")

    return [
        ("1 the thresholds as approved", spec_unchanged(ROOT)),
        ("1 the test sets before the first number", sets_before_numbers(ROOT)),
        (
            "2 the days of the sample of package 007",
            sample_days_untouched(ROOT, filings, answers),
        ),
        (
            "2 the days each run looked at",
            windows_as_decided(store.rows("daily_runs")),
        ),
        ("4 no address twice in a run", repeated_addresses(request_log)),
        (
            "4 the answer program in the rehearsal",
            answer_program_fetched_nothing(answer_runs),
        ),
        (
            "6 every stored quote passed the check for names",
            quotes_passed_the_check(answers, later_days(filings), check_log),
        ),
        ("6 the log of the check", log_holds_no_quote(check_log, quotes)),
        ("7 the numbers of T11", numbers_are_the_report(store)),
        ("10 the commits of the daily run", run_commits(ROOT)),
        ("14 the rehearsal", rehearsal_complete(filings, answers, pending)),
        ("14 one second between requests", seconds_between_requests(request_log)),
    ]


if __name__ == "__main__":
    sys.exit(main())
