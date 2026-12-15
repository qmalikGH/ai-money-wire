"""Tests the data of spec 004 against its criteria 2, 3, 4, 5, 6 and 8.

Usage:
    python -m extraction.check

Prints one line per rule, ending in "ok", "FAILED" or "not checked". The exit
code is 1 if any rule failed. Needs no network to the SEC and no key for
the model. It reads the answers of the filing days, the filings and the logs
from the database (spec 014), and the measurement set from its files.

Criterion 5 also says that each quote names a document of the cut, and that
its mark "found" or "not found" is right. The answer program checks that when
the answer comes. This program checks it again for every answer whose cut is
still in extraction/cache. At the end of the package the cache is deleted.
Then the line says how many answers it could not check again, and it ends in
"not checked" if it could check none of them (spec 006). A line that was not
checked does not fail the program.

Criterion 6 says that no stored quote names a person. No program finds every
name, so Claude reads every quote before it is committed (spec 004, "The
quote check"). This program checks the contact details and the keys.
"""

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from collector.check import seconds_within_runs
from collector.files import CACHE_FOLDER as COLLECTOR_CACHE_FOLDER
from database.store import StoreError, open_store
from extraction.answer import cut_in_a_cache
from extraction.files import (
    CACHE_FOLDER,
    DATA_FOLDER,
    INSTRUCTIONS_PATH,
    MEASUREMENT_SET_NAME,
    read_prices,
    read_rows,
)
from extraction.report import (
    chosen_model,
    model_results,
    read_measurement,
)
from labelled_set.quotes import MAX_QUOTE_WORDS
from source_check.check import EMAIL, PHONE, repeated_addresses, requests_per_run
from source_check.quotes import quote_is_in
from source_check.sec_client import requests_of

ROOT = Path(__file__).parent.parent
SPEC_PATH = ROOT / "specs" / "004-extraction.md"
RULE_PATH = ROOT / "docs" / "ai-deal-rule.md"

# A key for Anthropic's API starts with these letters
API_KEY = re.compile(r"sk-ant-[\w-]{20,}")
# Reserved for examples, so they reach nobody. The tests and .env.example use them.
EXAMPLE_EMAIL_DOMAIN = "@example.com"
FICTIONAL_PHONE = re.compile(r"555-01\d\d")
# The map of the start page (spec 016). Its tiles are compressed, so a search
# of its bytes finds nothing that it holds and, by chance, things that it does
# not hold: four "addresses" of seven letters. page.check searches the texts
# in its tiles instead (page/maptiles.py)
SEARCHED_IN_ITS_TILES = ROOT / "page" / "site" / "map" / "world.pmtiles"


# Criterion 2


def rule_in_instructions(instructions: str, rule: str) -> tuple[bool, str]:
    ok = rule.strip() in instructions
    return ok, f"{RULE_PATH.name} {'is' if ok else 'is not'} in them word for word"


def decided_readings(spec: str) -> list[str]:
    """The readings as the part "The instructions" of spec 004 gives them."""
    part = spec.split("### The instructions\n", 1)[1].split("\n### ", 1)[0]
    return [line.strip() for line in part.splitlines() if line.startswith("   - **")]


def readings_in_instructions(
    instructions: str, readings: list[str]
) -> tuple[bool, str]:
    """Each reading of the spec is one line of the instructions, word for word."""
    lines = instructions.splitlines()
    missing = [reading.split("**")[1] for reading in readings if reading not in lines]
    detail = (
        f"{len(readings) - len(missing)} of the {len(readings)} readings of the spec"
    )
    if missing:
        detail += ". Not word for word: " + ", ".join(missing)
    return bool(readings) and not missing, detail


def answers_carry_checksum(
    files: dict[str, list[dict]], instructions_checksum: str
) -> tuple[bool, str]:
    other = [
        f"{name} {row['accession']} {row['model']}"
        for name, rows in files.items()
        for row in rows
        if row["instructions"] != instructions_checksum
    ]
    count = sum(len(rows) for rows in files.values())
    detail = f"{count} answers in {len(files)} files, checksum {instructions_checksum}"
    if other:
        detail += ". Another checksum: " + "; ".join(other)
    return not other, detail


# Criteria 3 and 4


def models_to_measure(results: dict[str, dict]) -> list[str]:
    """Haiku first. If it does not pass T6, T7 and T8, Sonnet and Opus too (spec 004)."""
    if results.get("haiku", {}).get("passed"):
        return ["haiku"]
    return ["haiku", "sonnet", "opus"]


def waiting_filings(filings: list[dict], notes: list[dict]) -> set[str]:
    """The fetched filings of every day for which a batch is noted as sent.

    A note names its filings, for a filing day the day, for example
    "2026-12-10". Such a day is not complete yet: a filing of it may have no
    answer.
    """
    days = {note["filings"] for note in notes}
    return {
        row["accession"]
        for row in filings
        if row["day"] in days and row["status"] == "fetched"
    }


