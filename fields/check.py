"""Tests the files of spec 009 against its criteria 1 to 7, 12 and 13.

Usage:
    python -m fields.check

Prints one line per rule, ending in "ok", "FAILED" or "not checked". The exit
code is 1 if any rule failed. Needs no network and no key.

Some rules are about the order of commits: the thresholds were approved
before anything was measured, and the reference was committed before a model
answered for the test set. For these the program reads the history of git.
Where the history is not there, as on the machine that runs the checks at
GitHub, these lines end in "not checked".

Criterion 3 says that every stored quote stands word for word in the
document it names. The program that stores an answer compares the two, and
the tests cover that. The filings are not kept, so this program looks at what
was stored: a value with a quote is stored only where that comparison said
"found".

Criterion 4 says that no stored quote names a person. For the rows of the
page, a model is asked about every quote and every name of another party,
and this program looks for the rows of that check in its log. The answers of
the measurement are not shown on the page and went through no such check:
Claude read each of their quotes and names before they were committed, as in
package 004. No program can check that, so its line ends in "not checked".

Criteria 8 to 11 are checked by `python -m page.check` and by the tests.
"""

import csv
import io
import sys
from pathlib import Path

from collector.check import seconds_within_runs
from collector.files import read_rows
from daily.check import csv_rows, log_holds_no_quote
from extraction.answer import READ_IN_PART
from extraction.check import ending, exit_code
from extraction.files import DATA_FOLDER as EXTRACTION_DATA_FOLDER
from extraction.files import checksum
from extraction.files import spent_in_month as labels_spent_in_month
from extraction.names import NO_PERSON
from fields import party_measure, report, second_reading
from fields.answer import ANSWERED, FOUND
from fields.files import (
    CACHE_FOLDER,
    DATA_FOLDER,
    FOR_INSTRUCTIONS,
    FOR_TEST,
    INSTRUCTIONS_PATH,
    NAME_CHECK_LOG_NAME,
    REFERENCE_PATH,
    REQUEST_LOG_PATH,
    SETS_ANSWERS_NAME,
    SETS_PATH,
    spent_in_month,
)
from fields.sets import FIRST_DAY, LAST_DAY
from fields.values import (
    AN_INDIVIDUAL,
    FIELDS,
    FURTHER,
    NOT_STATED,
    VALUE_COLUMNS,
    WITHOUT_QUOTE,
    field_problem,
    value_of,
    value_problem,
)
from fresh_sample.check import (
    cache_is_empty,
    git,
    history_is_here,
    is_older,
    part_of,
    result,
    versions,
)
from source_check.check import repeated_addresses

ROOT = Path(__file__).parent.parent
SPEC = "specs/009-fields-and-their-quality.md"
# The parts of the spec that stay fixed once it is approved (criterion 1)
FIXED_PARTS = (
    "T13: is a field right",
    "T14: do the quotes stand in the filing",
    "T15: the missed deals",
    "T16: no person in a field",
)
DEFINITIONS = "docs/fields.md"
REFERENCE = "fields/data/reference.csv"
SETS_ANSWERS = f"fields/data/{SETS_ANSWERS_NAME}"
PARTY_SETS = f"fields/data/{party_measure.SETS_NAME}"
PARTY_RESULTS = f"fields/data/{party_measure.RESULTS_NAME}"
LABELS = f"fields/data/{second_reading.LABELS_NAME}"
FILINGS = "collector/data/filings-2026-12.csv"
ANSWERS = "extraction/data/answers-2026-12.csv"

TEST_ROWS = 71
# The one filing whose answer may change in this package: it is too long
# for the model and is read in part (criteria 11 and 12)
READ_IN_PART_FILING = "0001193805-26-001582"
# The budget of the daily run for one month, and the month of this package
MONTHLY_BUDGET = 15.0
MONTH = "2026-12"


# Criterion 1


def approval(root: Path) -> tuple[str, str] | None:
    """The first commit that holds the spec as approved, and the spec in it."""
    for commit, text in versions(root, SPEC):
        if "\nStatus: approved\n" in text:
            return commit, text
    return None


def spec_unchanged(root: Path) -> tuple[bool | None, str]:
    """The parts T13 to T16 are as in the commit that approved the spec."""
    if not history_is_here(root):
        return None, "the history of git is not here"
    approved = approval(root)
    if not approved:
        return False, "no commit approves the spec"
    commit, text = approved
    now = (root / SPEC).read_text()
    problems = [
        f'"{heading}" changed after the approval'
        for heading in FIXED_PARTS
        if not part_of(text, heading) or part_of(text, heading) != part_of(now, heading)
    ]
    return result(
        problems, f"approved in {commit[:7]}, {len(FIXED_PARTS)} parts compared"
    )


