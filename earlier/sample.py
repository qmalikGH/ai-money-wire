"""Draw the sample of spec 010: 20 earlier deals, with the seed 20261213.

Usage:
    python -m earlier.sample

Writes earlier/data/sample.csv, one row per drawn deal, in the order drawn.
It refuses to draw again once the file exists: the sample was committed
before Claude looked for its first filing (criterion 1). The deals come from
the table earlier_deals (spec 014), so a draw needs SUPABASE_URL.
"""

import csv
import random
import sys

from database.store import StoreError, open_store
from earlier.files import SAMPLE_PATH, SAMPLE_SIZE, SEED


def draw(deal_ids: list[str], seed: int = SEED, size: int = SAMPLE_SIZE) -> list[str]:
    """The same ids for the same deals and seed, whatever their order."""
    return random.Random(seed).sample(sorted(deal_ids), size)


def deal_ids(store) -> list[str]:
    return [row["deal"] for row in store.rows("earlier_deals")]


def main() -> int:
    if SAMPLE_PATH.exists():
        print("The sample was drawn before. Nothing changed.")
        return 0
    try:
        drawn = draw(deal_ids(open_store()))
    except StoreError as problem:
        print(problem, file=sys.stderr)
        return 1
    with SAMPLE_PATH.open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["order", "deal"])
        writer.writerows(enumerate(drawn, start=1))
    print(f"{len(drawn)} deals drawn into earlier/data/sample.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
