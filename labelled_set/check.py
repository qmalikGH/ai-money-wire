"""Tests the data files of spec 002 against its rules. No network needed.

Usage:
    python -m labelled_set.check

Prints one line per rule, ending in "ok" or "FAILED". The exit code is 1 if
any rule failed. The quote check is a program of its own (quotes.py), because
it needs the fetched filings.
"""

import sys

from labelled_set.files import (
    DATA_FOLDER,
    LABELS_CLAUDE_PATH,
    LABELS_Q_PATH,
    Q_LIST_PATH,
    SET_PATH,
    read_rows,
)
from labelled_set.sample import (
    draw,
    part_k_filings,
    part_p_filings,
    q_list_rows,
    read_ai_words,
    set_rows,
    source_filings,
)
from source_check.check import contact_details, label_row_problems, q_labels_complete


def labels_complete(labelled_set: list[dict], labels: list[dict]) -> tuple[bool, str]:
    """One label per filing of the set, with the three facts, and a quote where needed."""
    expected = {row["accession"] for row in labelled_set}
    labelled = [row["accession"] for row in labels]
    problems = []
    if set(labelled) != expected or len(labelled) != len(expected):
        missing = sorted(expected - set(labelled))
        extra = sorted(set(labelled) - expected)
        problems.append(f"missing {missing}, not in the set {extra}")
    for row in labels:
        # Values of the label and the three facts, a quote of at most 30 words
        # for every "yes" and "borderline": the same rules as in package 001
        problems.extend(label_row_problems(row))
        if row["label"] in ("yes", "borderline") and not row["document"]:
            problems.append(f"{row['accession']}: no document for the quote")
        if row["label"] == "no" and (row["quote"] or row["document"]):
            problems.append(f"{row['accession']}: a 'no' with a quote")
    detail = f"{len(labels)} of {len(expected)} filings labelled"
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def samples_drawn_again(
    labelled_set: list[dict], q_list: list[dict]
) -> tuple[bool, str]:
    """Drawing parts R, K and P and Q's 30 again gives the rows of the data files."""
    source = source_filings()
    part_k = part_k_filings()
    part_p = part_p_filings()
    part_r, for_q = draw(list(source), list(part_k), list(part_p), read_ai_words())
    rows = set_rows(part_r, part_k, part_p, source, for_q)
    same_set = rows == labelled_set
    same_q = q_list_rows(rows) == q_list
    return same_set and same_q, (
        f"{len(labelled_set)} filings in the set, the same when drawn again: "
        f"{same_set}. Q's {len(q_list)}, the same: {same_q}"
    )


def main() -> int:
    labelled_set = read_rows(SET_PATH)
    results = []
    if LABELS_CLAUDE_PATH.exists():
        labels = read_rows(LABELS_CLAUDE_PATH)
        results.append(("labels complete", labels_complete(labelled_set, labels)))
    else:
        results.append(("labels complete", (False, "labels_claude.csv is missing")))
    if LABELS_Q_PATH.exists():
        q_labels = read_rows(LABELS_Q_PATH)
        results.append(
            ("labels of Q complete", q_labels_complete(labelled_set, q_labels))
        )
    results.append(
        (
            "samples can be drawn again",
            samples_drawn_again(labelled_set, read_rows(Q_LIST_PATH)),
        )
    )
    results.append(
        ("no contact details in the data files", contact_details(DATA_FOLDER))
    )

    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {'ok' if ok else 'FAILED'}")
    return 0 if all(ok for _, (ok, _) in results) else 1


if __name__ == "__main__":
    sys.exit(main())