def first_test_answers(root: Path, test: set[str]) -> str | None:
    """The first commit whose answers of the sets hold a filing of the test set."""
    for commit, text in versions(root, SETS_ANSWERS):
        if any(line.split(",")[0] in test for line in csv_rows(text)):
            return commit
    return None


def before_the_first_request(root: Path, test: set[str]) -> tuple[bool | None, str]:
    """The definitions and the reference were committed before a model answered
    for the test set, and did not change since."""
    if not history_is_here(root):
        return None, "the history of git is not here"
    last = {}
    for path in (DEFINITIONS, REFERENCE):
        of_file = versions(root, path)
        if not of_file:
            return False, f"no commit holds {path}"
        last[path] = of_file[-1][0]
    first = first_test_answers(root, test)
    if first is None:
        return None, "no model has answered for the test set yet"
    problems = [
        f"{path} changed in {commit[:7]}"
        for path, commit in last.items()
        if not is_older(root, commit, first)
    ]
    detail = (
        f"the definitions last changed in {last[DEFINITIONS][:7]}, the reference "
        f"in {last[REFERENCE][:7]}, the first answers for the test set came in "
        f"{first[:7]}"
    )
    return result(problems, detail)


def party_sets_before_verdicts(root: Path) -> tuple[bool | None, str]:
    """The two sets of T16 were committed before the first verdict, and not changed since."""
    if not history_is_here(root):
        return None, "the history of git is not here"
    sets, measured = versions(root, PARTY_SETS), versions(root, PARTY_RESULTS)
    if not sets:
        return False, "no commit holds the sets of T16"
    if not measured:
        return None, "T16 is not measured yet"
    problems = []
    if not is_older(root, sets[0][0], measured[0][0]):
        problems.append("the sets are not older than the first verdicts")
    if len(sets) > 1:
        problems.append(f"the sets changed in {sets[-1][0][:7]}")
    detail = f"sets in {sets[0][0][:7]}, first verdicts in {measured[0][0][:7]}"
    return result(problems, detail)


def instructions_unchanged(
    sets_answers: list[dict], page_fields: list[dict], test: set[str], now: str
) -> tuple[bool | None, str]:
    """Every answer for the test set and for a row of the page was given with
    the instructions as they stand now."""
    of_test = [row for row in sets_answers if row["accession"] in test]
    if not of_test:
        return None, "no model has answered for the test set yet"
    rows = of_test + page_fields
    others = sorted({row["instructions"] for row in rows} - {now})
    problems = [f"answers with the instructions {other}" for other in others]
    detail = (
        f"{len(of_test)} answers for the test set and {len(page_fields)} for "
        f"rows of the page, the instructions now are {now}"
    )
    return result(problems, detail)


# Criterion 2


def stored_fields(row: dict) -> list[str]:
    """The fields of an answer that hold a value."""
    return [
        field for field in FIELDS if any(row[column] for column in VALUE_COLUMNS[field])
    ]


def values_allowed(
    reference: list[dict], answers: dict[str, list[dict]]
) -> tuple[bool, str]:
    """Every stored field holds a value that docs/fields.md allows."""
    problems = []
    for row in reference:
        problem = value_problem(row)
        if problem:
            problems.append(f"the reference, {row['accession']}: {problem}")
    count = len(reference) * len(FIELDS)
    for name, rows in answers.items():
        for row in rows:
            where = f"{name} {row['accession']} {row['model']}"
            if row["state"] != ANSWERED:
                if stored_fields(row):
                    problems.append(f"{where}: a failed answer with a value")
                continue
            for field in stored_fields(row):
                count += 1
                problem = field_problem(row, field)
                if problem:
                    problems.append(f"{where}: {problem}")
            if row["further_agreements"] not in (*FURTHER, ""):
                problems.append(f"{where}: the mark for further agreements")
    return result(problems, f"{count} stored fields, each with an allowed value")


# Criterion 3


def needs_quote(row: dict, field: str) -> bool:
    return value_of(row, field) not in WITHOUT_QUOTE[field]


