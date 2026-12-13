"""Writes docs/fresh-sample-numbers.md from the data files of spec 007.

Usage:
    python -m fresh_sample.report

Compares Q's labels with the answers of the model, before and after the second
look, and says in which band of T9 and T10 the result falls. Needs no network
and no fetched filing. The file holds no time of writing, so running the
program again changes nothing (criterion 6).

It refuses to write while a first label is missing, or while a filing where Q
and the model differ has no label after the second look (criteria 4 and 5).
"""

import sys
from collections import Counter
from pathlib import Path

from database.store import StoreError, open_store
from extraction.files import MODELS
from fresh_sample.files import (
    CUT_PATH,
    DRAW_PATH,
    LABELS_Q_PATH,
    NO_WITH,
    NO_WITHOUT,
    ROW,
    SAMPLE_PATH,
    read_rows,
)
from fresh_sample.second_look import differences, model_answers
from source_check.report import percent, wilson_interval

NUMBERS_PATH = Path("docs") / "fresh-sample-numbers.md"

LABELS = ("yes", "borderline", "no")
GROUP_NAMES = {
    ROW: "The rows of the page",
    NO_WITH: 'Answers "no" whose text holds an AI word',
    NO_WITHOUT: 'Answers "no" whose text holds no AI word',
}
# Spec 007, "Thresholds"
T9_AT_MOST = 4
T10_AT_MOST = 0


def compared(
    sample: list[dict], labels: list[dict], answers: dict[str, dict]
) -> list[dict]:
    """Each filing of the sample with the three labels it got.

    "model" is the answer of the model, "first" is Q's label before he knew
    it, and "final" is Q's label after the second look. Where the two agreed
    at once there was no second look, and "final" is the first label.
    """
    waiting = [
        row["position"]
        for row in differences(sample, labels, answers)
        if not row["second_look"]
    ]
    if waiting:
        raise SystemExit(
            f"{len(waiting)} filings where Q and the model differ have no label "
            "after the second look yet. Nothing is counted before the last one."
        )
    by_accession = {row["accession"]: row for row in labels}
    entries = []
    for row in sample:
        label = by_accession[row["accession"]]
        entries.append(
            row
            | {
                "model": answers[row["accession"]]["label"],
                "first": label["label"],
                "final": label["second_look"] or label["label"],
            }
        )
    return entries


def agreeing(entries: list[dict], key: str) -> int:
    """How many filings got the model's label from Q. key is "first" or "final"."""
    return sum(entry[key] == entry["model"] for entry in entries)


def labelled(entries: list[dict], key: str, label: str) -> int:
    return sum(entry[key] == label for entry in entries)


def band_t9(rows_no: int) -> str:
    if rows_no <= T9_AT_MOST:
        return 'The rows hold. "Schedule" is the next package'
    return (
        "More than a quarter of the page is wrong for a person. A package "
        '"Instructions, version 2" comes before "Schedule"'
    )


def band_t10(missed: int) -> str:
    if missed <= T10_AT_MOST:
        return 'Nothing missed in the sample. "Schedule" is the next package'
    return (
        'The model misses deals. A package "Instructions, version 2" comes '
        'before "Schedule", and it looks at each missed filing'
    )


# The parts of the file


def sample_part(entries: list[dict], draw: dict, cut: list[dict]) -> list[str]:
    days = sorted({entry["day"] for entry in entries})
    rows = sum(entry["group"] == ROW for entry in entries)
    looked_at = len(cut) - rows
    with_word = sum(row["ai_word"] == "yes" for row in cut[rows:])
    lines = [
        "## The sample",
        "",
        (
            f"{len(entries)} filings of {days[0]} to {days[-1]}, drawn with the seed "
            f"{draw['seed']} from the answers of {MODELS[draw['model']][1]} "
            f"(instructions with the checksum `{draw['instructions']}`)."
        ),
        "",
        "| Group | Filings |",
        "|---|---|",
    ]
    for group, name in GROUP_NAMES.items():
        count = sum(entry["group"] == group for entry in entries)
        lines.append(f"| {name} | {count} |")
    lines += [
        "",
        (
            f'The model answered "no" for {draw["answers_no"]} filings of these days. '
            f"The draw looked at {looked_at} of them in random order: {with_word} hold "
            f"an AI word, {looked_at - with_word} do not."
        ),
        "",
    ]
    return lines


