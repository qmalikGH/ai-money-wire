"""The second look of spec 007: where Q and the model differ, Q looks again.

Usage:
    python -m fresh_sample.second_look
    python -m fresh_sample.second_look "3 no, 5 borderline"

Without a block, it lists every filing of the sample where Q's first label
differs from the model's answer: both labels, the model's quote, and links to
the documents. Claude shows Q this list. It may only be made once every
filing has its first label (criterion 4).

With a block, it stores Q's labels after the second look, as label.py stores
the first ones. A number is refused if Q and the model do not differ there,
or if it has a label after the second look already. The first label is never
changed: both stay in data/labels_q.csv.
"""

import sys
from pathlib import Path

from database.store import StoreError, open_store
from fresh_sample.draw import december_answers, document_links
from fresh_sample.files import (
    CUT_PATH,
    LABEL_COLUMNS,
    LABELS_Q_PATH,
    SAMPLE_PATH,
    read_rows,
    write_rows,
)
from fresh_sample.label import read_block
from source_check.coverage import primary_document_address


def model_answers(store) -> dict[str, dict]:
    """The answer of the chosen model for each filing of December, from the
    table answers."""
    _, _, answers, _ = december_answers(store)
    return {answer["accession"]: answer for answer in answers}


def differences(
    sample: list[dict], labels: list[dict], answers: dict[str, dict]
) -> list[dict]:
    """The filings where Q's first label is not the model's, in the order of the list."""
    first = {row["accession"]: row for row in labels}
    missing = [row["position"] for row in sample if row["accession"] not in first]
    if missing:
        raise SystemExit(
            f"{len(missing)} filings have no first label yet. Nothing is compared "
            "before the last one is stored."
        )
    found = []
    for row in sample:
        answer = answers[row["accession"]]
        label = first[row["accession"]]
        if label["label"] != answer["label"]:
            found.append(
                row
                | {
                    "q": label["label"],
                    "second_look": label["second_look"],
                    "model": answer["label"],
                    "quote": answer["quote"],
                    "document": answer["document"],
                }
            )
    return found


def listing(found: list[dict], cut: dict[str, dict]) -> str:
    """What Q sees for the second look: one entry per filing."""
    lines = []
    for row in found:
        lines.append(
            f"{row['position']}. {row['company']} ({row['day']}): "
            f'Q "{row["q"]}", the model "{row["model"]}"'
        )
        if row["quote"]:
            address = primary_document_address(
                row["cik"], row["accession"], row["document"]
            )
            lines.append(f'   The model\'s quote: "{row["quote"]}" ({address})')
        links = document_links(row, cut[row["accession"]]["documents"])
        lines.append(f"   Documents: {links}")
    return "\n".join(lines)


def store_second_look(
    text: str, found: list[dict], labels_path: Path = LABELS_Q_PATH
) -> tuple[list[dict], list[str]]:
    """Stores Q's labels after the second look. With a problem, nothing is stored."""
    differing = {int(row["position"]) for row in found}
    stored = read_rows(labels_path)
    by_position = {int(row["position"]): row for row in stored}

    entries, problems = read_block(text)
    for number, _ in entries:
        if number not in differing:
            problems.append(f"{number}: Q and the model do not differ there")
        elif by_position[number]["second_look"]:
            problems.append(f"{number} has a label after the second look already")
    if problems:
        return stored, problems

    for number, label in entries:
        by_position[number]["second_look"] = label
    write_rows(stored, labels_path, LABEL_COLUMNS)
    return stored, []


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1:
        print('Usage: python -m fresh_sample.second_look ["3 no, 5 borderline"]')
        return 2
    try:
        answers = model_answers(open_store())
    except StoreError as problem:
        print(f"{problem}. Nothing was compared.", file=sys.stderr)
        return 1
    sample = read_rows(SAMPLE_PATH)
    found = differences(sample, read_rows(LABELS_Q_PATH), answers)
    if not args:
        cut = {row["accession"]: row for row in read_rows(CUT_PATH)}
        print(listing(found, cut))
        print(f"\n{len(found)} of {len(sample)} filings: Q and the model differ")
        return 0
    stored, problems = store_second_look(args[0], found)
    if problems:
        print("Nothing stored: " + "; ".join(problems), file=sys.stderr)
        return 1
    done = sum(bool(row["second_look"]) for row in stored)
    entries, _ = read_block(args[0])
    print("stored: " + ", ".join(f"{number} {label}" for number, label in entries))
    print(f"{done} of {len(found)} filings have a label after the second look")
    return 0


if __name__ == "__main__":
    sys.exit(main())