def answers_complete(
    accessions: list[str], rows: list[dict], model: str, may_wait=frozenset()
) -> tuple[bool, str]:
    """Each filing has one answer from the model, or is failed with a reason.

    A filing in `may_wait` may have no answer yet.
    """
    of_model = [row for row in rows if row["model"] == model]
    counts = Counter(row["accession"] for row in of_model)
    listed = set(accessions)
    missing = [a for a in accessions if a not in counts and a not in may_wait]
    problems = []
    if missing:
        problems.append(f"{len(missing)} without an answer, the first {missing[0]}")
    problems += [f"{a} more than once" for a, count in counts.items() if count > 1]
    problems += [f"{a} is not one of the filings" for a in counts if a not in listed]
    for row in of_model:
        if row["status"] not in ("answered", "failed"):
            problems.append(f"{row['accession']}: status {row['status']!r}")
        elif row["status"] == "failed" and not row["reason"]:
            problems.append(f"{row['accession']}: failed without a reason")
    failed = sum(row["status"] == "failed" for row in of_model)
    detail = (
        f"{model}: {len(accessions) - len(missing)} of {len(accessions)} filings, "
        f"{failed} of them failed"
    )
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


# Criterion 5

# The marks of a quote that is not stored (spec 004 and spec 006)
NOT_STORED = {
    "names a person": "a quote that names a person is stored",
    "too long": "a quote that is too long is stored",
}


def quote_problems(row: dict) -> list[str]:
    """What breaks the quote rules of criterion 5 in one stored answer."""
    label, quote = row["label"], row["quote"]
    if row["status"] == "failed":
        return ["a failed answer has a label or a quote"] if label or quote else []
    if label == "no":
        if quote or row["document"] or row["quote_check"]:
            return ['an answer "no" has a quote']
        return []
    if label not in ("yes", "borderline"):
        return [f"the label {label!r}"]
    problems = []
    if not row["document"]:
        problems.append("no document")
    if row["quote_check"] in NOT_STORED:
        if quote:
            problems.append(NOT_STORED[row["quote_check"]])
    elif row["quote_check"] not in ("found", "not found"):
        problems.append("not marked found or not found")
    elif not quote:
        problems.append("no quote")
    if len(quote.split()) > MAX_QUOTE_WORDS:
        problems.append(f"more than {MAX_QUOTE_WORDS} words")
    return problems


def quotes_follow_rules(files: dict[str, list[dict]]) -> tuple[bool, str]:
    problems = [
        f"{name} {row['accession']} {row['model']}: {problem}"
        for name, rows in files.items()
        for row in rows
        for problem in quote_problems(row)
    ]
    quoted = [
        row
        for rows in files.values()
        for row in rows
        if row["label"] in ("yes", "borderline")
    ]
    held_back = sum(row["quote_check"] == "names a person" for row in quoted)
    too_long = sum(row["quote_check"] == "too long" for row in quoted)
    detail = (
        f'{len(quoted)} answers "yes" or "borderline", {held_back} quotes taken out '
        f"because they name a person, {too_long} not stored because they are too long"
    )
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def quotes_against_cut(
    files: dict[str, list[dict]],
    cache_folder: Path = CACHE_FOLDER,
    collector_cache: Path | None = None,
) -> tuple[bool | None, str]:
    """The document is in the cut, and the mark found or not found is right.

    The cut is read from the cache of the extraction, or from the Collector's,
    which holds the filings of a daily run while it runs (spec 008). The
    result is None, not checked, when no cut of these answers is in a cache
    any more.
    """
    checked, not_cached, problems = 0, 0, []
    for name, rows in files.items():
        for row in rows:
            if row["quote_check"] not in ("found", "not found"):
                continue
            docs = cut_in_a_cache(row["accession"], (cache_folder, collector_cache))
            if docs is None:
                not_cached += 1
                continue
            checked += 1
            where = f"{name} {row['accession']} {row['model']}"
            in_document = [doc for doc in docs if doc.file_name == row["document"]]
            if not in_document:
                problems.append(f"{where}: the document is not in the cut")
            elif quote_is_in(row["quote"], in_document) != (
                row["quote_check"] == "found"
            ):
                problems.append(f"{where}: marked {row['quote_check']}, wrongly")
    detail = (
        f"{checked} checked against the cut, {not_cached} not, because their cut "
        "is no longer in the cache"
    )
    if checked == 0 and not_cached > 0:
        return None, detail
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


# Criterion 6


def repository_files(root: Path = ROOT) -> list[Path]:
    """The files git keeps, and the new ones it does not ignore."""
    names = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    return [root / name for name in names if (root / name).is_file()]


