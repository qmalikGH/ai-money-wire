"""Puts the rows of the page into deals (spec 012).

Usage:
    python -m deals.group

A row of the page is an answer "yes" or "borderline" whose quote was found
word for word. Two rows are one deal when all three hold (spec 012, "When two
rows are the same deal"):

1. The same two companies: the same company files both, or each of the two
   filers is the other party of the other's row.
2. The other party is the same company by its key. Where it is not named in
   one of the rows, the amounts decide alone: both give one, in the same
   currency, and they agree within 1 %.
3. Where both rows name the other party, the amounts agree within 1 %, or at
   least one of the rows gives none. And the two filings are at most 120 days
   apart.

The kind of deal does not count. In doubt, two rows stay two deals. No model
is asked.

A row keeps the deal it was put into: a run puts only the rows that have no
deal yet, the oldest filing day first, each into the first deal it belongs
to, or into a deal of its own. The number of a deal is the accession number
of its first filing, so it stays when a filing joins.

First the program gives every company of the rows and of the earlier deals
its key (deals.companies). Only a name the table of names does not hold yet
may need the SEC's list of companies, one request at most. The program prints
counts, no quote and no text of a filing.

It reads and writes the tables of the database (spec 014), so it needs
SUPABASE_URL.
"""

import sys
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path

from database.store import StoreError, holding_lock, open_store
from deals.companies import add_names, earlier_names, is_unnamed, sec_list
from deals.files import AMOUNT_TOLERANCE, MAX_DAYS_APART, SEC_LIST_ADDRESS
from extraction.files import INSTRUCTIONS_PATH, checksum
from fields.answer import ANSWERED
from fields.sets import is_row
from source_check.sec_client import (
    ContactStringMissing,
    SecClient,
    read_contact_string,
)

# The columns of an earlier deal that name companies
EARLIER_COLUMNS = ("provider", "buyer", "financiers")
# How a deal names a party that is not named and not described
NOT_NAMED = "a party not named"


# Reading


def page_rows(store, instructions_path: Path = INSTRUCTIONS_PATH) -> list[dict]:
    """The rows of the page: the answers "yes" and "borderline" with a quote found."""
    instructions = checksum(Path(instructions_path).read_text())
    filings = {row["accession"]: row for row in store.rows("filings")}
    rows = []
    for answer in store.rows("answers"):
        if not is_row(answer) or answer["instructions"] != instructions:
            continue
        if answer["quote_check"] != "found":
            continue
        filing = filings[answer["accession"]]
        rows.append(
            {
                "accession": answer["accession"],
                "day": filing["day"],
                "cik": filing["cik"],
                "company": filing["company"],
            }
        )
    return sorted(rows, key=lambda row: (row["day"], row["accession"]))


def stored_fields(store) -> dict[str, dict]:
    """The fields of the rows, without the answers that failed."""
    return {
        row["accession"]: row
        for row in store.rows("fields")
        if row["state"] == ANSWERED
    }


def earlier_values(earlier_deals: list[dict]) -> list[str]:
    """Every value of the earlier deals that may name companies, once each."""
    values = []
    for deal in earlier_deals:
        for column in EARLIER_COLUMNS:
            if deal[column] and deal[column] not in values:
                values.append(deal[column])
    return values


# The facts of a row that decide its deal


def amount_of(stored: dict | None) -> tuple[Decimal, str] | None:
    """The amount of a row and its unit, or None where it gives none."""
    if not stored or stored["amount_stated"] not in ("exact", "up to"):
        return None
    if not stored["amount"]:
        return None
    return Decimal(stored["amount"]), stored["amount_unit"]


def facts(row: dict, stored: dict | None, keys: dict[str, str]) -> dict:
    """The filer's key, the other party's key or None, and the amount of a row."""
    other = stored["other_party"] if stored else ""
    return {
        "accession": row["accession"],
        "day": row["day"],
        "filer": keys[row["company"]],
        "other": None if is_unnamed(other) else keys[other],
        "described": other,
        "amount": amount_of(stored),
    }


def amounts_agree(one, other) -> bool:
    """Both amounts in the same unit, at most 1 % apart."""
    if one is None or other is None or one[1] != other[1]:
        return False
    larger = max(one[0], other[0])
    return abs(one[0] - other[0]) <= Decimal(str(AMOUNT_TOLERANCE)) * larger


def same_deal(one: dict, other: dict) -> bool:
    """True when the two rows are one deal under the rule of spec 012."""
    days = abs(date.fromisoformat(one["day"]) - date.fromisoformat(other["day"]))
    if days.days > MAX_DAYS_APART:
        return False
    if one["filer"] == other["filer"]:
        if one["other"] is None or other["other"] is None:
            return amounts_agree(one["amount"], other["amount"])
        if one["other"] != other["other"]:
            return False
    elif not (one["filer"] == other["other"] and other["filer"] == one["other"]):
        return False
    # Both name the same two companies
    if one["amount"] is None or other["amount"] is None:
        return True
    return amounts_agree(one["amount"], other["amount"])