def label_table(entries: list[dict], key: str) -> list[str]:
    """The model's answer against Q's label, as a table of 3 rows."""
    counts = Counter((entry["model"], entry[key]) for entry in entries)
    lines = [
        "| The model | Q yes | Q borderline | Q no | All |",
        "|---|---|---|---|---|",
    ]
    for model in LABELS:
        cells = [counts[(model, label)] for label in LABELS]
        lines.append(
            f"| {model} | " + " | ".join(map(str, cells)) + f" | {sum(cells)} |"
        )
    return lines


def agreement_part(entries: list[dict]) -> list[str]:
    total = len(entries)
    lines = ["## Q's labels and the model's answers", ""]
    for key, name in (("first", "Before"), ("final", "After")):
        same = agreeing(entries, key)
        lines += [
            (
                f"{name} the second look: the same label for {same} of {total} "
                f"filings ({percent(same / total)})."
            ),
            "",
            *label_table(entries, key),
            "",
        ]
    return lines


def rows_part(entries: list[dict]) -> list[str]:
    rows = [entry for entry in entries if entry["group"] == ROW]
    lines = [
        "## The rows of the page",
        "",
        "The number is the filing's number in `docs/fresh-sample-list.md`.",
        "",
        "| No. | Filing day | Company | The model | Q, first label | Q, after the second look |",
        "|---|---|---|---|---|---|",
    ]
    for entry in rows:
        lines.append(
            f"| {entry['position']} | {entry['day']} | {entry['company']} "
            f"| {entry['model']} | {entry['first']} | {entry['final']} |"
        )
    lines += [
        "",
        "| | First label | After the second look |",
        "|---|---|---|",
        (
            f"| The same label as the model | {agreeing(rows, 'first')} of {len(rows)} "
            f"| {agreeing(rows, 'final')} of {len(rows)} |"
        ),
    ]
    for label in LABELS:
        lines.append(
            f'| Q labels the row "{label}" | {labelled(rows, "first", label)} '
            f"| {labelled(rows, 'final', label)} |"
        )
    lines.append("")
    return lines


def no_part(entries: list[dict]) -> list[str]:
    lines = [
        '## The answers "no"',
        "",
        (
            "| Group | Filings | Q yes, first label | Q borderline, first label "
            "| Q yes, after the second look | Q borderline, after the second look |"
        ),
        "|---|---|---|---|---|---|",
    ]
    groups = [
        (GROUP_NAMES[NO_WITH], [e for e in entries if e["group"] == NO_WITH]),
        (GROUP_NAMES[NO_WITHOUT], [e for e in entries if e["group"] == NO_WITHOUT]),
        ("Both groups", [e for e in entries if e["group"] != ROW]),
    ]
    for name, group in groups:
        cells = [
            labelled(group, key, label)
            for key in ("first", "final")
            for label in ("yes", "borderline")
        ]
        lines.append(f"| {name} | {len(group)} | " + " | ".join(map(str, cells)) + " |")
    lines.append("")

    other = [e for e in groups[2][1] if e["final"] != "no"]
    if other:
        lines += [
            'The answers "no" that Q does not label "no" after the second look:',
            "",
        ]
        lines += [
            f"- No. {e['position']}, {e['company']} ({e['day']}): Q "
            f'"{e["first"]}" at first, "{e["final"]}" after the second look'
            for e in other
        ]
        lines.append("")
    return lines


def second_look_part(entries: list[dict]) -> list[str]:
    looked = [entry for entry in entries if entry["first"] != entry["model"]]
    to_model = sum(entry["final"] == entry["model"] for entry in looked)
    stayed = sum(entry["final"] == entry["first"] for entry in looked)
    lines = [
        "## The second look",
        "",
        (
            f"Q and the model differed on {len(looked)} of {len(entries)} filings. Q "
            "looked at each again, with the model's label and quote in front of him."
        ),
        "",
        "| After the second look | Filings |",
        "|---|---|",
        f"| Q's label is now the model's | {to_model} |",
        f"| Q kept his first label | {stayed} |",
        f"| Q chose a third label | {len(looked) - to_model - stayed} |",
        "",
        "| No. | Company | Group | The model | Q, first label | Q, after the second look |",
        "|---|---|---|---|---|---|",
    ]
    for entry in looked:
        lines.append(
            f"| {entry['position']} | {entry['company']} | {entry['group']} "
            f"| {entry['model']} | {entry['first']} | {entry['final']} |"
        )
    lines.append("")
    return lines


def interval(count: int, total: int) -> str:
    low, high = wilson_interval(count, total)
    # Wilson's formula can give a bound a hair outside 0 to 1
    return f"{percent(max(low, 0.0))} to {percent(min(high, 1.0))}"


