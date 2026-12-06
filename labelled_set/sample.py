"""The labelled set of spec 002: parts R, K and P, and Q's 30.

Usage:
    python -m labelled_set.sample

The three parts (spec 002, "The samples", "Part K", "Part P"):

- part R: 200 filings of data/source.csv, drawn with the seed 20261206
- part K: the 31 filings of type 8-K that report a deal of the ledger in
  package 001 (outcomes 1 and 2 in source_check/data/coverage.csv)
- part P: the 111 filings labelled in package 001
  (source_check/data/labelling_set.csv)

A filing in more than one part has one row, which names each of its parts,
and it is labelled once.

Q's 30 are drawn with the same seed, right after part R: 10 from part K, 10
from the filings of part R whose cut holds an AI word, and 10 from the other
filings of part R. A filing of part P is never drawn for Q. Which filings hold
an AI word is in data/cut.csv, which fetch.py writes from the fetched filings.
So the program runs twice: before fetch.py it draws the three parts, after
fetch.py it also draws Q's 30.

Writes data/labelled_set.csv. Once Q's 30 are drawn, it also writes
data/q_list.csv, the list Q gets: accession number and link only, sorted by
accession number, so it does not show from which part a filing comes.
"""

import random
import sys

from labelled_set.files import (
    COVERAGE_PATH,
    COVERAGE_SEARCHED_PATH,
    CUT_PATH,
    LABELLING_SET_001_PATH,
    Q_LIST_PATH,
    SET_PATH,
    SOURCE_PATH,
    read_rows,
    write_rows,
)
from source_check.crosscheck import index_page_address

SEED = 20261206
SIZE_OF_R = 200
Q_FROM_K = 10
Q_WITH_AI_WORD = 10
Q_WITHOUT_AI_WORD = 10

SET_COLUMNS = [
    "accession",
    "cik",
    "form",
    "filed",
    "part_r",
    "part_k",
    "part_p",
    "for_q",
]
Q_LIST_COLUMNS = ["accession", "link"]


def part_k_filings() -> dict[str, dict]:
    """Accession number -> CIK, form and day filed, for every filing of part K."""
    ciks = {
        (row["deal"], row["accession"]): row["cik"]
        for row in read_rows(COVERAGE_SEARCHED_PATH)
    }
    filings = {}
    for row in read_rows(COVERAGE_PATH):
        if row["outcome"] in ("1", "2") and row["form"] == "8-K":
            filings.setdefault(
                row["accession"],
                {
                    "cik": ciks[(row["deal"], row["accession"])],
                    "form": row["form"],
                    "filed": row["filed"],
                },
            )
    return filings


def part_p_filings() -> dict[str, dict]:
    """Accession number -> CIK, form and day filed, for every filing of part P."""
    return {
        row["accession"]: {
            "cik": row["cik"],
            "form": row["form"],
            "filed": row["filed"],
        }
        for row in read_rows(LABELLING_SET_001_PATH)
    }


def source_filings() -> dict[str, dict]:
    """Accession number -> CIK, form and day filed, for every filing of the source."""
    return {
        row["accession"]: {"cik": row["cik"], "form": row["form"], "filed": row["day"]}
        for row in read_rows(SOURCE_PATH)
    }


def draw(
    source: list[str],
    part_k: list[str],
    part_p: list[str],
    ai_word: dict[str, bool] | None = None,
) -> tuple[list[str], list[str]]:
    """Part R, and Q's 30 if it is known which filings of part R hold an AI word.

    Every list is sorted before a draw, so the same files always give the same
    filings. Q's 30 come from the same chance as part R, after it.
    """
    chance = random.Random(SEED)
    part_r = sorted(chance.sample(sorted(source), SIZE_OF_R))
    if ai_word is None:
        return part_r, []

    # Q has seen Claude's labels of part P in package 001, so none goes to Q.
    labelled_in_001 = set(part_p)
    from_k = chance.sample(
        sorted(a for a in part_k if a not in labelled_in_001), Q_FROM_K
    )
    rest_of_r = [a for a in part_r if a not in labelled_in_001 and a not in from_k]
    with_word = chance.sample(
        sorted(a for a in rest_of_r if ai_word[a]), Q_WITH_AI_WORD
    )
    without_word = chance.sample(
        sorted(a for a in rest_of_r if not ai_word[a]), Q_WITHOUT_AI_WORD
    )
    return part_r, sorted(from_k + with_word + without_word)


def set_rows(
    part_r: list[str],
    part_k: dict[str, dict],
    part_p: dict[str, dict],
    source: dict[str, dict],
    for_q: list[str],
) -> list[dict]:
    """One row per filing of the labelled set, sorted by accession number."""
    facts = source | part_p | part_k
    rows = []
    for accession in sorted(set(part_r) | set(part_k) | set(part_p)):
        rows.append(
            {"accession": accession}
            | facts[accession]
            | {
                "part_r": "yes" if accession in part_r else "no",
                "part_k": "yes" if accession in part_k else "no",
                "part_p": "yes" if accession in part_p else "no",
                "for_q": "yes" if accession in for_q else "no",
            }
        )
    return rows


def q_list_rows(rows: list[dict]) -> list[dict]:
    return [
        {
            "accession": row["accession"],
            "link": index_page_address(row["cik"], row["accession"]),
        }
        for row in rows
        if row["for_q"] == "yes"
    ]


def read_ai_words() -> dict[str, bool] | None:
    """Accession number -> whether its cut holds an AI word, once fetch.py has run."""
    if not CUT_PATH.exists():
        return None
    return {row["accession"]: row["ai_word"] == "yes" for row in read_rows(CUT_PATH)}


def main() -> int:
    source = source_filings()
    part_k = part_k_filings()
    part_p = part_p_filings()
    ai_word = read_ai_words()

    part_r, for_q = draw(list(source), list(part_k), list(part_p), ai_word)
    rows = set_rows(part_r, part_k, part_p, source, for_q)
    write_rows(rows, SET_PATH, SET_COLUMNS)
    print(
        f"{len(rows)} filings in the labelled set: part R {len(part_r)}, "
        f"part K {len(part_k)}, part P {len(part_p)}"
    )

    if for_q:
        write_rows(q_list_rows(rows), Q_LIST_PATH, Q_LIST_COLUMNS)
        print(f"{len(for_q)} filings drawn for Q, listed in {Q_LIST_PATH}")
    else:
        print("Q's 30 are not drawn yet: run fetch.py, then this program again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
