"""The floor of each company in the AI stack (spec 015, "The floors").

Usage:
    python -m deals.floors              how many companies stand on each floor
    python -m deals.floors place FILE   writes Claude's placements into the table

The rule is docs/floors.md. Claude places each company by hand, with one
sentence why. FILE is a CSV file with the columns key, floor and why; each of
its rows replaces the row of its key in the table company_floors, and the
other rows stay. Running it twice with the same file changes nothing. No
model is asked and no request goes to the SEC.

It reads and writes the tables of the database (spec 014), so it needs
SUPABASE_URL.
"""

import csv
import sys
from pathlib import Path

from database.store import StoreError, holding_lock, open_store
from deals.companies import shown_names
from deals.files import BY_CLAUDE

# The seven floors, from top to bottom: the key in the table and the name on
# the page (docs/floors.md, "The seven floors")
FLOORS = (
    ("money", "Money"),
    ("models", "Models & software"),
    ("cloud", "Cloud & computing"),
    ("data-centres", "Data centres"),
    ("chips", "Chips & hardware"),
    ("power", "Power & land"),
    ("outside", "Outside the AI stack"),
)
FLOOR_NAMES = dict(FLOORS)
# Where a company stands that has no row yet
NOT_PLACED = "Not placed yet"


def problems_of(rows: list[dict], company_rows: list[dict]) -> list[str]:
    """What is wrong with the placements, against the table companies.

    Every key of the companies has one row, with a floor of the rule, one
    sentence why that ends in a full stop and holds no line break, and Claude
    as the one who placed it. No row names a key the companies do not hold.
    """
    keys = set(shown_names(company_rows))
    problems = []
    seen = set()
    for row in rows:
        key = row["key"]
        if key in seen:
            problems.append(f"{key}: two rows")
        seen.add(key)
        if key not in keys:
            problems.append(f"{key}: not a key of the table companies")
        if row["floor"] not in FLOOR_NAMES:
            problems.append(f"{key}: no floor of the rule")
        why = row["why"].strip()
        if not why.endswith(".") or "\n" in why or why != row["why"]:
            problems.append(f"{key}: not one sentence why")
        if row["by"] != BY_CLAUDE:
            problems.append(f"{key}: not placed by Claude")
    missing = sorted(keys - seen)
    if missing:
        problems.append(f"{len(missing)} keys without a floor, such as {missing[0]}")
    return problems


def floor_of(rows: list[dict]) -> dict[str, str]:
    """The floor of each key that has one."""
    return {row["key"]: row["floor"] for row in rows}


def counts(rows: list[dict], company_rows: list[dict]) -> dict[str, int]:
    """How many keys stand on each floor, and under "Not placed yet"."""
    placed = floor_of(rows)
    found = {name: 0 for name in [*FLOOR_NAMES.values(), NOT_PLACED]}
    for key in shown_names(company_rows):
        floor = placed.get(key)
        found[FLOOR_NAMES.get(floor, NOT_PLACED)] += 1
    return found


def read_placements(path: Path) -> list[dict]:
    """Claude's placements from a CSV file with the columns key, floor and why."""
    with Path(path).open(newline="", encoding="utf-8") as file:
        return [
            {
                "key": row["key"],
                "floor": row["floor"],
                "why": row["why"],
                "by": BY_CLAUDE,
            }
            for row in csv.DictReader(file)
        ]


def placed(old: list[dict], new: list[dict]) -> list[dict]:
    """The rows of the table with the new placements: a new row replaces the
    row of its key, the other rows stay."""
    rows = {row["key"]: row for row in old}
    rows.update({row["key"]: row for row in new})
    return [rows[key] for key in sorted(rows)]


def place(store, new: list[dict]) -> list[dict]:
    """Writes the placements into the table company_floors.

    Stops before it writes anything if the table would break the rule, except
    for keys that have no row yet: those stand under "Not placed yet".
    """
    rows = placed(store.rows("company_floors"), new)
    problems = [
        problem
        for problem in problems_of(rows, store.rows("companies"))
        if "keys without a floor" not in problem
    ]
    if problems:
        raise StoreError("nothing placed: " + "; ".join(problems[:5]))
    store.replace({"company_floors": rows})
    return rows


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args and (args[0] != "place" or len(args) != 2):
        print("Usage: python -m deals.floors [place FILE]", file=sys.stderr)
        return 2
    try:
        store = open_store()
        if args:
            new = read_placements(Path(args[1]))
            with holding_lock(store, "deals.floors"):
                place(store, new)
            print(f"{len(new)} placements written")
        found = counts(store.rows("company_floors"), store.rows("companies"))
    except (StoreError, OSError, KeyError) as problem:
        print(f"deals.floors: {problem}", file=sys.stderr)
        return 1
    for name, count in found.items():
        print(f"{name}: {count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
