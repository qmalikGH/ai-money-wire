"""Tests package 011 against criteria 1 to 7 and 10 of its spec.

Usage:
    python -m sources.check

Reads the tables of the database (spec 014), the data files of the package,
docs/sources-numbers.md, the spec and its history in git. Criterion 8, the
page, is checked by page.check, and criterion 9, the daily run, by the tests.
Prints one line per criterion, ending in "ok" or "FAILED". The exit code is 1
if any criterion failed. Needs SUPABASE_URL, and the key of the database where
no proxy puts it in.

Criterion 2 checks the days against the table listed_days. That the stored
filings of a day are those of the SEC's daily index, collector.check checks
with one request per day.
"""

import csv
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from collector.files import CACHE_FOLDER as COLLECTOR_CACHE
from collector.files import FORMS, NOTHING_KEPT, read_rows
from daily.run import MODEL
from database.store import StoreError, open_store
from extraction.check import (
    ending,
    exit_code,
    no_api_keys,
    no_contact_details,
    repository_files,
)
from extraction.files import INSTRUCTIONS_PATH, checksum
from page.build import read_answers, read_filings
from sources import report
from sources.files import (
    CACHE_FOLDER,
    CLAUDE_LABELS_PATH,
    MAX_SEC_REQUESTS,
    REQUESTS_PATH,
)
from sources.filter import MAX_CHARACTERS
from sources.reading import DRAWN_NO, GROUP_NO, GROUP_SHOWN, READING_PATH

ROOT = Path(__file__).parent.parent
SPEC = Path("specs/011-more-sources.md")
FILTER = Path("sources/filter.py")
FIRST_DAY = report.FIRST_DAY
NEW_FORMS = ("6-K", "6-K/A", "10-Q", "10-Q/A")
OLD_COLUMNS = ["day", "accession", "form", "cik", "company", "status", "reason",
               "documents", "characters"]  # fmt: skip
MAX_MODEL_DOLLARS = 4.0
LABELS = {"yes", "borderline", "no"}


