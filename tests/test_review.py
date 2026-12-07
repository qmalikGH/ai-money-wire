"""Tests for package 006: the sentences that say what a person checked, and the README.

They recompute, from the data files, the numbers that the two new entries
under "Not measured" in docs/labelled-set.md name.
"""

import re
from collections import Counter
from pathlib import Path

from extraction.answer import EXAMPLES, measurement_set
from labelled_set.files import read_rows

ROOT = Path(__file__).parent.parent
RESULTS = ROOT / "docs" / "labelled-set.md"
README = ROOT / "README.md"
LABELS_Q = ROOT / "source_check" / "data" / "labels_q.csv"
LABELS_CLAUDE = ROOT / "labelled_set" / "data" / "labels_claude.csv"
LABELLED_SET = ROOT / "labelled_set" / "data" / "labelled_set.csv"


def labels(path: Path) -> dict[str, str]:
    return {row["accession"]: row["label"] for row in read_rows(path)}


def test_review_q_labels_confirm_no_yes_of_the_measurement():
    q, claude = labels(LABELS_Q), labels(LABELS_CLAUDE)
    no_on_both_sides = [a for a in q if q[a] == "no" and claude[a] == "no"]
    others = [a for a in q if a not in no_on_both_sides]
    examples = [a for a in q if a in EXAMPLES]
    not_examples = [a for a in q if a not in EXAMPLES]
    # Every label of Q outside the examples is a "no" that Claude gave too
    assert all(a in no_on_both_sides for a in not_examples)
    assert all(a in EXAMPLES for a in others)
    measured = Counter(claude[row["accession"]] for row in measurement_set())

    text = RESULTS.read_text()
    sentences = [
        f"Claude labelled all {len(claude)} filings.",
        f"Q labelled {len(q)} of them, in package 001",
        f'{len(no_on_both_sides)} of the {len(q)} are "no" for Q and for Claude.',
        f"The {len(others)} others are examples written into the rule",
        f"and so is {len(examples) - len(others)} of the {len(no_on_both_sides)}.",
        f"Package 004 leaves the {len(examples)} examples out of its measurement.",
        f"So of the {sum(measured.values())} filings it measures on",
        f'a person labelled {len(not_examples)}, each of them "no".',
        f'None of the {measured["yes"]} "yes"',
        f'none of the {measured["borderline"]} "borderline" among them',
    ]
    for sentence in sentences:
        assert sentence in text, sentence


def test_review_one_purchase_has_two_labels_in_part_r():
    claude = labels(LABELS_CLAUDE)
    part_r = {
        row["accession"] for row in read_rows(LABELLED_SET) if row["part_r"] == "yes"
    }
    announcement, results = "0001467623-26-000056", "0001467623-26-000058"
    assert {announcement, results} <= part_r
    assert (claude[announcement], claude[results]) == ("borderline", "no")
    text = RESULTS.read_text()
    assert f'the announcement "borderline" (`{announcement}`)' in text
    assert f'the results of the quarter "no" (`{results}`)' in text


def test_review_every_file_the_readme_links_to_exists():
    # A link in Markdown: [text](target)
    targets = re.findall(r"\]\(([^)]+)\)", README.read_text())
    files = [target for target in targets if not target.startswith("https://")]
    assert len(files) >= 8
    for target in files:
        assert (ROOT / target).exists(), target
