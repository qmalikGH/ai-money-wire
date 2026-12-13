"""Tests package 010 against criteria 1 to 5 and 7 of its spec.

Usage:
    python -m earlier.check

Reads the files in earlier/data/, the table earlier_deals of the database
(spec 014), docs/earlier-numbers.md, the spec and its history in git.
Criterion 6, the page, is checked by page.check. Prints one line per
criterion, ending in "ok" or "FAILED". The exit code is 1 if any criterion
failed. It needs SUPABASE_URL, and no key for the model.

What a program cannot check is said in the line: that a value names no
person rests on Claude's reading, recorded in earlier/data/names-read.csv.
"""

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from database.store import StoreError, open_store
from earlier import report
from earlier.files import (
    CACHE_FOLDER,
    CHECKS_PATH,
    DATA_FOLDER,
    LEDGER_PATH,
    LISTS,
    MAX_SEC_REQUESTS,
    NAMES_PATH,
    NUMBERS_PATH,
    PACKAGE_FOLDER,
    QUOTES_PATH,
    REQUESTS_PATH,
    SAMPLE_PATH,
    SOURCES_PATH,
    SPEC,
    TRACKER_PATH,
)
from earlier.merge import earlier_deals, read_copy, read_merges
from earlier.sample import draw
from extraction.check import (
    contact_detail_in,
    ending,
    exit_code,
    no_api_keys,
    no_contact_details,
    repository_files,
)

ROOT = PACKAGE_FOLDER.parent
SEC_HOSTS = {"www.sec.gov", "data.sec.gov", "efts.sec.gov"}
# The files a list may leave in earlier/data: its copy, and the files the
# package writes. A copy of any other list would be a new file here. The
# merged deals were deals.csv until spec 014 moved them into a table.
KNOWN_DATA_FILES = {
    "sources.csv",
    "ledger.csv",
    "tracker.csv",
    "merges.csv",
    "deals.csv",
    "sample.csv",
    "sample-checks.csv",
    "quote-checks.csv",
    "names-read.csv",
    "requests.csv",
}
COPIES = {"ledger": LEDGER_PATH, "tracker": TRACKER_PATH}
YES_NO = {"yes", "no"}
# What Claude wrote in names-read.csv for a value that names no person
NO_PERSON = "companies or a description, no person"
# A program that imports the SDK of the model
USES_MODEL = re.compile(r"^\s*(import|from)\s+anthropic\b", re.MULTILINE)


def read_csv(path: Path) -> list[dict]:
    return report.read_csv(path)