def result(problems: list[str], detail: str) -> tuple[bool, str]:
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def git(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout


def part(spec: str, name: str) -> str:
    """The part of the spec under the heading "### <name>", to the next heading."""
    found = re.search(rf"^### {name}\b.*?(?=^### |\Z)", spec, re.MULTILINE | re.DOTALL)
    return found.group(0) if found else ""


def approval_commit() -> str | None:
    """The first commit in which the spec says "Status: approved"."""
    for commit in git("log", "--reverse", "--format=%H", "--", str(SPEC)).split():
        if "Status: approved" in git("show", f"{commit}:{SPEC}"):
            return commit
    return None


def backfill(store):
    """The rows of the back-fill in the daily log, its last day, and its filings."""
    runs = report.backfill_runs(store.rows("daily_runs"))
    last_day = max((row["last_day"] for row in runs), default=FIRST_DAY)
    filings = [
        f for f in read_filings(store).values() if FIRST_DAY <= f["day"] <= last_day
    ]
    return runs, last_day, filings


# Criterion 1


def criterion_1() -> tuple[bool, str]:
    try:
        commit = approval_commit()
        approved = git("show", f"{commit}:{SPEC}") if commit else ""
        filter_times = git("log", "--format=%cI", "--", str(FILTER)).split()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False, "the history in git cannot be read"
    if commit is None:
        return False, "no commit sets the status to approved"
    problems = []
    now = (ROOT / SPEC).read_text()
    for name in ("T18", "T19"):
        if not part(now, name) or part(now, name) != part(approved, name):
            problems.append(f"{name} changed since {commit[:7]}")
    t18_requests = [r for r in read_rows(REQUESTS_PATH) if r["run"].startswith("t18-")]
    first_request = min(datetime.fromisoformat(r["sent_at"]) for r in t18_requests)
    first_filter = datetime.fromisoformat(filter_times[-1])
    if first_filter >= first_request:
        problems.append("the filter was not committed before the first 10-Q of T18")
    detail = (
        f"T18 and T19 as approved in {commit[:7]}; filter committed "
        f"{first_filter:%H:%M:%S}, first 10-Q of T18 fetched {first_request:%H:%M:%S} UTC"
    )
    return result(problems, detail)


# Criterion 2


def criterion_2(store) -> tuple[bool, str]:
    commit = approval_commit()
    _, last_day, filings = backfill(store)
    problems = []
    listed = {row["day"]: row["forms"] for row in store.rows("listed_days")}
    days = sorted({f["day"] for f in filings})
    for day in days:
        if listed.get(day) != " ".join(FORMS):
            problems.append(f"{day} was not listed with the forms {' '.join(FORMS)}")
    # The 8-Ks as they were stored when the spec was approved
    before = []
    for name in git("ls-tree", "--name-only", commit, "collector/data/").split():
        if Path(name).name.startswith("filings-"):
            text = git("show", f"{commit}:{name}")
            lines = text.splitlines()
            header = lines[0].split(",")
            before += [
                dict(zip(header, row, strict=True)) for row in csv.reader(lines[1:])
            ]
    now = read_filings(store)
    changed = [
        row["accession"]
        for row in before
        if row["form"] in ("8-K", "8-K/A")
        and {c: row[c] for c in OLD_COLUMNS}
        != {c: now.get(row["accession"], {}).get(c) for c in OLD_COLUMNS}
    ]
    if changed:
        problems.append(f"{len(changed)} rows of an 8-K changed, first {changed[0]}")
    new = [f for f in filings if f["form"] in NEW_FORMS]
    detail = (
        f"{len(days)} filing days from {FIRST_DAY} to {last_day}, each listed with "
        f"every form; {len(new)} filings of the 6-K and the 10-Q; {len(before)} rows "
        "stored at the approval checked, no 8-K changed"
    )
    return result(problems, detail)


# Criterion 3


def criterion_3(store) -> tuple[bool, str]:
    _, _, filings = backfill(store)
    tens = [
        f
        for f in filings
        if f["form"] in ("10-Q", "10-Q/A") and f["status"] in ("fetched", NOTHING_KEPT)
    ]
    long_6ks = [
        f for f in filings if f["form"] in ("6-K", "6-K/A") and f["main_characters"]
    ]
    problems = []
    for filing in tens + long_6ks:
        if not filing["main_characters"].isdigit():
            problems.append(
                f"{filing['accession']}: no characters of the main document"
            )
        elif int(filing["characters"]) > min(
            int(filing["main_characters"]), MAX_CHARACTERS
        ):
            problems.append(f"{filing['accession']}: more kept than allowed")
    for filing in long_6ks:
        if int(filing["main_characters"]) <= MAX_CHARACTERS:
            problems.append(
                f"{filing['accession']}: a short 6-K went through the filter"
            )
    others = [
        f
        for f in filings
        if f["form"] not in ("10-Q", "10-Q/A", "6-K", "6-K/A") and f["main_characters"]
    ]
    if others:
        problems.append(f"{len(others)} filings of other forms hold main_characters")
    return result(
        problems,
        f"{len(tens)} 10-Qs and {len(long_6ks)} long 6-Ks through the filter, each "
        f"with its characters before the filter and at most {MAX_CHARACTERS:,} kept",
    )


# Criteria 4 and 6


def numbers_file(heading: str, store) -> tuple[bool, str]:
    text = report.NUMBERS_PATH.read_text() if report.NUMBERS_PATH.exists() else ""
    problems = []
    if text != report.numbers_text(store):
        problems.append(f"{report.NUMBERS_PATH} is not what sources.report writes")
    if f"**{heading}" not in text:
        problems.append(f"it holds no line {heading}")
    line = next(
        (line for line in text.splitlines() if line.startswith(f"**{heading}")), ""
    )
    return result(problems, line.strip("*") or f"no line {heading}")


# Criterion 5


def criterion_5(store) -> tuple[bool, str]:
    _, _, filings = backfill(store)
    answers = {
        row["accession"]: row
        for row in read_answers(store, MODEL, checksum(INSTRUCTIONS_PATH.read_text()))
    }
    problems = []
    new = [f for f in filings if f["form"] in NEW_FORMS]
    for filing in new:
        answer = answers.get(filing["accession"])
        if filing["status"] in ("failed", NOTHING_KEPT):
            if not filing["reason"]:
                problems.append(f"{filing['accession']}: failed without a reason")
        elif answer is None:
            problems.append(f"{filing['accession']}: no answer")
        elif answer["status"] != "answered" and not answer["reason"]:
            problems.append(f"{filing['accession']}: answer failed without a reason")
    quoted = [
        answers[f["accession"]]
        for f in new
        if f["accession"] in answers and answers[f["accession"]]["quote_check"]
    ]
    found = sum(a["quote_check"] == "found" for a in quoted)
    detail = (
        f"{len(new)} filings of the 6-K and the 10-Q, each with an answer or a "
        f"failure with its reason; {found} of {len(quoted)} quotes found word for "
        "word in the text the model read, the others are not shown"
    )
    return result(problems, detail)


# Criterion 7


def criterion_7(store) -> tuple[bool, str]:
    reading = read_rows(READING_PATH)
    claude = {row["accession"]: row for row in read_rows(CLAUDE_LABELS_PATH)}
    _, _, filings = backfill(store)
    accessions = {f["accession"] for f in filings if f["form"] in NEW_FORMS}
    shown = {
        row["accession"]
        for row in read_answers(store, MODEL, checksum(INSTRUCTIONS_PATH.read_text()))
        if row["accession"] in accessions
        and row["status"] == "answered"
        and row["label"] in ("yes", "borderline")
    }
    problems = []
    listed_shown = {r["accession"] for r in reading if r["group"] == GROUP_SHOWN}
    if listed_shown != shown:
        problems.append("the list does not hold every new yes and borderline")
    drawn = [r for r in reading if r["group"] == GROUP_NO]
    if len(drawn) != DRAWN_NO or any(r["model_label"] != "no" for r in drawn):
        problems.append(f"the list does not hold {DRAWN_NO} answers no")
    unlabelled = [
        r["accession"]
        for r in reading
        if claude.get(r["accession"], {}).get("label") not in LABELS
    ]
    if unlabelled:
        problems.append(f"{len(unlabelled)} filings without Claude's label")
    same = sum(
        claude.get(r["accession"], {}).get("label") == r["model_label"] for r in reading
    )
    detail = (
        f"{len(listed_shown)} yes or borderline and {len(drawn)} no, each with "
        f"Claude's label; the same label in {same} of {len(reading)}"
    )
    return result(problems, detail)


# Criterion 10


def criterion_10(store) -> tuple[bool, str]:
    runs, _, _ = backfill(store)
    requests = read_rows(REQUESTS_PATH) + [
        {} for _ in range(sum(int(r["sec_requests"]) for r in runs))
    ]
    dollars = sum(float(r["cost"]) for r in runs)
    problems = []
    if len(requests) > MAX_SEC_REQUESTS:
        problems.append(f"{len(requests)} requests")
    if dollars > MAX_MODEL_DOLLARS:
        problems.append(f"{dollars:.2f} dollars for the model")
    caches = [
        c for c in (CACHE_FOLDER, COLLECTOR_CACHE) if c.exists() and any(c.iterdir())
    ]
    if caches:
        problems.append("a cache is not deleted: " + ", ".join(c.name for c in caches))
    paths = repository_files(ROOT)
    for ok, text in (no_contact_details(paths, ROOT), no_api_keys(paths, ROOT)):
        if not ok:
            problems.append(text)
    detail = (
        f"{dollars:.2f} of {MAX_MODEL_DOLLARS:.0f} dollars for the model, "
        f"{len(requests)} of {MAX_SEC_REQUESTS:,} requests to the SEC, the caches "
        f"{'are still there' if caches else 'are deleted'}, {len(paths)} files checked "
        "for keys and contact details. That no quote and no note names a person "
        "rests on the check for names and on Claude's reading"
    )
    return result(problems, detail)


def checked(store) -> list[tuple[str, tuple[bool, str]]]:
    return [
        ("1 T18 and T19 unchanged, the filter committed first", criterion_1()),
        ("2 every form of every day, no 8-K changed", criterion_2(store)),
        ("3 the 10-Qs through the filter", criterion_3(store)),
        ("4 T18 in the numbers file", numbers_file("T18:", store)),
        ("5 an answer for every new filing, the quotes", criterion_5(store)),
        ("6 T19 in the numbers file", numbers_file("T19:", store)),
        ("7 Claude's reading of the new rows", criterion_7(store)),
        ("10 the cost, the requests, the caches, no secret", criterion_10(store)),
    ]


def main() -> int:
    try:
        results = checked(open_store())
    except StoreError as problem:
        print(f"database: {problem} ... FAILED")
        return 1
    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {ending(ok)}")
    return exit_code(results)


if __name__ == "__main__":
    sys.exit(main())