def assign(all_facts: list[dict], before: dict[str, str]) -> dict[str, str]:
    """The deal of every row: the one it had, or the first it belongs to.

    "all_facts" is in the order of the filing days. "before" holds the deal of
    each row that had one.
    """
    deals = {
        fact["accession"]: before[fact["accession"]]
        for fact in all_facts
        if fact["accession"] in before
    }
    members: dict[str, list[dict]] = {}
    for fact in all_facts:
        if fact["accession"] in deals:
            members.setdefault(deals[fact["accession"]], []).append(fact)
    for fact in all_facts:
        if fact["accession"] in deals:
            continue
        for deal, filings in members.items():
            if any(same_deal(fact, filing) for filing in filings):
                break
        else:
            deal = fact["accession"]
            members[deal] = []
        deals[fact["accession"]] = deal
        members[deal].append(fact)
    return deals


def deal_rows(
    all_facts: list[dict], deals: dict[str, str], shown: dict[str, str]
) -> list[dict]:
    """One row per deal: its companies by their names, its filings and days."""
    by_deal: dict[str, list[dict]] = {}
    for fact in all_facts:
        by_deal.setdefault(deals[fact["accession"]], []).append(fact)
    rows = []
    for deal, filings in by_deal.items():
        first = filings[0]
        other = shown.get(first["other"]) if first["other"] else None
        if other is None:
            named = [f for f in filings if f["other"]]
            other = shown[named[0]["other"]] if named else described(filings)
        rows.append(
            {
                "deal": deal,
                "companies": f"{shown[first['filer']]} and {other}",
                "filings": len(filings),
                "first_day": filings[0]["day"],
                "last_day": filings[-1]["day"],
            }
        )
    return sorted(rows, key=lambda row: (row["first_day"], row["deal"]))


def described(filings: list[dict]) -> str:
    """How a deal names a party that no filing of it names: as the filing describes it."""
    for fact in filings:
        text = fact["described"].strip()
        if text and text.lower() != "not stated":
            return text
    return NOT_NAMED


# A run


def update(
    store,
    load_sec_list: Callable[[], dict[str, str]],
    instructions_path: Path = INSTRUCTIONS_PATH,
) -> dict[str, int]:
    """Gives every company its key and puts every row into its deal.

    Writes the tables companies, deals and deal_filings in one go. Returns
    how many deals are new and how many deals got a new filing.
    """
    rows = page_rows(store, instructions_path)
    fields = stored_fields(store)
    names = [(row["company"], row["cik"]) for row in rows]
    names += [
        (fields[r["accession"]]["other_party"], "")
        for r in rows
        if r["accession"] in fields
    ]
    earlier = earlier_names(store.rows("earlier_names"))
    for value in earlier_values(store.rows("earlier_deals")):
        names += [(name, "") for name in earlier.get(value, [])]
    companies = add_names(store.rows("companies"), names, load_sec_list)

    keys = {row["name"]: row["key"] for row in companies}
    shown = {row["key"]: row["shown"] for row in companies}
    all_facts = [facts(row, fields.get(row["accession"]), keys) for row in rows]
    before = {row["accession"]: row["deal"] for row in store.rows("deal_filings")}
    deals = assign(all_facts, before)
    store.replace(
        {
            "companies": companies,
            "deals": deal_rows(all_facts, deals, shown),
            "deal_filings": [
                {
                    "deal": deals[fact["accession"]],
                    "accession": fact["accession"],
                    "day": fact["day"],
                    "filer": fact["filer"],
                    "other_party": fact["other"] or "",
                }
                for fact in all_facts
            ],
        }
    )
    old_deals = set(before.values())
    new = {deals[a] for a in deals if a not in before}
    return {
        "new_deals": len(new - old_deals),
        "joined_deals": len(new & old_deals),
    }


class ListMissing(Exception):
    """The SEC's list of companies could not be read. Nothing was written."""


def fetch_sec_list(client: SecClient) -> dict[str, str]:
    """The SEC's list of companies with a ticker, one request."""
    response = client.fetch(SEC_LIST_ADDRESS)
    if response.status != 200:
        raise ListMissing(f"The SEC's list of companies answered {response.status}")
    return sec_list(response.body)


def main() -> int:
    from deals.files import sec_client

    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2
    try:
        store = open_store()
        with holding_lock(store, "deals"):
            done = update(
                store,
                lambda: fetch_sec_list(sec_client("deals", contact_string, store)),
            )
        deals = store.rows("deals")
    except (StoreError, ListMissing) as problem:
        print(f"{problem}. Nothing was written.", file=sys.stderr)
        return 1
    several = sum(int(deal["filings"]) > 1 for deal in deals)
    print(
        f"{len(deals)} deals, {several} of them with more than one filing. "
        f"{done['new_deals']} new deals, {done['joined_deals']} deals got a new filing."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
