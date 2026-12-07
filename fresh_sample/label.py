"""Store a block of Q's labels, exactly as he gave them (spec 007).

Usage:
    python -m fresh_sample.label "1 no, 2 borderline, 3 yes"

Q writes his labels to Claude in the chat, in blocks of ten. Claude passes
each block to this program word for word. An entry is the number of the
filing in Q's list and its label: yes, borderline or no. Entries are divided
by commas or line ends.

The whole block is refused, and nothing is stored, if an entry cannot be
read, names a number that is not in the list, or names a number twice. A
number that has a label already is refused too: a first label is never
changed (criterion 5).

The program compares nothing with the model's answers.
"""

import re
import sys
from pathlib import Path

from fresh_sample.files import (
    LABEL_COLUMNS,
    LABELS_Q_PATH,
    SAMPLE_PATH,
    read_rows,
    write_rows,
)

LABELS = ("yes", "borderline", "no")
# A number, then its label. Between them a space, or one of : . - =
ENTRY = re.compile(r"(\d+)\s*[:.\-=]?\s*(yes|borderline|no)", re.IGNORECASE)


def read_block(text: str) -> tuple[list[tuple[int, str]], list[str]]:
    """The entries of a block as (number, label), and what is wrong with it."""
    entries, problems = [], []
    for part in re.split(r"[,;\n]", text):
        part = part.strip()
        if not part:
            continue
        found = ENTRY.fullmatch(part)
        if not found:
            problems.append(f"cannot read {part!r}")
            continue
        entries.append((int(found.group(1)), found.group(2).lower()))
    numbers = [number for number, _ in entries]
    for number in sorted(set(numbers)):
        if numbers.count(number) > 1:
            problems.append(f"{number} stands twice in the block")
    if not entries and not problems:
        problems.append("the block is empty")
    return entries, problems


def store_block(
    text: str, sample_path: Path = SAMPLE_PATH, labels_path: Path = LABELS_Q_PATH
) -> tuple[list[dict], list[str]]:
    """Stores the block. Returns every stored label, and what is wrong with the block.

    With a problem, nothing is stored.
    """
    accessions = {
        int(row["position"]): row["accession"] for row in read_rows(sample_path)
    }
    stored = read_rows(labels_path)
    labelled = {int(row["position"]) for row in stored}

    entries, problems = read_block(text)
    for number, _ in entries:
        if number not in accessions:
            problems.append(f"{number} is not a number of the list")
        elif number in labelled:
            problems.append(f"{number} has a label already")
    if problems:
        return stored, problems

    for number, label in entries:
        stored.append(
            {
                "position": number,
                "accession": accessions[number],
                "label": label,
                "second_look": "",
            }
        )
    stored.sort(key=lambda row: int(row["position"]))
    write_rows(stored, labels_path, LABEL_COLUMNS)
    return stored, []


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(
            'Usage: python -m fresh_sample.label "1 no, 2 borderline"', file=sys.stderr
        )
        return 2
    stored, problems = store_block(args[0])
    if problems:
        print("Nothing stored: " + "; ".join(problems), file=sys.stderr)
        return 1
    entries, _ = read_block(args[0])
    total = len(read_rows(SAMPLE_PATH))
    print("stored: " + ", ".join(f"{number} {label}" for number, label in entries))
    print(f"{len(stored)} of {total} filings have a label")
    return 0


if __name__ == "__main__":
    sys.exit(main())