def intervals_part(entries: list[dict]) -> list[str]:
    rows = [entry for entry in entries if entry["group"] == ROW]
    measured = [
        ('Rows that Q labels "no"', labelled(rows, "final", "no"), len(rows)),
        ("Rows with the same label from Q", agreeing(rows, "final"), len(rows)),
    ]
    for group in (NO_WITH, NO_WITHOUT):
        of_group = [entry for entry in entries if entry["group"] == group]
        name = GROUP_NAMES[group]
        measured += [
            (
                f'{name}: Q labels "yes"',
                labelled(of_group, "final", "yes"),
                len(of_group),
            ),
            (
                f'{name}: Q labels "yes" or "borderline"',
                len(of_group) - labelled(of_group, "final", "no"),
                len(of_group),
            ),
        ]
    lines = [
        "## Intervals",
        "",
        (
            "With Q's label after the second look. The 95 % interval, by Wilson's "
            "formula, says where the share may lie among all filings of that kind, "
            "given so few were read."
        ),
        "",
        "| Measured | Count | Share | 95 % interval |",
        "|---|---|---|---|",
    ]
    for name, count, total in measured:
        lines.append(
            f"| {name} | {count} of {total} | {percent(count / total)} "
            f"| {interval(count, total)} |"
        )
    lines += [
        "",
        (
            'The two groups of "no" were drawn separately, so together they are not '
            'a random draw of all answers "no", and get no interval of their own.'
        ),
        "",
    ]
    return lines


def thresholds_part(entries: list[dict]) -> list[str]:
    rows = [entry for entry in entries if entry["group"] == ROW]
    others = [entry for entry in entries if entry["group"] != ROW]
    lines = [
        "## Thresholds",
        "",
        'Both count Q\'s label after the second look (spec 007, "Thresholds").',
        "",
        "| | Measured number | Band | What follows |",
        "|---|---|---|---|",
    ]
    rows_no = labelled(rows, "final", "no")
    missed = labelled(others, "final", "yes")
    t9_band = (
        f"0 to {T9_AT_MOST}" if rows_no <= T9_AT_MOST else f"{T9_AT_MOST + 1} or more"
    )
    t10_band = "0" if missed <= T10_AT_MOST else "1 or more"
    lines += [
        (
            f'| T9 | {rows_no} of the {len(rows)} rows labelled "no" by Q '
            f"| {t9_band} | {band_t9(rows_no)} |"
        ),
        (
            f'| T10 | {missed} of the {len(others)} answers "no" labelled "yes" by Q '
            f"| {t10_band} | {band_t10(missed)} |"
        ),
        "",
        (
            "With Q's first labels the numbers are "
            f"{labelled(rows, 'first', 'no')} of {len(rows)} for T9 and "
            f"{labelled(others, 'first', 'yes')} of {len(others)} for T10. "
            f'Of the answers "no", Q labels {labelled(others, "final", "borderline")} '
            '"borderline" after the second look. That changes no band.'
        ),
        "",
    ]
    return lines


def build_report(
    answers: dict[str, dict],
    sample_path: Path = SAMPLE_PATH,
    labels_path: Path = LABELS_Q_PATH,
    draw_path: Path = DRAW_PATH,
    cut_path: Path = CUT_PATH,
) -> str:
    """The numbers file. "answers" are the model's answers by accession number,
    as second_look.model_answers reads them from the table answers."""
    entries = compared(read_rows(sample_path), read_rows(labels_path), answers)
    lines = [
        "# The fresh sample: the numbers",
        "",
        (
            "Written by `python -m fresh_sample.report` from the files in "
            "`fresh_sample/data/` and the answers in the table `answers`. Do not "
            "edit this file by hand. What the numbers mean is in "
            "`docs/fresh-sample.md`."
        ),
        "",
        *sample_part(entries, read_rows(draw_path)[0], read_rows(cut_path)),
        *agreement_part(entries),
        *rows_part(entries),
        *no_part(entries),
        *second_look_part(entries),
        *intervals_part(entries),
        *thresholds_part(entries),
    ]
    return "\n".join(lines).rstrip("\n") + "\n"


def main() -> int:
    try:
        answers = model_answers(open_store())
    except StoreError as problem:
        print(f"{problem}. Nothing was written.", file=sys.stderr)
        return 1
    NUMBERS_PATH.write_text(build_report(answers))
    print(f"written: {NUMBERS_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