def values_have_found_quotes(
    reference: list[dict], answers: dict[str, list[dict]]
) -> tuple[bool, str]:
    """A value that needs a quote has one, and for an answer the program found it.

    A field of an answer whose check says anything but "found" holds nothing.
    """
    problems = []
    for row in reference:
        for field in FIELDS:
            has = row[f"{field}_quote"] and row[f"{field}_document"]
            if needs_quote(row, field) and not has:
                problems.append(f"the reference, {row['accession']}: {field}")
    with_quote, without, held_back = 0, 0, 0
    for name, rows in answers.items():
        for row in rows:
            where = f"{name} {row['accession']} {row['model']}"
            for field in FIELDS:
                check = row[f"{field}_check"]
                stored = field in stored_fields(row)
                if check not in (FOUND, ""):
                    held_back += 1
                    if stored or row[f"{field}_quote"]:
                        problems.append(f'{where}: {field} is stored, "{check}"')
                elif stored and needs_quote(row, field):
                    with_quote += 1
                    has = row[f"{field}_quote"] and row[f"{field}_document"]
                    if check != FOUND or not has:
                        problems.append(f"{where}: {field} without a found quote")
                elif stored:
                    without += 1
                    if row[f"{field}_quote"]:
                        problems.append(f"{where}: {field} has a quote and needs none")
    detail = (
        f"{with_quote} values of answers with a quote the program found, "
        f"{without} that need none, {held_back} not stored because their quote "
        "did not pass"
    )
    return result(problems, detail)


# Criterion 4


def quotes_of(row: dict) -> set[str]:
    """The quotes an answer stores. One quote may serve several fields."""
    return {row[f"{field}_quote"] for field in FIELDS if row[f"{field}_quote"]}


def is_a_name(party: str) -> bool:
    return bool(party) and party not in (NOT_STATED, AN_INDIVIDUAL)


def page_fields_passed_the_check(
    page_fields: list[dict], checks: list[dict]
) -> tuple[bool, str]:
    """Every quote and every name of a row of the page has a check that found no person.

    The log holds no quote, so the rows are counted for each filing: one for
    each quote, and one for the name of the other party.
    """
    passed: dict[str, int] = {}
    for row in checks:
        if row["verdict"] == NO_PERSON:
            passed[row["accession"]] = passed.get(row["accession"], 0) + 1
    problems, needed_in_all = [], 0
    for row in page_fields:
        needed = len(quotes_of(row)) + is_a_name(row["other_party"])
        needed_in_all += needed
        if passed.get(row["accession"], 0) < needed:
            problems.append(
                f"{row['accession']}: {needed} quotes and names, "
                f"{passed.get(row['accession'], 0)} passed checks"
            )
    detail = (
        f"{len(page_fields)} rows of the page with {needed_in_all} quotes and "
        f"names, {len(checks)} checks in the log"
    )
    return result(problems, detail)


def measurement_was_read(sets_answers: list[dict]) -> tuple[None, str]:
    """The quotes of the measurement went through no program. See the top of this file."""
    quotes = sum(len(quotes_of(row)) for row in sets_answers)
    return None, (
        f"{quotes} quotes of {len(sets_answers)} answers of the measurement: read "
        "by Claude before the commit, no program checks that"
    )


# Criterion 5


def reference_and_sets(
    sets: list[dict], reference: list[dict], counted: int | None
) -> tuple[bool, str]:
    """The reference holds each filing of the sets once, and T13 counts the test set."""
    listed = [row["accession"] for row in sets]
    recorded = [row["accession"] for row in reference]
    uses = [row["use"] for row in sets]
    problems = []
    if sorted(listed) != sorted(recorded) or len(set(listed)) != len(listed):
        problems.append("the reference does not hold each filing of the sets once")
    other = sorted(set(uses) - {FOR_INSTRUCTIONS, FOR_TEST})
    if other:
        problems.append(f"a filing is for {other}")
    if uses.count(FOR_TEST) != TEST_ROWS:
        problems.append(f"the test set does not have {TEST_ROWS} filings")
    if counted is not None and counted != uses.count(FOR_TEST):
        problems.append(f"the numbers of T13 count {counted} rows")
    detail = (
        f"{len(recorded)} filings: {uses.count(FOR_INSTRUCTIONS)} for the "
        f"instructions, {uses.count(FOR_TEST)} for the test"
    )
    return result(problems, detail)


# Criterion 6


def numbers_are_the_report(numbers: str, written: str) -> tuple[bool, str]:
    """docs/fields-numbers.md is what the program writes, and no part waits."""
    problems = []
    if numbers != written:
        problems.append("the file is not what the report writes from the files")
    waiting = written.count(report.NOT_YET)
    if waiting:
        problems.append(f"{waiting} parts are not measured yet")
    return result(
        problems, "docs/fields-numbers.md compared with what the report writes"
    )


# Criterion 7


