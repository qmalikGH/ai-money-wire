"""The deals and the companies as the start page reads them: each deal with its
title and its companies, each company with its name, its floor and its seat.

The class wrote the hidden details of the report of 2026-12-14 too, until the
report was removed (spec 024, part B).
"""

from decimal import Decimal

from deals.companies import earlier_names
from deals.floors import floor_of
from page.map import company_names, converted, in_words
from page.places import read_lists
from page.stack import UNPLACED, floor_list, seat_points

# The words of a deal


def panel_id(fact: dict) -> str:
    """The key of a deal: of a filing or of a list."""
    return ("deal-" if fact["from_filing"] else "earlier-") + fact["deal"]


def big_amount(fact: dict) -> str:
    """The amount of a deal as the page shows it: "$1.5 billion", or "≈ $10
    billion (13.4 trillion KRW)" for one in another currency."""
    if fact["amount"] is None:
        return "No amount stated"
    start = "Up to " if fact["stated"] == "up to" else ""
    amount = fact["amount"]
    if fact["unit"] != "USD":
        if fact["usd"] is None:
            return f"{start}{in_words(amount)} {fact['unit']}"
        return start + converted(amount, fact["unit"], fact["usd"])
    for size_of, unit in ((Decimal(10) ** 9, "billion"), (Decimal(10) ** 6, "million")):
        if amount >= size_of:
            digits = f"{amount / size_of:,.2f}".rstrip("0").rstrip(".")
            return f"{start}${digits} {unit}"
    return f"{start}${amount:,.0f}"


class Details:
    """The deals and the companies, read once."""

    def __init__(self, store, facts: list[dict], groups: list[dict]):
        self.facts = facts
        self.filing_facts = [fact for fact in facts if fact["from_filing"]]
        self.listed_facts = [fact for fact in facts if not fact["from_filing"]]
        self.groups = {group["deal"]: group for group in groups}
        self.names = company_names(store)
        self.keys = sorted(self.names)
        floor_rows = store.rows("company_floors")
        self.floor_of = floor_of(floor_rows)
        seat_rows = store.rows("company_seats")
        self.seat_row = {row["key"]: row for row in seat_rows}
        # The point of each seat that the lists of page/geo/ place
        self.seats = seat_points(seat_rows, read_lists())
        self.floors = floor_list(self.keys, self.floor_of)
        company_rows = store.rows("companies")
        self.key_of_name = {row["name"]: row["key"] for row in company_rows}
        self.earlier_names = earlier_names(store.rows("earlier_names"))
        self.listed = {
            deal["deal"]: deal
            for deal in store.rows("earlier_deals")
            if deal["deal"] in {fact["deal"] for fact in self.listed_facts}
        }
        # The companies of each deal: the filer and the other party of each of
        # its filings, or every company that a list names for it
        self.companies_of: dict[str, list[str]] = {}
        for row in store.rows("deal_filings"):
            named = self.companies_of.setdefault("deal-" + row["deal"], [])
            for key in (row["filer"], row["other_party"]):
                if key and key not in named:
                    named.append(key)
        for deal in self.listed.values():
            named = []
            for column in ("provider", "buyer", "financiers"):
                for key in self.keys_named(deal[column]):
                    if key not in named:
                        named.append(key)
            self.companies_of["earlier-" + deal["deal"]] = named

    def floor(self, key: str) -> str:
        return self.floor_of.get(key, UNPLACED)

    def keys_named(self, value: str) -> list[str]:
        """The keys of the companies that a value of a list names."""
        names = self.earlier_names.get(value, [])
        return [self.key_of_name[name] for name in names if name in self.key_of_name]

    def title(self, fact: dict) -> str:
        """Who pays whom, or the companies of a deal without a payer."""
        if fact["payer"]:
            return f"{self.names[fact['payer']]} pays {self.names[fact['receiver']]}"
        if fact["from_filing"]:
            return fact["companies"]
        deal = self.listed[fact["deal"]]
        parts = []
        for column in ("provider", "buyer", "financiers"):
            if deal[column]:
                keys = self.keys_named(deal[column])
                text = ", ".join(dict.fromkeys(self.names[k] for k in keys))
                parts.append(text or deal[column])
        return " and ".join(parts) or "Companies not stated"

    def floor_name(self, floor: str) -> str:
        return dict(self.floors)[floor]