def result(problems: list[str], detail: str) -> tuple[bool, str]:
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def git(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout


def t17_part(spec: str) -> str:
    """The part "T17" of the spec, from its heading to the next heading."""
    found = re.search(r"^### T17.*?(?=^### |\Z)", spec, re.MULTILINE | re.DOTALL)
    return found.group(0) if found else ""


def approval_commit(spec_path: Path = SPEC) -> str | None:
    """The first commit in which the spec says "Status: approved"."""
    for commit in git("log", "--reverse", "--format=%H", "--", str(spec_path)).split():
        if "Status: approved" in git("show", f"{commit}:{spec_path}"):
            return commit
    return None


def first_commit_time(path: Path) -> datetime | None:
    times = git("log", "--diff-filter=A", "--format=%cI", "--", str(path)).split()
    return datetime.fromisoformat(times[-1]) if times else None


# Criterion 1


def criterion_1(store) -> tuple[bool, str]:
    problems = []
    try:
        commit = approval_commit()
        approved = git("show", f"{commit}:{SPEC}") if commit else ""
        drawn_at = first_commit_time(SAMPLE_PATH.relative_to(ROOT))
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False, "the history in git cannot be read"
    if commit is None:
        return False, "no commit sets the status to approved"
    now = t17_part((ROOT / SPEC).read_text())
    if not now or now != t17_part(approved):
        problems.append(f"T17 changed since {commit[:7]}")
    requests = read_csv(REQUESTS_PATH)
    first_request = min(datetime.fromisoformat(r["sent_at"]) for r in requests)
    if drawn_at is None or drawn_at >= first_request:
        problems.append("the sample was not committed before the first request")
    sampled = [row["deal"] for row in read_csv(SAMPLE_PATH)]
    if sampled != draw([row["deal"] for row in store.rows("earlier_deals")]):
        problems.append("sample.csv is not the draw with the seed of the spec")
    detail = (
        f"T17 as approved in {commit[:7]}; sample committed {drawn_at:%Y-%m-%d %H:%M}, "
        f"first request {first_request:%H:%M} UTC; the draw repeats"
        if drawn_at
        else "no commit adds the sample"
    )
    return result(problems, detail)


# Criterion 2


def criterion_2() -> tuple[bool, str]:
    problems = []
    sources = {row["list"]: row for row in read_csv(SOURCES_PATH)}
    for name, path in COPIES.items():
        source = sources.get(name)
        if source is None:
            problems.append(f"{name} not in sources.csv")
            continue
        if not source["address"].startswith("https://") or not source["read_at"]:
            problems.append(f"{name}: no address or date")
        if "CC BY" not in source["licence"]:
            problems.append(f"{name}: no licence that allows copying")
        head = path.read_text(encoding="utf-8").splitlines()[:2]
        if not head or LISTS[name]["name"] not in head[0] or "CC BY" not in head[1]:
            problems.append(f"{name}: the copy does not name the list and its licence")
    if set(sources) != set(COPIES):
        problems.append("sources.csv names other lists")
    others = {p.name for p in DATA_FOLDER.iterdir()} - KNOWN_DATA_FILES
    if others:
        problems.append("other files in earlier/data: " + ", ".join(sorted(others)))
    return result(
        problems, f"{len(sources)} lists, each with name, link, licence, date"
    )


# Criterion 3


def criterion_3(store) -> tuple[bool, str]:
    problems = []
    deals = store.rows("earlier_deals")
    merges = read_merges()
    again = earlier_deals(read_copy(LEDGER_PATH), read_copy(TRACKER_PATH), merges)
    if deals != again:
        problems.append(
            "the table earlier_deals is not what earlier.merge writes from the copies"
        )
    if any(not merge["reason"].strip() for merge in merges):
        problems.append("a merge without a reason")
    read = {row["value"]: row["reading"] for row in read_csv(NAMES_PATH)}
    values = {d[c] for d in deals for c in ("provider", "buyer", "financiers") if d[c]}
    unread = values - set(read)
    if unread:
        problems.append(f"{len(unread)} values not read by Claude")
    if any(reading != NO_PERSON for reading in read.values()):
        problems.append("a value names a person")
    if any(contact_detail_in(",".join(d.values())) for d in deals):
        problems.append("a row holds a contact detail")
    detail = (
        f"{len(deals)} deals, {len(merges)} merges; {len(values)} values of the "
        "parties, each read by Claude, none a person; no contact detail"
    )
    return result(problems, detail)


# Criterion 4


def check_problems(check: dict) -> list[str]:
    """What is wrong with one row of sample-checks.csv."""
    compared = [check[column] for column, _ in report.COMPARED]
    filing = [check[c] for c in ("address", "accession", "form", "filed", "quote")]
    if check["outcome"] == report.NO_FILING:
        return ["a filing for no filing found"] if any(filing + compared) else []
    problems = []
    if not all(filing):
        problems.append("the filing or the quote is missing")
    if not set(compared) <= YES_NO:
        problems.append("a comparison is not yes or no")
    agrees = all(value == "yes" for value in compared)
    if (check["outcome"] == report.AGREES) != agrees:
        problems.append("the outcome does not follow the comparisons")
    if check["outcome"] not in report.OUTCOMES:
        problems.append("an unknown outcome")
    return problems


def criterion_4() -> tuple[bool, str]:
    problems = []
    checks = read_csv(CHECKS_PATH)
    sampled = [row["deal"] for row in read_csv(SAMPLE_PATH)]
    if [check["deal"] for check in checks] != sampled:
        problems.append("sample-checks.csv does not hold the sample in its order")
    for check in checks:
        problems += [f"{check['deal']}: {p}" for p in check_problems(check)]
    quotes = {row["deal"]: row for row in read_csv(QUOTES_PATH)}
    with_quote = [check for check in checks if check["quote"]]
    for check in with_quote:
        found = quotes.get(check["deal"])
        if (
            found is None
            or found["address"] != check["address"]
            or found["quote_found"] != "yes"
            or not re.fullmatch(r"[0-9a-f]{64}", found["document_sha256"])
        ):
            problems.append(f"{check['deal']}: quote not found word for word")
    if len(quotes) != len(with_quote):
        problems.append("quote-checks.csv does not match the quotes")
    detail = (
        f"{len(checks)} deals with a result, {len(with_quote)} quotes found word "
        "for word in their filing"
    )
    return result(problems, detail)


# Criterion 5


def criterion_5(store) -> tuple[bool, str]:
    if not NUMBERS_PATH.exists():
        return False, f"{NUMBERS_PATH} is missing"
    same = (ROOT / NUMBERS_PATH).read_text() == report.numbers_text(store)
    t17 = report.t17(read_csv(CHECKS_PATH))
    detail = (
        f"{NUMBERS_PATH} is what earlier.report writes; T17: {t17['agrees']} of "
        f"{t17['with_filing']} agreed, {t17['percent']} %, band {t17['band']}"
    )
    return result([] if same else ["it differs from what the program writes"], detail)


# Criterion 7


def criterion_7() -> tuple[bool, str]:
    problems = []
    requests = read_csv(REQUESTS_PATH)
    if len(requests) > MAX_SEC_REQUESTS:
        problems.append(f"{len(requests)} requests")
    if any(request["host"] not in SEC_HOSTS for request in requests):
        problems.append("a request to a host that is not the SEC")
    cache_left = CACHE_FOLDER.exists() and any(CACHE_FOLDER.iterdir())
    if cache_left:
        problems.append("the cache is not deleted")
    programs = sorted(PACKAGE_FOLDER.glob("*.py"))
    if any(USES_MODEL.search(path.read_text()) for path in programs):
        problems.append("a program of the package uses the model")
    paths = repository_files(ROOT)
    for ok, detail in (no_contact_details(paths, ROOT), no_api_keys(paths, ROOT)):
        if not ok:
            problems.append(detail)
    detail = (
        f"{len(requests)} requests to the SEC of at most {MAX_SEC_REQUESTS}; "
        f"{len(programs)} programs of the package checked for the model; the cache "
        f"{'is still there' if cache_left else 'is deleted'}; {len(paths)} files "
        "checked for keys and contact details"
    )
    return result(problems, detail)


def main() -> int:
    try:
        store = open_store()
        results = [
            ("1 T17 unchanged, the sample drawn first", criterion_1(store)),
            ("2 the lists with name, link, licence and date", criterion_2()),
            ("3 one row per deal, the merges, no person", criterion_3(store)),
            ("4 a result for each deal of the sample", criterion_4()),
            ("5 the numbers file", criterion_5(store)),
            ("7 no model, the requests, the cache, no secret", criterion_7()),
        ]
    except StoreError as problem:
        print(f"database: {problem} ... FAILED")
        return 1
    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {ending(ok)}")
    return exit_code(results)


if __name__ == "__main__":
    sys.exit(main())
