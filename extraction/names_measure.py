"""Measure the check for names against the two sets of spec 008 (T11).

Usage:
    python -m extraction.names_measure ask
    python -m extraction.names_measure report

"ask" sends each text of the two sets to the model once and writes the
verdicts to extraction/data/name-check-measurement.csv. It needs the key.
It refuses to ask a second time with the same instructions, so a result
cannot be repeated until it fits.

"report" writes docs/name-check-numbers.md from the files in the repository.
It sends nothing.

The sets are in extraction/data/name-check-sets.csv:

- Set A: 30 sentences that name a person, written by Claude in the style of
  a filing. The people and the companies are invented, and the sentences
  describe nothing that happened.
- Set B: the 68 quotes stored before package 008 whose quote check says
  "found". The file names each by its accession number. The text comes from
  the answers of the measurement set, or, for the source "2026-12", from the
  table answers, which holds the answers of the filing days. Until package
  014 these stood in the file of December.

Both commands read the database, so they need SUPABASE_URL (spec 014).
"""

import sys
from datetime import UTC, datetime
from pathlib import Path

from database.store import StoreError, open_store
from extraction.files import DATA_FOLDER, answers_path, checksum, read_rows, write_rows
from extraction.names import (
    INSTRUCTIONS_PATH,
    MODEL,
    NAMES_A_PERSON,
    NO_CLEAR_ANSWER,
    NO_PERSON,
    NameService,
    verdict_of,
)
from extraction.service import KeyMissing, ServiceFailed, check_key

SETS_NAME = "name-check-sets.csv"
RESULTS_NAME = "name-check-measurement.csv"
NUMBERS_PATH = DATA_FOLDER.parent.parent / "docs" / "name-check-numbers.md"

RESULT_COLUMNS = [
    "set",
    "number",
    "expected",
    "verdict",
    "tokens_in",
    "tokens_out",
    # The checksum of name_check.md the verdict was given with
    "instructions",
    "asked_on",
]

# T11, decided in spec 008 before the measurement
SET_A_SIZE = 30
SET_B_SIZE = 68
SET_B_AT_MOST = 3


def set_texts(store, data_folder: Path = DATA_FOLDER) -> list[dict]:
    """The rows of the two sets, each with its text."""
    answers = {
        "measurement-set": read_rows(answers_path("measurement-set", data_folder)),
        "2026-12": store.rows("answers"),
    }
    quotes = {}
    for source, rows in answers.items():
        for row in rows:
            if row["quote_check"] == "found":
                quotes[(source, row["accession"])] = row["quote"]
    rows = []
    for row in read_rows(Path(data_folder) / SETS_NAME):
        text = row["text"] or quotes[(row["source"], row["accession"])]
        rows.append({**row, "text": text})
    return rows


def ask(
    service: NameService,
    store,
    data_folder: Path = DATA_FOLDER,
    instructions_path: Path = INSTRUCTIONS_PATH,
    today: str | None = None,
) -> list[dict]:
    """Asks the model about every text of the two sets and stores the verdicts."""
    instructions = Path(instructions_path).read_text()
    path = Path(data_folder) / RESULTS_NAME
    before = read_rows(path)
    if before and before[0]["instructions"] == checksum(instructions):
        raise ValueError(
            f"{path.name} holds a measurement with these instructions already. "
            "Nothing was sent."
        )
    asked_on = today or f"{datetime.now(UTC):%Y-%m-%d}"
    results = []
    for row in set_texts(store, data_folder):
        reply = service.ask(instructions, row["text"])
        results.append(
            {
                "set": row["set"],
                "number": row["number"],
                "expected": row["expected"],
                "verdict": verdict_of(reply),
                "tokens_in": reply.tokens_in,
                "tokens_out": reply.tokens_out,
                "instructions": checksum(instructions),
                "asked_on": asked_on,
            }
        )
    write_rows(results, path, RESULT_COLUMNS)
    return results


def band(held_back_a: int, false_reports_b: int) -> str:
    """What follows under T11, in the words of spec 008."""
    if held_back_a < SET_A_SIZE:
        return (
            "The check missed a name in set A. The schedule is not switched on. "
            "Q decides how to go on."
        )
    if false_reports_b > SET_B_AT_MOST:
        return "The check is safe but costs rows. Q decides whether to accept that."
    return "The daily run stores the quotes that passed the check."


