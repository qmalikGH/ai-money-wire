"""Groups and random samples of spec 001, from the search results.

Usage:
    python -m source_check.sample

The filings of the search "ai_phrase", 8-K/A included, are the ones the
groups are made of: this variant matches the reported 637 filings (spec 001,
"The search"). Each filing belongs to one group, by its item codes:

- A: item 1.01
- B: no item 1.01, no item 2.02, and item 7.01 or 8.01
- C: item 2.02 and no item 1.01
- D: all others

With the seed 20261205, in this order, the program draws:

1. 40 filings of group B, to be labelled with all of group A
2. 10 filings of group A and 5 of the 40 from step 1, for Q to label
3. one filing day, for the cross-check (criterion 10)

The filings are sorted by accession number before each draw, so the same
search results always give the same samples. Writes data/labelling_set.csv:
every filing to label, and whether Q labels it as well.
"""

import csv
import random
from pathlib import Path

from source_check.sec_client import PACKAGE_FOLDER

HITS_PATH = PACKAGE_FOLDER / "data" / "search_hits.csv"
LABELLING_SET_PATH = PACKAGE_FOLDER / "data" / "labelling_set.csv"

GROUP_SEARCH = "ai_phrase"
SEED = 20261205
SIZE_OF_B_SAMPLE = 40
Q_FROM_A = 10
Q_FROM_B = 5

LABELLING_SET_COLUMNS = [
    "accession",
    "group",
    "form",
    "filed",
    "cik",
    "company",
    "for_q",
]


def read_hits(path: Path = HITS_PATH) -> list[dict]:
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def filings_of(hits: list[dict], search: str) -> dict[str, dict]:
    """One row per filing found by a search: the first of its documents."""
    filings = {}
    for row in hits:
        if row["search"] == search:
            filings.setdefault(row["accession"], row)
    return filings


def group_of(items: str) -> str:
    codes = set(items.split())
    if "1.01" in codes:
        return "A"
    if "2.02" in codes:
        return "C"
    if codes & {"7.01", "8.01"}:
        return "B"
    return "D"


def draw(filings: dict[str, dict]) -> tuple[list[str], list[str], str]:
    """The 40 of group B, the 15 for Q, and the day for the cross-check."""
    group_a = sorted(a for a, row in filings.items() if group_of(row["items"]) == "A")
    group_b = sorted(a for a, row in filings.items() if group_of(row["items"]) == "B")
    days = sorted({row["filed"] for row in filings.values()})

    chance = random.Random(SEED)
    b_sample = sorted(chance.sample(group_b, SIZE_OF_B_SAMPLE))
    for_q = sorted(chance.sample(group_a, Q_FROM_A) + chance.sample(b_sample, Q_FROM_B))
    day = chance.choice(days)
    return b_sample, for_q, day


def labelling_set(filings: dict[str, dict]) -> list[dict]:
    b_sample, for_q, _ = draw(filings)
    rows = []
    for accession, row in sorted(filings.items()):
        group = group_of(row["items"])
        if group == "A" or accession in b_sample:
            rows.append(
                {
                    "accession": accession,
                    "group": group,
                    "form": row["form"],
                    "filed": row["filed"],
                    "cik": row["cik"],
                    "company": row["company"],
                    "for_q": "yes" if accession in for_q else "no",
                }
            )
    return rows


def write_labelling_set(rows: list[dict], path: Path = LABELLING_SET_PATH) -> None:
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(
            file, fieldnames=LABELLING_SET_COLUMNS, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    filings = filings_of(read_hits(), GROUP_SEARCH)
    rows = labelling_set(filings)
    write_labelling_set(rows)
    _, _, day = draw(filings)
    print(
        f"{len(rows)} filings to label, {sum(r['for_q'] == 'yes' for r in rows)} of "
        f"them for Q as well. Day for the cross-check: {day}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
