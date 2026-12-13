"""The list of new rows that Claude reads (spec 011, "Claude reads the new rows").

Usage:
    python -m sources.reading

Reads the answers of the back-fill: every 6-K, 6-K/A, 10-Q and 10-Q/A from
2026-12-01 on that the model answered. It lists

- every answer "yes" or "borderline", and
- 20 answers "no" whose cut holds an AI word of package 002, drawn with the
  seed of the spec: the answers sorted by accession number, then shuffled.

The cut comes from the Collector's cache, as the model read it. Writes
sources/data/reading-list.csv. Claude then labels each filing under the rule
in docs/ai-deal-rule.md, without the model's label in front, and writes the
labels into sources/data/claude-labels.csv.
"""

import csv
import random
import sys

from collector.files import CACHE_FOLDER as COLLECTOR_CACHE
from collector.files import cached_cut
from daily.run import MODEL
from database.store import StoreError, open_store
from extraction.files import INSTRUCTIONS_PATH, checksum
from labelled_set.fetch import holds_ai_word
from page.build import read_answers, read_filings
from sources.files import DATA_FOLDER, SEED

READING_PATH = DATA_FOLDER / "reading-list.csv"
COLUMNS = ["accession", "form", "day", "company", "group", "model_label"]
NEW_FORMS = ("6-K", "6-K/A", "10-Q", "10-Q/A")
SHOWN = ("yes", "borderline")
GROUP_SHOWN = "yes or borderline"
GROUP_NO = "no with an AI word"
DRAWN_NO = 20


def new_answers(answers: list[dict], filings: dict[str, dict]) -> list[dict]:
    """The answers of the new forms that the model gave."""
    return [
        answer
        for answer in answers
        if filings[answer["accession"]]["form"] in NEW_FORMS
        and answer["status"] == "answered"
    ]


def reading_list(answers, filings, has_ai_word) -> list[dict]:
    """The rows "yes" and "borderline", then the 20 drawn "no" with an AI word."""
    shown = sorted(a["accession"] for a in answers if a["label"] in SHOWN)
    with_word = sorted(
        a["accession"]
        for a in answers
        if a["label"] == "no" and has_ai_word(a["accession"])
    )
    drawn = random.Random(SEED).sample(with_word, min(DRAWN_NO, len(with_word)))
    labels = {a["accession"]: a["label"] for a in answers}
    rows = []
    for group, accessions in ((GROUP_SHOWN, shown), (GROUP_NO, drawn)):
        for accession in accessions:
            filing = filings[accession]
            rows.append(
                {
                    "accession": accession,
                    "form": filing["form"],
                    "day": filing["day"],
                    "company": filing["company"],
                    "group": group,
                    "model_label": labels[accession],
                }
            )
    return rows


def cut_has_ai_word(accession: str) -> bool:
    docs = cached_cut(COLLECTOR_CACHE, accession)
    if docs is None:
        raise SystemExit(f"The cut of {accession} is not in the Collector's cache.")
    return holds_ai_word("\n".join(d.text for d in docs))


def main() -> int:
    try:
        store = open_store()
        filings = read_filings(store)
        answers = new_answers(
            read_answers(store, MODEL, checksum(INSTRUCTIONS_PATH.read_text())),
            filings,
        )
    except StoreError as problem:
        print(f"{problem}. Nothing was written.", file=sys.stderr)
        return 1
    rows = reading_list(answers, filings, cut_has_ai_word)
    with READING_PATH.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    shown = sum(row["group"] == GROUP_SHOWN for row in rows)
    print(
        f"{len(answers)} answers of the new forms: {shown} yes or borderline, "
        f"{len(rows) - shown} drawn no with an AI word"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