def first_request_said_no(answers: list[dict], filings: list[dict]) -> list[str]:
    """The filings of 2026-12-01 to 12-11 that the first request answered "no".

    The filing read in part is left out: its answer came in this package,
    after the second reading, and is for the beginning of the filing only.
    """
    label_instructions = checksum(second_reading.LABEL_INSTRUCTIONS_PATH.read_text())
    rows = second_reading.answers_no(
        [row for row in answers if row["reason"] != READ_IN_PART],
        filings,
        label_instructions,
    )
    return [row["accession"] for row in rows]


def second_reading_complete(
    said_no: list[str], listed: list[dict], second: list[dict]
) -> tuple[bool | None, str]:
    """Every "no" was looked at, and every one with an AI word has a second answer."""
    if not listed:
        return None, "the second reading is not measured yet"
    if not second:
        return None, f'{len(said_no)} answers "no" listed, none read a second time yet'
    by_accession = {row["accession"]: row for row in listed}
    problems = []
    not_listed = [a for a in said_no if a not in by_accession]
    if not_listed:
        problems.append(f'{len(not_listed)} answers "no" are not in the list')
    not_fetched = [row for row in listed if row["ai_word"] not in ("yes", "no")]
    if not_fetched:
        problems.append(f"{len(not_fetched)} filings could not be fetched")
    with_word = [row["accession"] for row in listed if row["ai_word"] == "yes"]
    answered = {row["accession"] for row in second if row["status"] == "answered"}
    waiting = [a for a in with_word if a not in answered]
    if waiting:
        problems.append(f"{len(waiting)} filings with an AI word have no answer")
    detail = (
        f'{len(said_no)} answers "no", {len(with_word)} of them with an AI word, '
        f"{len(answered)} read a second time"
    )
    return result(problems, detail)


def labels_as_given(
    root: Path, second: list[dict], labels: list[dict]
) -> tuple[bool | None, str]:
    """Q labelled every filing the second reading calls "yes", and no label changed."""
    if not second:
        return None, "the second reading is not measured yet"
    said_yes = [row["accession"] for row in second if row["label"] == "yes"]
    by_q = {row["accession"]: row["label"] for row in labels}
    problems = [f"{a}: not labelled" for a in said_yes if a not in by_q]
    problems += [
        f"{accession}: the label {label!r}"
        for accession, label in by_q.items()
        if label not in ("yes", "borderline", "no")
    ]
    problems += [f'{a}: labelled, and no "yes"' for a in by_q if a not in said_yes]
    detail = f'{len(said_yes)} filings called "yes", {len(by_q)} labelled by Q'
    if not said_yes or problems:
        return result(problems, detail)
    if not history_is_here(root):
        return None, detail + ". The history of git is not here"
    stored: dict[str, str] = {}
    of_labels = versions(root, LABELS)
    for commit, text in of_labels:
        for line in csv_rows(text):
            accession, label = line.split(",")
            if stored.get(accession, label) != label:
                problems.append(f"{commit[:7]} changed the label of {accession}")
            stored[accession] = label
    return result(problems, detail + f", {len(of_labels)} commits of the labels")


# Criterion 12


def as_before(root: Path, commit: str, path: str, of_days) -> list[str]:
    """The rows of the days as they stand now, with the columns the file had at
    the commit, and only the filings it held then.

    Spec 011 added a column to the files of filings, and the 6-Ks and 10-Qs of
    these days. Neither changes a row that was there.
    """
    old = git(root, "show", f"{commit}:{path}").splitlines()
    header = old[0].split(",")
    held = {line.split(",")[1] for line in of_days(old[1:])}
    with (root / path).open(newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["accession"] in held]
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    for row in rows:
        writer.writerow([row[column] for column in header])
    return of_days(out.getvalue().splitlines())


def earlier_rows_untouched(root: Path) -> tuple[bool | None, str]:
    """No filing and no answer of 2026-12-01 to 12-11 changed since the spec
    was approved, except the answer of the filing read in part."""
    if not history_is_here(root):
        return None, "the history of git is not here"
    approved = approval(root)
    if not approved:
        return False, "no commit approves the spec"
    before = approved[0]

    def of_days(lines: list[str]) -> list[str]:
        return [line for line in lines if FIRST_DAY <= line[:10] <= LAST_DAY]

    filings_before = of_days(csv_rows(git(root, "show", f"{before}:{FILINGS}")))
    # A row of the answers starts with its accession number, a row of the
    # filings with its day and then the accession number
    accessions = tuple(
        accession
        for accession in (line.split(",")[1] for line in filings_before)
        if accession != READ_IN_PART_FILING
    )

    def of_filings(lines: list[str]) -> list[str]:
        return [line for line in lines if line.startswith(accessions)]

    answers_before = of_filings(csv_rows(git(root, "show", f"{before}:{ANSWERS}")))
    problems = []
    if as_before(root, before, FILINGS, of_days) != filings_before:
        problems.append("a filing of these days changed")
    if of_filings(csv_rows((root / ANSWERS).read_text())) != answers_before:
        problems.append("an answer of these days changed")
    detail = (
        f"{len(filings_before)} filings and {len(answers_before)} answers of "
        f"{FIRST_DAY} to {LAST_DAY}, as in {before[:7]}"
    )
    return result(problems, detail)


