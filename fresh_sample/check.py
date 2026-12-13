"""Tests the files of spec 007 against its criteria 1 to 6 and 11.

Usage:
    python -m fresh_sample.check

Prints one line per rule, ending in "ok", "FAILED" or "not checked". The exit
code is 1 if any rule failed. Reads the answers and the filings from the
database (spec 014), so it needs SUPABASE_URL, and the key of the database
where no proxy puts it in.

Criteria 1, 4 and 5 are about the order of commits: the spec was approved
before the list existed, every first label was stored before anything was
compared, and no label changed after its commit. For these the program reads
the history of git. Where the history is not there, as on the machine that
runs the checks at GitHub, these lines end in "not checked".

Criterion 8 is checked by `python -m page.check`, and criterion 9 by the tests.
"""

import re
import subprocess
import sys
from pathlib import Path

from collector.check import seconds_within_runs
from database.store import StoreError, open_store
from extraction.check import ending, exit_code
from fresh_sample import draw, report
from fresh_sample.files import (
    CACHE_FOLDER,
    CUT_PATH,
    LABELS_Q_PATH,
    LIST_PATH,
    MAX_REQUESTS,
    REQUEST_LOG_PATH,
    SAMPLE_PATH,
    read_rows,
)
from fresh_sample.second_look import differences, model_answers
from source_check.check import repeated_addresses

ROOT = Path(__file__).parent.parent
SPEC = "specs/007-fresh-sample-and-walkthrough.md"
LIST = "docs/fresh-sample-list.md"
LABELS = "fresh_sample/data/labels_q.csv"
NUMBERS = "docs/fresh-sample-numbers.md"
RESULTS = "docs/fresh-sample.md"
# The parts of the spec that stay fixed once it is approved (criterion 1)
FIXED_PARTS = ("The sample", "How Q hands in his labels", "Thresholds")
SEC = "https://www.sec.gov/"


def result(problems: list[str], detail: str) -> tuple[bool, str]:
    """A line of the check: ok without problems, else the problems after the detail."""
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


# Reading the history


def git(root: Path, *args: str) -> str:
    """What a git command prints, run in the repository at root."""
    done = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=True
    )
    return done.stdout


def history_is_here(root: Path) -> bool:
    """False in a copy that holds only the newest commit, as GitHub's checks make it."""
    return git(root, "rev-parse", "--is-shallow-repository").strip() == "false"


def versions(root: Path, path: str) -> list[tuple[str, str]]:
    """Every commit that changed the file, oldest first, with the file's text in it."""
    commits = git(root, "log", "--reverse", "--format=%H", "--", path).split()
    return [(commit, git(root, "show", f"{commit}:{path}")) for commit in commits]


def is_older(root: Path, older: str, newer: str) -> bool:
    """True if the second commit was built on the first."""
    if older == newer:
        return False
    found = subprocess.run(
        ["git", "merge-base", "--is-ancestor", older, newer], cwd=root, check=False
    )
    return found.returncode == 0


def holds_file(root: Path, commit: str, path: str) -> bool:
    return bool(git(root, "ls-tree", "--name-only", commit, "--", path).strip())


def labels_in(text: str) -> dict[str, tuple[str, str]]:
    """The first label and the label after the second look of each filing in a
    version of the label file, by accession number."""
    lines = [line.split(",") for line in text.splitlines()[1:] if line]
    return {accession: (first, second) for _, accession, first, second in lines}


# Criterion 1


def part_of(text: str, heading: str) -> str:
    """A part of "Decisions needed": from its heading to the next heading."""
    after = text.split(f"\n### {heading}\n", 1)
    return re.split(r"\n##+ ", after[1], maxsplit=1)[0] if len(after) == 2 else ""


def spec_unchanged(root: Path) -> tuple[bool | None, str]:
    """Criterion 1: the fixed parts are as approved, and approved before the list."""
    if not history_is_here(root):
        return None, "the history of git is not here"
    approved = [
        (commit, text)
        for commit, text in versions(root, SPEC)
        if "\nStatus: approved\n" in text
    ]
    listed = versions(root, LIST)
    if not approved or not listed:
        return False, "no commit approves the spec, or none holds the list"
    commit, text = approved[0]
    now = (root / SPEC).read_text()
    problems = [
        f'"{heading}" changed after the approval'
        for heading in FIXED_PARTS
        if not part_of(text, heading) or part_of(text, heading) != part_of(now, heading)
    ]
    if not is_older(root, commit, listed[0][0]):
        problems.append("the list is not newer than the approval")
    detail = (
        f"approved in {commit[:7]}, the list came in {listed[0][0][:7]}, "
        f"{len(FIXED_PARTS)} parts compared"
    )
    return result(problems, detail)


# Criterion 2


def sample_is_the_draw(
    sample: list[dict], cut: list[dict], answers: list[dict], filings: dict
) -> tuple[bool, str]:
    """Criterion 2: drawn again from the stored looks, the sample is the same."""
    looks = {row["accession"]: row for row in cut}
    again = draw.draw(answers, filings, lambda accession: looks[accession])
    same = [{key: str(value) for key, value in row.items()} for row in again] == sample
    groups = [row["group"] for row in sample]
    detail = (
        f"{len(sample)} filings: {groups.count(draw.ROW)} rows of the page, "
        f'{groups.count(draw.NO_WITH)} "no" with an AI word, '
        f"{groups.count(draw.NO_WITHOUT)} without"
    )
    return result([] if same else ["drawn again, the sample differs"], detail)


# Criterion 3