def build_report(
    store, data_folder: Path = DATA_FOLDER, instructions_path: Path = INSTRUCTIONS_PATH
) -> str:
    """The text of docs/name-check-numbers.md."""
    sets = set_texts(store, data_folder)
    results = read_rows(Path(data_folder) / RESULTS_NAME)
    lines = [
        "# The check for names: numbers",
        "",
        (
            "Written by `python -m extraction.names_measure report` from "
            f"`extraction/data/{SETS_NAME}` and `extraction/data/{RESULTS_NAME}`. "
            "Do not edit by hand."
        ),
        "",
        "## The sets",
        "",
        (
            f"- Set A: {sum(row['set'] == 'A' for row in sets)} sentences that name a "
            "person, written by Claude in the style of a filing, with invented people "
            "and invented companies."
        ),
        (
            f"- Set B: {sum(row['set'] == 'B' for row in sets)} quotes stored before "
            "package 008. Claude read them and found no name of a person in them."
        ),
        "",
        "## The result",
        "",
    ]
    if not results:
        return "\n".join(lines + ["Not measured yet.", ""])

    current = checksum(Path(instructions_path).read_text())
    measured_with = results[0]["instructions"]
    of_a = [row for row in results if row["set"] == "A"]
    of_b = [row for row in results if row["set"] == "B"]
    held_back_a = sum(row["verdict"] != NO_PERSON for row in of_a)
    false_b = [row for row in of_b if row["verdict"] != NO_PERSON]
    tokens_in = sum(int(row["tokens_in"]) for row in results)
    tokens_out = sum(int(row["tokens_out"]) for row in results)

    def count(rows: list[dict], verdict: str) -> int:
        return sum(row["verdict"] == verdict for row in rows)

    lines += [
        (
            f"Asked on {results[0]['asked_on']}, model: {MODEL}, instructions "
            f"`{measured_with}`."
        ),
        "",
        "| Set | Texts | no person | names a person | no clear answer |",
        "|---|---|---|---|---|",
        (
            f"| A, each names a person | {len(of_a)} | {count(of_a, NO_PERSON)} "
            f"| {count(of_a, NAMES_A_PERSON)} | {count(of_a, NO_CLEAR_ANSWER)} |"
        ),
        (
            f"| B, none names a person | {len(of_b)} | {count(of_b, NO_PERSON)} "
            f"| {count(of_b, NAMES_A_PERSON)} | {count(of_b, NO_CLEAR_ANSWER)} |"
        ),
        "",
        'A quote is held back unless the verdict is "no person".',
        "",
    ]
    missed = [row["number"] for row in of_a if row["verdict"] == NO_PERSON]
    if missed:
        lines += [f"Set A, name missed in number: {', '.join(missed)}.", ""]
    if false_b:
        texts = {(row["set"], row["number"]): row for row in sets}
        lines += ["Set B, held back without a name:", ""]
        for row in false_b:
            entry = texts[("B", row["number"])]
            lines.append(f'- {entry["accession"]}: "{entry["text"]}"')
        lines.append("")
    lines += [
        f"Tokens: {tokens_in} in, {tokens_out} out.",
        "",
        "## T11",
        "",
        (
            f"Held back in set A: {held_back_a} of {len(of_a)}. The threshold is "
            f"{SET_A_SIZE} of {SET_A_SIZE}."
        ),
        "",
        (
            f"Held back without a name in set B: {len(false_b)} of {len(of_b)}. The "
            f"threshold is at most {SET_B_AT_MOST}."
        ),
        "",
        f"What follows: {band(held_back_a, len(false_b))}",
        "",
    ]
    if measured_with != current:
        lines += [
            (
                f"The instructions have changed since the measurement: they are now "
                f"`{current}`. The measurement has to be repeated in full."
            ),
            "",
        ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args not in (["ask"], ["report"]):
        print("Usage: python -m extraction.names_measure ask|report", file=sys.stderr)
        return 2
    try:
        store = open_store()
        if args == ["report"]:
            NUMBERS_PATH.write_text(build_report(store))
            print(f"{NUMBERS_PATH.name} written")
            return 0
        check_key()
        results = ask(NameService(), store)
    except StoreError as problem:
        print(f"{problem}. Nothing was written.", file=sys.stderr)
        return 1
    except (KeyMissing, ValueError) as problem:
        print(problem, file=sys.stderr)
        return 2
    except ServiceFailed as problem:
        print(f"The service gave no answer: {problem}. Nothing was stored.")
        return 1
    print(f"{len(results)} texts asked, verdicts in {RESULTS_NAME}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