def lines_with(paths: list[Path], root: Path, finds) -> list[str]:
    """Where `finds` finds something, as file and line. Never what it found.
    The map file is searched in its tiles, by page.check."""
    where = []
    for path in paths:
        if path == SEARCHED_IN_ITS_TILES:
            continue
        text = path.read_text(errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            if finds(line):
                where.append(f"{path.relative_to(root)} line {number}")
    return where


def contact_detail_in(line: str) -> bool:
    emails = [
        found
        for found in EMAIL.findall(line)
        if not found.lower().endswith(EXAMPLE_EMAIL_DOMAIN)
    ]
    phones = [
        found for found in PHONE.findall(line) if not FICTIONAL_PHONE.search(found)
    ]
    return bool(emails or phones)


def searched(paths: list[Path], found: list[str]) -> str:
    """The detail of a search of the files: how many, and where it found something."""
    count = f"{len(paths)} files"
    if SEARCHED_IN_ITS_TILES in paths:
        count += " (the map file in its tiles, by page.check)"
    return count + ", " + ("none found" if not found else ", ".join(found))


def no_contact_details(paths: list[Path], root: Path = ROOT) -> tuple[bool, str]:
    found = lines_with(paths, root, contact_detail_in)
    return not found, searched(paths, found)


def no_api_keys(paths: list[Path], root: Path = ROOT) -> tuple[bool, str]:
    found = lines_with(paths, root, API_KEY.search)
    return not found, searched(paths, found)


# Criterion 8


def run_log_matches(runs: list[dict], request_log: list[dict]) -> tuple[bool, str]:
    """One row per run, and its requests to the SEC match the request log."""
    sent = Counter(row["run"] for row in request_log)
    names = [row["run"] for row in runs]
    problems = []
    if len(names) != len(set(names)):
        problems.append("a run has more than one row")
    for row in runs:
        if int(row["sec_requests"]) != sent[row["run"]]:
            problems.append(
                f"{row['run']}: {row['sec_requests']} requests in the run log, "
                f"{sent[row['run']]} in the request log"
            )
    without_row = [run for run in sent if run not in names]
    if without_row:
        problems.append(f"runs without a row in the run log: {without_row}")
    detail = f"{len(runs)} runs"
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def ending(ok: bool | None) -> str:
    """How the line of a rule ends. None means the rule could not be checked."""
    if ok is None:
        return "not checked"
    return "ok" if ok else "FAILED"


def exit_code(results: list[tuple[str, tuple[bool | None, str]]]) -> int:
    """1 if a rule failed. A rule that could not be checked does not fail."""
    return 1 if any(ok is False for _, (ok, _) in results) else 0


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
    instructions = INSTRUCTIONS_PATH.read_text()
    measurement = read_measurement()
    model_result = model_results(measurement, read_prices())
    # The answers of the measurement set and those of the filing days
    files = {
        MEASUREMENT_SET_NAME: read_rows(DATA_FOLDER / MEASUREMENT_SET_NAME),
        "the table answers": store.rows("answers"),
    }
    results = [
        ("2 the rule", rule_in_instructions(instructions, RULE_PATH.read_text())),
        (
            "2 the readings",
            readings_in_instructions(
                instructions, decided_readings(SPEC_PATH.read_text())
            ),
        ),
        (
            "2 checksum of every answer",
            answers_carry_checksum(files, measurement["instructions"]),
        ),
    ]

    for model in models_to_measure(model_result):
        rows = measurement["answers"].get(model, [])
        results.append(
            (
                "3 measurement set",
                answers_complete(measurement["accessions"], rows, model),
            )
        )

    # Every filing day the Collector stored, not only the four of spec 004
    of_days = [
        row
        for row in files["the table answers"]
        if row["instructions"] == measurement["instructions"]
    ]
    chosen = chosen_model(model_result)
    if chosen:
        filings = store.rows("filings")
        accessions = [row["accession"] for row in filings if row["status"] == "fetched"]
        # A batch that was sent and not answered yet is noted in the table
        # pending_batches. The filings of its day may have no answer yet.
        waiting = waiting_filings(filings, store.rows("pending_batches"))
        results.append(
            (
                "4 the filing days",
                answers_complete(accessions, of_days, chosen, may_wait=waiting),
            )
        )
        if waiting:
            results.append(
                (
                    "4 filings of days that wait for the answers of a batch",
                    (True, f"{len(waiting)}"),
                )
            )
    else:
        results.append(
            (
                "4 the filing days",
                (
                    not of_days,
                    "no model chosen, "
                    + ("no answers" if not of_days else f"but {len(of_days)} answers"),
                ),
            )
        )

    results.append(("5 quote rules", quotes_follow_rules(files)))
    results.append(
        (
            "5 quotes against the cut",
            quotes_against_cut(files, collector_cache=COLLECTOR_CACHE_FOLDER),
        )
    )

    paths = repository_files()
    results.append(
        ("6 no e-mail address or telephone number", no_contact_details(paths))
    )
    results.append(("6 no key for the API", no_api_keys(paths)))

    # The requests of the answer program. The table holds those of every program
    request_log = requests_of(store, ("answer",))
    runs = store.rows("answer_runs")
    if request_log:
        results.append(("8 requests per run", requests_per_run(request_log)))
        results.append(("8 seconds between requests", seconds_within_runs(request_log)))
        results.append(("8 address twice in one run", repeated_addresses(request_log)))
    else:
        results.append(("8 requests", (False, "the request log is missing")))
    results.append(("8 run log", run_log_matches(runs, request_log)))
    return results


if __name__ == "__main__":
    sys.exit(main())