def list_says_nothing(
    text: str, sample: list[dict], cut: list[dict], answers: dict[str, dict]
) -> tuple[bool, str]:
    """Criterion 3: the list is what the program writes, and tells nothing of the model."""
    looks = {row["accession"]: row for row in cut}
    problems = []
    if text != draw.list_page(sample, looks):
        problems.append("the list is not what the program writes from the sample")
    addresses = re.findall(r"\]\((https?://[^)]+)\)", text)
    problems += [f"a link to {a}" for a in addresses if not a.startswith(SEC)]
    quotes = [answers[row["accession"]]["quote"] for row in sample]
    if any(quote and quote in text for quote in quotes):
        problems.append("a quote of the model is in the list")
    table = text.split("|---|---|---|---|---|\n", 1)[1]
    for word in ("borderline", draw.NO_WITH, draw.NO_WITHOUT):
        if word in table:
            problems.append(f'the table holds "{word}"')
    return result(problems, f"{len(sample)} filings, {len(addresses)} links to the SEC")


# Criteria 4 and 5


def labels_before_comparison(root: Path, filings: int) -> tuple[bool | None, str]:
    """Criterion 4: every first label was stored before anything was compared."""
    if not history_is_here(root):
        return None, "the history of git is not here"
    of_labels = versions(root, LABELS)
    complete = [commit for commit, text in of_labels if len(labels_in(text)) == filings]
    numbers = versions(root, NUMBERS)
    if not complete or not numbers:
        return False, "the first labels are not complete, or there is no numbers file"
    commit = complete[0]
    problems = []
    if not is_older(root, commit, numbers[0][0]):
        problems.append("the numbers file is not newer than the last first label")
    problems += [
        f"{path} was there before the last first label"
        for path in (NUMBERS, RESULTS)
        if holds_file(root, commit, path)
    ]
    # A label after the second look is given with the model's answer in sight
    until_complete = of_labels[: [c for c, _ in of_labels].index(commit) + 1]
    if any(
        second for _, text in until_complete for _, second in labels_in(text).values()
    ):
        problems.append("a second look was stored before the last first label")
    detail = (
        f"{filings} first labels complete in {commit[:7]}, the numbers file came "
        f"in {numbers[0][0][:7]}"
    )
    return result(problems, detail)


def no_label_changed(root: Path) -> tuple[bool | None, str]:
    """Criterion 5: a label, once committed, never changed."""
    if not history_is_here(root):
        return None, "the history of git is not here"
    stored: dict[str, tuple[str, str]] = {}
    problems = []
    of_labels = versions(root, LABELS)
    for commit, text in of_labels:
        for accession, (first, second) in labels_in(text).items():
            before_first, before_second = stored.get(accession, ("", ""))
            if before_first and first != before_first:
                problems.append(f"{commit[:7]} changed the first label of {accession}")
            if before_second and second != before_second:
                problems.append(f"{commit[:7]} changed the second look of {accession}")
            stored[accession] = (first, second)
    return result(problems, f"{len(of_labels)} commits of the label file compared")


def second_look_complete(
    sample: list[dict], labels: list[dict], answers: dict[str, dict]
) -> tuple[bool, str]:
    """Criterion 5: every filing where Q and the model differ has a second look."""
    found = differences(sample, labels, answers)
    waiting = [row["position"] for row in found if not row["second_look"]]
    problems = [f"without a second look: {waiting}"] if waiting else []
    return result(
        problems,
        f"{len(found)} filings differ, {len(found) - len(waiting)} looked at again",
    )


# Criteria 6 and 11


def numbers_are_the_report(numbers: str, answers: dict[str, dict]) -> tuple[bool, str]:
    same = numbers == report.build_report(answers)
    return same, "docs/fresh-sample-numbers.md compared with what the report writes"


def requests_within_limit(log: list[dict]) -> tuple[bool, str]:
    ok = len(log) <= MAX_REQUESTS
    return ok, f"{len(log)} requests of at most {MAX_REQUESTS}"


def cache_is_empty(cache_folder: Path = CACHE_FOLDER) -> tuple[bool, str]:
    files = [path for path in cache_folder.rglob("*") if path.is_file()]
    if files:
        return False, f"{len(files)} fetched files are still in {cache_folder.name}/"
    return True, "no fetched file is kept"


def checked(store) -> list[tuple[str, tuple[bool | None, str]]]:
    sample = read_rows(SAMPLE_PATH)
    cut = read_rows(CUT_PATH)
    labels = read_rows(LABELS_Q_PATH)
    log = read_rows(REQUEST_LOG_PATH)
    _, _, december, filings = draw.december_answers(store)
    answers = model_answers(store)
    numbers = (ROOT / NUMBERS).read_text()
    return [
        ("1 the spec as approved", spec_unchanged(ROOT)),
        ("2 the sample", sample_is_the_draw(sample, cut, december, filings)),
        (
            "3 the list for Q",
            list_says_nothing(LIST_PATH.read_text(), sample, cut, answers),
        ),
        ("4 labels before any comparison", labels_before_comparison(ROOT, len(sample))),
        ("5 no label changed", no_label_changed(ROOT)),
        ("5 the second look", second_look_complete(sample, labels, answers)),
        ("6 the numbers file", numbers_are_the_report(numbers, answers)),
        ("11 requests of the draw", requests_within_limit(log)),
        ("11 one second between requests", seconds_within_runs(log)),
        ("11 no address fetched twice in a run", repeated_addresses(log)),
        ("11 the cache", cache_is_empty()),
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
