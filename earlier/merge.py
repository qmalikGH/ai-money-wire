"""One list of the earlier deals, from the copies of the two lists (spec 010).

Usage:
    python -m earlier.merge

Reads earlier/data/ledger.csv, tracker.csv and merges.csv, and writes the
table earlier_deals of the database (spec 014): one row per deal announced
before the page starts (2026-12-01). A deal that both lists name, as
merges.csv says, is one row with the ledger's values, and the column also_in
names the tracker. It needs SUPABASE_URL.

The columns say who is on which side, in the words of each list:

- provider: the ledger's providers, or the company the tracker's deal is for
- buyer: the ledger's buyers. The tracker has none
- financiers: the ledger's financiers, or the tracker's investors

Safe to run twice: it writes the same rows from the same copies.
"""

import csv
import sys
from pathlib import Path

from database.store import StoreError, holding_lock, open_store
from earlier.files import (
    LEDGER_PATH,
    MERGES_PATH,
    PAGE_STARTS,
    TRACKER_PATH,
)
from source_check.ledger import split_ledger

DEAL_COLUMNS = [
    "deal",
    "list",
    "announced",
    "provider",
    "buyer",
    "financiers",
    "kind",
    "amount_usd",
    "status",
    "also_in",
    "sec_sources",
]


def read_copy(path: Path) -> list[dict]:
    return split_ledger(path.read_text(encoding="utf-8"))[1]


def read_merges(path: Path = MERGES_PATH) -> list[dict]:
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def from_ledger(row: dict) -> dict:
    return {
        "deal": row["id"],
        "list": "ledger",
        "announced": row["announced"],
        "provider": row["providers"],
        "buyer": row["buyers"],
        "financiers": row["financiers"],
        "kind": row["deal_type"],
        "amount_usd": row["amount_usd"],
        "status": row["status"],
        "also_in": "",
        "sec_sources": row["sources"],
    }


def from_tracker(row: dict) -> dict:
    return {
        "deal": row["id"],
        "list": "tracker",
        "announced": row["date"],
        "provider": row["company"],
        "buyer": "",
        "financiers": row["investors"],
        "kind": row["type"],
        "amount_usd": row["amountUSD"],
        "status": "confirmed" if row["confirmed"] == "true" else "not confirmed",
        "also_in": "",
        "sec_sources": row["source"],
    }


def earlier_deals(
    ledger: list[dict], tracker: list[dict], merges: list[dict]
) -> list[dict]:
    """The deals before PAGE_STARTS, merged, newest first."""
    merged_into = {m["tracker_id"]: m["ledger_id"] for m in merges}
    deals = {row["id"]: from_ledger(row) for row in ledger}
    for row in tracker:
        if row["id"] in merged_into:
            deals[merged_into[row["id"]]]["also_in"] = "tracker"
        else:
            deals[row["id"]] = from_tracker(row)
    kept = [d for d in deals.values() if d["announced"] < PAGE_STARTS]
    return sorted(kept, key=lambda d: (d["announced"], d["deal"]), reverse=True)


def main() -> int:
    deals = earlier_deals(
        read_copy(LEDGER_PATH), read_copy(TRACKER_PATH), read_merges()
    )
    try:
        store = open_store()
        with holding_lock(store, "earlier.merge"):
            store.replace({"earlier_deals": deals})
    except StoreError as problem:
        print(problem, file=sys.stderr)
        return 1
    print(f"{len(deals)} earlier deals written to the table earlier_deals")
    return 0


if __name__ == "__main__":
    sys.exit(main())