# Criterion 13


def package_within_budget(data_folder: Path = DATA_FOLDER) -> tuple[bool, str]:
    dollars = report.package_cost(data_folder)
    ok = dollars <= report.BUDGET_DOLLARS
    return ok, f"{dollars:.2f} of at most {report.BUDGET_DOLLARS:.0f} dollars"


def month_within_budget(
    data_folder: Path = DATA_FOLDER, extraction_folder: Path = EXTRACTION_DATA_FOLDER
) -> tuple[bool, str]:
    """What the daily run counts for the month: the labels and the fields."""
    labels = labels_spent_in_month(MONTH, extraction_folder)
    fields = spent_in_month(MONTH, data_folder)
    ok = labels + fields <= MONTHLY_BUDGET
    return ok, (
        f"{MONTH}: {labels:.2f} dollars for the labels and {fields:.2f} for the "
        f"fields of the rows, of at most {MONTHLY_BUDGET:.0f}"
    )


def main() -> int:
    sets = read_rows(SETS_PATH)
    reference = read_rows(REFERENCE_PATH)
    test = {row["accession"] for row in sets if row["use"] == FOR_TEST}
    sets_answers = read_rows(DATA_FOLDER / SETS_ANSWERS_NAME)
    page_files = {
        path.name: read_rows(path) for path in sorted(DATA_FOLDER.glob("fields-*.csv"))
    }
    page_fields = [row for rows in page_files.values() for row in rows]
    answers = {SETS_ANSWERS_NAME: sets_answers, **page_files}
    check_log = DATA_FOLDER / NAME_CHECK_LOG_NAME
    quotes = sorted({quote for row in page_fields for quote in quotes_of(row)})
    numbers = report.field_numbers()
    listed = read_rows(DATA_FOLDER / second_reading.LIST_NAME)
    second = read_rows(DATA_FOLDER / second_reading.ANSWERS_NAME)
    labels = read_rows(DATA_FOLDER / second_reading.LABELS_NAME)
    said_no = first_request_said_no(
        read_rows(ROOT / ANSWERS), read_rows(ROOT / FILINGS)
    )
    log = read_rows(REQUEST_LOG_PATH)

    results = [
        ("1 the thresholds as approved", spec_unchanged(ROOT)),
        (
            "1 the definitions and the reference before the first request",
            before_the_first_request(ROOT, test),
        ),
        (
            "1 the sets of T16 before the first verdict",
            party_sets_before_verdicts(ROOT),
        ),
        (
            "1 the instructions since the first request",
            instructions_unchanged(
                sets_answers, page_fields, test, checksum(INSTRUCTIONS_PATH.read_text())
            ),
        ),
        ("2 the values of the fields", values_allowed(reference, answers)),
        ("3 a quote for every value", values_have_found_quotes(reference, answers)),
        (
            "4 the rows of the page passed the check for names",
            page_fields_passed_the_check(page_fields, read_rows(check_log)),
        ),
        (
            "4 the log of the check",
            log_holds_no_quote(
                check_log.read_text() if check_log.exists() else "", quotes
            ),
        ),
        ("4 the quotes of the measurement", measurement_was_read(sets_answers)),
        (
            "5 the reference and its sets",
            reference_and_sets(sets, reference, numbers["rows"] if numbers else None),
        ),
        (
            "6 the numbers file",
            numbers_are_the_report(
                (ROOT / report.NUMBERS_PATH).read_text(), report.build_report()
            ),
        ),
        ("7 the second reading", second_reading_complete(said_no, listed, second)),
        ("7 the labels of Q", labels_as_given(ROOT, second, labels)),
        ("12 the rows of the earlier days", earlier_rows_untouched(ROOT)),
        ("13 the cost of the package", package_within_budget()),
        ("13 the budget of the daily run", month_within_budget()),
        ("14 one second between requests", seconds_within_runs(log)),
        ("14 no address fetched twice in a run", repeated_addresses(log)),
        ("14 the cache", cache_is_empty(CACHE_FOLDER)),
    ]
    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {ending(ok)}")
    return exit_code(results)


if __name__ == "__main__":
    sys.exit(main())
