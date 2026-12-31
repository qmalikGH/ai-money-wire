"""The data of the start page: who pays for the AI boom (spec 018).

story_data() returns one dict with everything the page shows. page/story.py
writes it into the page as JSON, the script page/site/story.js draws it, and
page/check_story.py counts it again from the tables with code of its own.

The deals, the names, the floors and the seats come from page/details.py. A
deal counts here when it counts in the sums
(page.common.counts_in_sums): it is final, names who pays whom, and has
an amount in dollars, stated or converted (spec 025). Each such deal stands in one of three groups:

- Investments: the money goes into a company.
- Orders: a customer buys computing, buildings, chips or the like.
- Not ranked: everything else. The rules stand below, at GROUP_OF_KIND,
  EXCEPTIONS and BACKLOG_BASES, each with its reason.

Since spec 019 only investments and orders make the total of the page and the
dollars of each company: a deal that is not ranked stands in its own list.

In this file a company is its key, and dollars are Decimals, so that no cent
gets lost in a sum. Only the data for the page name a company by its position
in the list "companies", and write dollars in billions.
"""

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from functools import cache

from daily.files import PASSED
from earlier.files import LEDGER_PATH, LICENCE_ADDRESS, LISTS
from earlier.merge import read_copy
from page.common import counts_in_sums, crossings
from page.details import Details, big_amount, panel_id
from page.map import usd
from page.places import (
    GEO_FOLDER,
    UNITED_STATES,
    UNITED_STATES_SHORT,
    city_of,
    country_of,
)

BILLION = Decimal(10) ** 9

# The groups of the deals

# Both bring something to the company that receives them, so the page ranks
# the companies by them
INVESTMENT = "inv"
ORDER = "ord"
RANKED = (INVESTMENT, ORDER)
# Not ranked. A guarantee brings no cash: somebody promises to pay if the
# company cannot
GUARANTEE = "guarantee"
# Not ranked. A takeover pays the old owners, not the company
TAKEOVER = "takeover"
# Not ranked. See EXCEPTIONS
LEASE = "lease"
# Not ranked. The kind is empty: no quote in the filing confirmed it. The
# report says "not stated"
UNSTATED = "unstated"
# Not ranked. All the orders that a company has at a time, as it reports them:
# not one deal, and the ledger does not add them up either (spec 019)
BACKLOG = "backlog"
# How the ledger marks such an amount in its column value_basis
BACKLOG_BASES = ("total_backlog", "order_intake", "program_envelope")

GROUP_OF_KIND = {
    "equity": INVESTMENT,
    "compute equity": INVESTMENT,
    "debt": INVESTMENT,
    "project finance": INVESTMENT,
    "JV": INVESTMENT,
    "cloud services": ORDER,
    "capacity": ORDER,
    "capacity lease": ORDER,
    "chip purchase": ORDER,
    "hardware": ORDER,
    "other": ORDER,
    "backstop guarantee": GUARANTEE,
    "M&A": TAKEOVER,
    "purchase": TAKEOVER,
}
# Single deals whose kind says something else than the deal, by the id of
# their panel in the report
EXCEPTIONS = {
    # Its kind is "hardware", but Apollo buys the equipment and leases it to
    # SpaceX. That is no order to SpaceX and no cash for it
    "deal-0001628280-26-077444": LEASE,
}


class UnknownKind(ValueError):
    """A deal counts in the sums, and no rule says which group it belongs to.

    The build stops, so that no page shows a wrong sum. Q decides the group of
    the kind, and it goes into GROUP_OF_KIND (spec 018, In scope 7).
    """


# What the chapters show

# The most companies in a row of a chapter and on a floor of the city
PLACES = 9
# The floors with a place in the city, in the order of the data
CITY_FLOORS = ("models", "cloud", "data-centres", "money", "chips", "power")
# A company needs this much to stand in the city or among the new names, and
# this much in orders to stand in chapter 5
LEAST = BILLION
# New is a company of these floors that first appeared in this many months,
# the running month included
NEW_FLOORS = ("cloud", "data-centres")
NEW_MONTHS = 6
# Chapters 5 and 6 are about the largest payers of orders, the two labs, and
# chapter 5 shows at most this many backers of each
LABS = 2
BACKERS = 3

# The words for an amount that is a limit, as the ledger marks it
BOUNDS = {"up_to": "up to", "at_least": "at least"}
LICENCE = "CC BY 4.0"
# Names of countries that the page writes shorter than Natural Earth
SHORT_COUNTRIES = {
    UNITED_STATES: UNITED_STATES_SHORT,
    "Hong Kong S.A.R.": "Hong Kong",
}

# The land of the map in Explore: squares of two degrees, in rows from 75
# degrees north down to 53 degrees south
COUNTRIES = GEO_FOLDER / "countries.json"
SQUARE = 2
NORTH = 75
ROWS = 64
COLUMNS = 360 // SQUARE
# The name under which the page draws the land of every other country
OTHER_LAND = "_"


# Numbers


def billions(dollars: Decimal, digits: int = 6) -> float:
    """Dollars as the page gets them: in billions, rounded. The exact sum
    becomes a float first, so that a half rounds as in the prototype."""
    return round(float(dollars / BILLION), digits)


def percent(part: Decimal, whole: Decimal) -> int:
    """A share in whole percent, half a percent up, as the browser rounds."""
    if not whole:
        return 0
    return int((100 * part / whole).quantize(Decimal(1), ROUND_HALF_UP))


# The payers in the words of a list

# How the tracker starts the banks that sell new shares on the market
MARKET_PROGRAM = "At-the-market program via "
# What stands around the names in a list
AROUND_NAMES = re.compile(
    # "$2B equity from Related Digital"
    r"\$[\d.]+B equity from "
    # "MGX (co-leads)"
    r"|\([^)]*\)"
    # "$3B retail"
    r"|~?\$[\d.]+\s*[BMK]?\b[^,;]*"
    # "At-the-market program via BofA"
    rf"|^{re.escape(MARKET_PROGRAM)}"
)


def names_in(text: str) -> list[str]:
    """Every name that a value of a list gives, in its order."""
    parts = re.split(r"[;,]", AROUND_NAMES.sub("", text))
    names = [part.strip() for part in parts]
    return [name for name in names if name and not name.startswith("and others")]


def in_words(text: str) -> str:
    """A value of a list as the page writes it, with every name it gives."""
    if text.startswith(MARKET_PROGRAM):
        text = text.removeprefix(MARKET_PROGRAM) + " (underwriters)"
    text = text.replace(";", ",").replace(", and others", " and others")
    return re.sub(r"\$([\d.]+)B retail", r"$\1 bn from retail investors", text)


# The deals


@dataclass(frozen=True)
class Deal:
    """A deal that counts in the sums, with what the page says of it."""

    group: str
    # The company that pays: the first one, where the source names several
    payer: str
    receiver: str
    dollars: Decimal
    day: str
    # Every company of the deal, on either side
    companies: tuple[str, ...]
    # All payers in the words of the source, and how many it names
    who: str
    payer_count: int
    # "up to", "at least" or ""
    bound: str
    # Its source, as source_of() gives it
    address: str
    label: str
    origin: str
    # How many years it runs, where the ledger says so, else 0 (spec 019)
    term: float = 0.0


def group_of(deal: str, kind: str) -> str:
    """The group of a deal, from the id of its panel and its kind."""
    if deal in EXCEPTIONS:
        return EXCEPTIONS[deal]
    if not kind:
        return UNSTATED
    if kind not in GROUP_OF_KIND:
        raise UnknownKind(
            f'A deal of the kind "{kind}" counts in the sums, and the kind has no '
            "group (GROUP_OF_KIND in page/story_data.py)"
        )
    return GROUP_OF_KIND[kind]


def agents_in(store) -> set[tuple[str, str]]:
    """Each deal with a company that one of its filings calls an agent: a bank
    that lends for a group of lenders. The quote stored with a filing speaks of
    its other party, not of the company that files."""
    quotes = {
        row["accession"]: row["other_party_quote"] for row in store.rows("fields")
    }
    return {
        (row["deal"], row["other_party"])
        for row in store.rows("deal_filings")
        if "administrative agent" in quotes.get(row["accession"], "")
    }


def payers_of(report: Details, fact: dict, agents: set) -> tuple[str, int]:
    """Who pays, as the source says it, and how many names that are.

    A deal of a filing has one payer, and "agents" says where it is an agent.
    In a list the buyer pays the provider, and without both sides the
    financiers pay.
    """
    if fact["from_filing"]:
        name = report.names[fact["payer"]]
        is_agent = (fact["deal"], fact["payer"]) in agents
        return name + (" (agent for the lenders)" if is_agent else ""), 1
    deal = report.listed[fact["deal"]]
    text = deal["financiers"]
    if deal["provider"] and deal["buyer"]:
        text = deal["buyer"]
    return in_words(text), len(names_in(text))


def source_of(report: Details, fact: dict) -> tuple[str, str, str]:
    """The address that the page links for a deal, what stands there, and where
    the deal comes from: "filing" or the list that records it.

    For a deal of a filing the address is the first one in its panel of the
    report. For a deal of a list it is the filing that the list names, or else
    the list.
    """
    if fact["from_filing"]:
        rows = report.groups[fact["deal"]]["rows"]
        return rows[0]["filing_address"], "SEC filing", "filing"
    deal = report.listed[fact["deal"]]
    filings = deal["sec_sources"].split()
    if filings:
        return filings[0], "SEC filing", deal["list"]
    return LISTS[deal["list"]]["page"], "Deal list", deal["list"]


def deals_of(store, report: Details) -> list[Deal]:
    """The deals that count in the sums, in the order of the report."""
    agents = agents_in(store)
    ledger = {row["id"]: row for row in read_copy(LEDGER_PATH)}
    deals = []
    for fact in report.facts:
        if not counts_in_sums(fact):
            continue
        who, payer_count = payers_of(report, fact, agents)
        address, label, origin = source_of(report, fact)
        listed = {} if fact["from_filing"] else ledger.get(fact["deal"], {})
        bound = BOUNDS.get(listed.get("value_qualifier", ""), "")
        group = group_of(panel_id(fact), fact["kind"])
        if listed.get("value_basis") in BACKLOG_BASES:
            group = BACKLOG
        deals.append(
            Deal(
                group=group,
                payer=fact["payer"],
                receiver=fact["receiver"],
                dollars=fact["usd"],
                day=fact["day"],
                companies=tuple(report.companies_of.get(panel_id(fact), ())),
                who=who,
                payer_count=payer_count,
                bound="up to" if fact["stated"] == "up to" else bound,
                address=address,
                label=label,
                origin=origin,
                term=float(listed.get("term_years") or 0),
            )
        )
    return deals


def total_of(deals: list[Deal]) -> Decimal:
    return sum((deal.dollars for deal in deals), Decimal(0))


def ranking(deals: list[Deal], side: str) -> dict[str, Decimal]:
    """The companies on one side of the deals, "payer" or "receiver", with
    their dollars, the most first. Companies with equal sums stand in the
    order in which the deals name them."""
    sums: dict[str, Decimal] = defaultdict(Decimal)
    for deal in deals:
        sums[getattr(deal, side)] += deal.dollars
    return dict(sorted(sums.items(), key=lambda item: -item[1]))


# Who is new


def months_before(month: str, count: int) -> str:
    """The month so many months before, for example 5 before "2026-12"."""
    months = int(month[:4]) * 12 + int(month[5:7]) - 1 - count
    return f"{months // 12}-{months % 12 + 1:02d}"


def first_seen(report: Details) -> dict[str, str]:
    """The day of the first deal of each company, in any role, also of a deal
    that does not count in the sums."""
    days: dict[str, str] = {}
    for fact in report.facts:
        named = [*report.companies_of.get(panel_id(fact), ())]
        named += [key for key in (fact["payer"], fact["receiver"]) if key]
        for key in named:
            days[key] = min(days.get(key, fact["day"]), fact["day"])
    return days


# What the chapters count


class Story:
    """The deals, and what the chapters count from them, by the keys of the
    companies. "month" is the month of the last run, such as "2026-12"."""

    def __init__(self, report: Details, deals: list[Deal], month: str):
        # The order matters: a later value builds on earlier ones
        self.report = report
        # Every deal, the ones that are not ranked too, and the ranked ones,
        # which alone make the total and the dollars of each company
        self.deals = deals
        self.ranked = [deal for deal in deals if deal.group in RANKED]
        self.total = total_of(self.ranked)
        self.received = ranking(self.ranked, "receiver")
        self.paid = ranking(self.ranked, "payer")
        # The deals of each payer and receiver, a pair of companies
        self.pairs: dict[tuple[str, str], list[Deal]] = defaultdict(list)
        for deal in self.ranked:
            self.pairs[(deal.payer, deal.receiver)].append(deal)

        # Chapters 2 and 4: who gets investments and orders, and who pays the
        # orders
        self.largest = sorted(deals, key=lambda deal: -deal.dollars)
        self.investments = [d for d in self.largest if d.group == INVESTMENT]
        self.orders = [d for d in self.largest if d.group == ORDER]
        self.invested = ranking(self.investments, "receiver")
        self.ordered = ranking(self.orders, "receiver")
        self.payers = ranking(self.orders, "payer")

        # Chapter 3
        self.month = month
        self.since = months_before(month, NEW_MONTHS - 1)
        self.seen = first_seen(report)
        self.first_paid = self.first_money()
        self.newcomers = self.new_companies()

        # Chapters 5 and 6
        self.labs = list(self.payers)[:LABS]
        self.backers = self.backers_of_labs()
        self.dependents = self.lab_orders()

        self.city = self.city_companies()
        self.shown = self.shown_companies()
        self.positions = {key: index for index, key in enumerate(self.shown)}

    def receives(self, key: str) -> Decimal:
        return self.received.get(key, Decimal(0))

    def pays(self, key: str) -> Decimal:
        return self.paid.get(key, Decimal(0))

    def volume(self, key: str) -> Decimal:
        return self.receives(key) + self.pays(key)

    def got(self, key: str) -> Decimal:
        """What a company gets from investments and orders."""
        return self.invested.get(key, Decimal(0)) + self.ordered.get(key, Decimal(0))

    def is_on_map(self, key: str) -> bool:
        """Whether a company has a place on the map. One whose deals all state
        0 dollars has none."""
        return key in self.report.seats and self.volume(key) > 0

    # Chapter 3: who is new

    def first_money(self) -> dict[str, str]:
        """The day of the first investment or order of each company that got
        LEAST or more and whose first money came in the last months."""
        days: dict[str, str] = {}
        for deal in sorted(self.deals, key=lambda deal: deal.day):
            if deal.group in RANKED:
                days.setdefault(deal.receiver, deal.day)
        return {
            key: day
            for key, day in days.items()
            if day[:7] >= self.since and self.got(key) >= LEAST
        }

    def new_companies(self) -> list[str]:
        """Of these, the companies of NEW_FLOORS that were in no deal before,
        in no role. New means first seen here, not young."""
        new = [
            key
            for key in self.first_paid
            if self.seen[key][:7] >= self.since and self.report.floor(key) in NEW_FLOORS
        ]
        return sorted(new, key=lambda key: (self.first_paid[key], -self.got(key)))

    # Chapter 5: who puts money into a lab and gets orders from it

    def rounds_of(self, lab: str) -> list[Deal]:
        return [deal for deal in self.investments if deal.receiver == lab]

    def backers_of(self, lab: str) -> dict[str, Decimal]:
        """The companies that a round of the lab names and that get orders of
        LEAST or more from it, with the dollars of these orders, the most
        first. Neither of the labs is one: it has a tower as a lab."""
        orders = ranking([d for d in self.orders if d.payer == lab], "receiver")
        named = dict.fromkeys(
            key for deal in self.rounds_of(lab) for key in deal.companies
        )
        backers = {
            key: orders[key]
            for key in named
            if key not in self.labs and orders.get(key, 0) >= LEAST
        }
        return dict(sorted(backers.items(), key=lambda item: -item[1]))

    def backers_of_labs(self) -> dict[str, dict[str, Decimal]]:
        """The backers that chapter 5 shows beside each lab, at most BACKERS.

        A company has one tower there. A backer of both labs stands beside the
        one that orders more from it, or beside the first if it is the same.
        """
        found = {lab: self.backers_of(lab) for lab in self.labs}
        shown = {lab: {} for lab in self.labs}
        for lab, backers in found.items():
            for key, dollars in backers.items():
                # Of equals max() takes the first
                its_lab = max(self.labs, key=lambda each: found[each].get(key, 0))
                if lab == its_lab and len(shown[lab]) < BACKERS:
                    shown[lab][key] = dollars
        return shown

    # Chapter 6: whose orders depend on the labs

    def lab_orders(self) -> dict[str, dict[str, Decimal]]:
        """For each company with orders from a lab the dollars of each lab, the
        company with the most from the labs first."""
        found: dict[str, dict[str, Decimal]] = {}
        for deal in self.orders:
            lost = found.setdefault(deal.receiver, {})
            if deal.payer in self.labs:
                lost[deal.payer] = lost.get(deal.payer, Decimal(0)) + deal.dollars
        with_labs = [(key, lost) for key, lost in found.items() if lost]
        return dict(sorted(with_labs, key=lambda item: -sum(item[1].values())))

    # Which companies the page shows

    def city_companies(self) -> list[str]:
        """The companies in the city, floor by floor: at most PLACES of each,
        first those that stand in a row of chapter 2, then the largest. A
        company without one of the six floors has no place there."""
        rows = {*list(self.invested)[:PLACES], *list(self.ordered)[:PLACES]}
        city = []
        for floor in CITY_FLOORS:
            on_floor = [
                key
                for key in self.report.keys
                if self.report.floor(key) == floor and self.volume(key) >= LEAST
            ]
            on_floor.sort(key=lambda key: (key not in rows, -self.volume(key)))
            city += sorted(
                on_floor[:PLACES],
                key=lambda key: (-self.receives(key), -self.volume(key)),
            )
        return city

    def shown_companies(self) -> list[str]:
        """Every company that the page can show, the city first. Then the
        companies on the map, the largest first. Then those of the chapters
        that are in neither: their head office or their floor is not known."""
        on_map = [key for key in self.report.keys if self.is_on_map(key)]
        on_map.sort(key=lambda key: -self.volume(key))
        in_chapters = [
            *self.newcomers,
            *list(self.payers)[:PLACES],
            *list(self.invested)[:PLACES],
            *list(self.ordered)[:PLACES],
            *list(self.dependents)[:PLACES],
            *(key for backers in self.backers.values() for key in backers),
        ]
        return list(dict.fromkeys([*self.city, *on_map, *in_chapters]))

    def position(self, key: str) -> int:
        """Where a company stands in the list "companies", -1 if nowhere."""
        return self.positions.get(key, -1)

    # The largest partners of companies

    def payers_text(self, payer: str, deals: list[Deal]) -> str:
        """The payer of these deals, all to one receiver. Where several pay
        together, their names in the largest of these deals: both of two, else
        the first "and others".

        A floor or a country has many receivers, each with payers of its own.
        There largest_payer() names the first and no second one.
        """
        name = self.report.names[payer]
        together = [deal for deal in deals if deal.payer_count > 1]
        if not together:
            return name
        largest = max(together, key=lambda deal: deal.dollars)
        if largest.payer_count == 2:
            return " and ".join(names_in(largest.who))
        return f"{name} and others"

    def largest_payer(self, receivers: set[str]) -> list | None:
        """Who pays these companies the most, and how much."""
        deals = [deal for deal in self.ranked if deal.receiver in receivers]
        if not deals:
            return None
        payer, dollars = next(iter(ranking(deals, "payer").items()))
        name = self.report.names[payer]
        its_deals = [deal for deal in deals if deal.payer == payer]
        if len(receivers) == 1:
            name = self.payers_text(payer, its_deals)
        elif any(deal.payer_count > 1 for deal in its_deals):
            name += " and others"
        return [name, billions(dollars, 3)]

    def largest_receiver(self, payers: set[str]) -> list | None:
        """Whom these companies pay the most, and how much."""
        deals = [deal for deal in self.ranked if deal.payer in payers]
        if not deals:
            return None
        receiver, dollars = next(iter(ranking(deals, "receiver").items()))
        return [self.report.names[receiver], billions(dollars, 3)]

    # The data of the page: the companies, the floors and the countries

    def country(self, key: str) -> str:
        """The country of a company's seat as the page writes it, or ""."""
        seat = self.report.seat_row.get(key)
        country = country_of(seat) if seat else ""
        return SHORT_COUNTRIES.get(country, country)

    def countries_on_map(self) -> dict[str, set[str]]:
        """The companies of each country that have a place on the map."""
        countries: dict[str, set[str]] = defaultdict(set)
        for key in self.report.keys:
            if self.is_on_map(key) and self.country(key):
                countries[self.country(key)].add(key)
        return countries

    def company_rows(self) -> list[dict]:
        agreed: dict[str, Decimal] = defaultdict(Decimal)
        for fact in self.report.facts:
            if fact["receiver"] and not counts_in_sums(fact):
                agreed[fact["receiver"]] += usd(fact)
        rows = []
        for index, key in enumerate(self.shown):
            seat = self.report.seat_row.get(key)
            point = self.report.seats[key] if self.is_on_map(key) else None
            rows.append(
                {
                    "id": index,
                    "name": self.report.names[key],
                    "floor": self.report.floor(key),
                    "rec": billions(self.receives(key), 3),
                    "pay": billions(self.pays(key), 3),
                    "open": billions(agreed[key], 2),
                    "city": int(index < len(self.city)),
                    "lon": round(point["lon"], 4) if point else None,
                    "lat": round(point["lat"], 4) if point else None,
                    "country": self.country(key),
                    "place": city_of(seat) if seat else "",
                    "tp": self.largest_payer({key}),
                    "tr": self.largest_receiver({key}),
                }
            )
        return rows

    def group_row(self, name: str, shown: str, keys: set[str]) -> dict:
        """What the companies of a floor or of a country receive and pay."""
        return {
            "id": name,
            "name": shown,
            "rec": billions(sum(map(self.receives, keys), Decimal(0)), 2),
            "pay": billions(sum(map(self.pays, keys), Decimal(0)), 2),
            "tp": self.largest_payer(keys),
            "tr": self.largest_receiver(keys),
            "n": sum(self.volume(key) > 0 for key in keys),
        }

    def floor_rows(self) -> list[dict]:
        return [
            self.group_row(
                floor,
                self.report.floor_name(floor),
                {key for key in self.report.keys if self.report.floor(key) == floor},
            )
            for floor in CITY_FLOORS
        ]

    def country_rows(self) -> list[dict]:
        rows = [
            self.group_row(country, country, keys)
            for country, keys in self.countries_on_map().items()
        ]
        return sorted(rows, key=lambda row: -row["rec"] - row["pay"])

    def abroad_rows(self) -> list[list]:
        """What companies of other countries pay to companies in the United
        States, the most first."""
        paid: dict[str, Decimal] = defaultdict(Decimal)
        for deal in self.ranked:
            country = self.country(deal.payer)
            if self.country(deal.receiver) != UNITED_STATES_SHORT:
                continue
            if country and country != UNITED_STATES_SHORT:
                paid[country] += deal.dollars
        rows = [[country, billions(dollars, 1)] for country, dollars in paid.items()]
        return sorted(rows, key=lambda row: -row[1])

    def without_seat(self) -> Decimal:
        """What the companies receive that have no place on the map."""
        return total_of(
            [deal for deal in self.ranked if deal.receiver not in self.report.seats]
        )

    # The data of the page: the deals

    def link_rows(self) -> list[dict]:
        """The pairs of companies of which the page shows both, the largest
        first."""
        pairs = sorted(self.pairs.items(), key=lambda pair: -total_of(pair[1]))
        return [
            {
                "p": self.positions[payer],
                "r": self.positions[receiver],
                "usd": billions(total_of(deals), 3),
                "who": self.payers_text(payer, deals),
            }
            for (payer, receiver), deals in pairs
            if payer in self.positions and receiver in self.positions
        ]

    def deal_row(self, deal: Deal) -> dict:
        others = []
        if deal.group == INVESTMENT:
            others = [key for key in deal.companies if key != deal.receiver]
        return {
            "g": deal.group,
            "r": self.position(deal.receiver),
            "p": self.position(deal.payer),
            "ks": [self.positions[key] for key in others if key in self.positions],
            "pf": self.report.floor(deal.payer),
            "to": self.report.names[deal.receiver],
            "f": self.report.floor(deal.receiver),
            "by": self.report.names[deal.payer],
            "usd": billions(deal.dollars),
            "day": deal.day,
            "who": deal.who,
            "n": deal.payer_count,
            "q": deal.bound,
            "src": deal.address,
            "via": deal.label,
            "from": deal.origin,
            "y": deal.term,
        }

    def new_data(self) -> dict:
        """The newcomers, and the companies that got their first money in the
        same months but are not new or stand on another floor."""

        def row(key: str) -> dict:
            return {
                "name": self.report.names[key],
                "f": self.report.floor(key),
                "usd": billions(self.got(key)),
                "day": self.first_paid[key],
            }

        def seen_before(key: str) -> str:
            return self.seen[key] if self.seen[key][:7] < self.since else ""

        others = [key for key in self.first_paid if key not in self.newcomers]
        others.sort(key=lambda key: -self.got(key))
        return {
            "since": self.since,
            "now": self.month,
            "in": [{"i": self.position(key), **row(key)} for key in self.newcomers],
            "out": [{**row(key), "seen": seen_before(key)} for key in others],
        }

    def news_rows(self) -> list[dict]:
        """Every deal from filings, the newest first, also those outside the sums.
        Of one day the largest in dollars first, then the amounts without
        dollars, such as megawatts, and last the deals without an amount."""
        facts = sorted(
            self.report.filing_facts,
            key=lambda fact: (fact["day"], usd(fact), fact["amount"] is not None),
            reverse=True,
        )
        return [
            {
                "day": fact["day"],
                "title": self.report.title(fact),
                "amount": big_amount(fact),
                "stated": fact["amount"] is not None,
                "src": source_of(self.report, fact)[0],
            }
            for fact in facts
        ]

    # The data of the page: the rankings

    def rank_row(self, key: str, dollars: Decimal) -> dict:
        return {
            "name": self.report.names[key],
            "i": self.position(key),
            "f": self.report.floor(key),
            "usd": billions(dollars),
        }

    def rankings(self) -> dict[str, list[dict]]:
        fund = [
            self.rank_row(lab, self.invested.get(lab, Decimal(0))) for lab in self.labs
        ]
        for lab, backers in self.backers.items():
            for item in backers.items():
                fund.append({**self.rank_row(*item), "lab": self.position(lab)})
        dep = []
        for key, lost in self.dependents.items():
            by_lab = {self.report.names[lab]: billions(lost[lab]) for lab in lost}
            dep.append({**self.rank_row(key, self.ordered[key]), "lost": by_lab})
        return {
            "inv": [self.rank_row(*item) for item in self.invested.items()],
            "ord": [self.rank_row(*item) for item in self.ordered.items()],
            "pay": [self.rank_row(*item) for item in self.payers.items()],
            "fund": fund,
            "dep": dep,
        }

    # The data of the page: the numbers and names inside the sentences

    def first_two(self, ranked: dict[str, Decimal]) -> dict:
        """The two first companies of a ranking and their share of all of it."""
        first = list(ranked)[:2]
        part = sum((ranked[key] for key in first), Decimal(0))
        return {
            "names": [self.report.names[key] for key in first],
            "share": percent(part, sum(ranked.values(), Decimal(0))),
        }

    def said_of_new(self) -> dict:
        """The payer that gives more than half of their money to the most
        newcomers, to how many it does, and how many newcomers there are."""
        counts: Counter[str] = Counter()
        ranked = [deal for deal in self.largest if deal.group in RANKED]
        for key in self.newcomers:
            paid = ranking([deal for deal in ranked if deal.receiver == key], "payer")
            payer, dollars = next(iter(paid.items()))
            if 2 * dollars > self.got(key):
                counts[payer] += 1
        payer, most = counts.most_common(1)[0] if counts else ("", 0)
        return {
            "payer": self.report.names[payer] if payer else "",
            "most": most,
            "count": len(self.newcomers),
        }

    def said_of_backers(self) -> dict | None:
        """The backers of the first lab that has any: their orders from it,
        the rounds in which they stand, what of it came in rounds of several
        payers, the other companies of these rounds that the page shows, and
        whether such a round names still more payers."""
        lab = next((lab for lab in self.labs if self.backers[lab]), None)
        if lab is None:
            return None
        backers = self.backers[lab]
        rounds = [
            deal
            for deal in self.rounds_of(lab)
            if any(key in deal.companies for key in backers)
        ]
        together = [deal for deal in rounds if deal.payer_count > 1]
        others = dict.fromkeys(
            key
            for deal in together
            for key in deal.companies
            if key in self.positions and key not in (*backers, lab)
        )
        named = [*backers, *others]
        return {
            "lab": self.report.names[lab],
            "names": [self.report.names[key] for key in backers],
            "orders": billions(sum(backers.values())),
            "rounds": billions(total_of(rounds)),
            "upto": any(deal.bound == "up to" for deal in rounds),
            "together": billions(total_of(together)),
            "others": [self.report.names[key] for key in others],
            "more": any(
                deal.payer_count > sum(key in named for key in deal.companies)
                for deal in together
            ),
        }

    def said_of_city(self) -> dict:
        """How many companies stand in the city, and the share of all dollars
        that flows between them."""
        city = {*self.city}
        between = [d for d in self.ranked if d.payer in city and d.receiver in city]
        return {
            "companies": len(city),
            "share": percent(total_of(between), self.total),
        }

    def said_of_world(self) -> dict:
        """The country that receives the most, its share of all dollars, and
        how many companies are on the map."""
        received = {
            country: sum(map(self.receives, keys), Decimal(0))
            for country, keys in self.countries_on_map().items()
        }
        first = max(received, key=received.get, default="")
        return {
            "country": first,
            "share": percent(received.get(first, Decimal(0)), self.total),
            "seats": sum(map(self.is_on_map, self.shown)),
        }

    def said(self) -> dict:
        return {
            "inv": self.first_two(self.invested),
            "ord": self.first_two(self.ordered),
            "pay": self.first_two(self.payers),
            "new": self.said_of_new(),
            "fund": self.said_of_backers(),
            "city": self.said_of_city(),
            "world": self.said_of_world(),
            "from": {
                origin: billions(
                    total_of([deal for deal in self.ranked if deal.origin == origin])
                )
                for origin in (*LISTS, "filing")
            },
        }


# The last run


def run_time(run: dict) -> datetime:
    """When a run started, from its name: "daily-20261216T180420Z"."""
    return datetime.strptime(run["run"].rpartition("-")[2], "%Y%m%dT%H%M%SZ")


def new_deals(run: dict) -> int:
    """How many deals a run found. The first runs counted the new rows only."""
    return int(run["new_deals"] or run["new_rows"] or 0)


def run_data(runs: list[dict], read_at: str) -> dict:
    """What the page says of the runs that published it: when the last one
    started, and the filings read and the new deals of all runs of its day, so
    that a second run without news does not hide the news of the first (spec
    019).

    "read_at" is the time at which the filings were last read. "last" is the
    day of the last run that found something new.
    """
    runs = [run for run in runs if run["outcome"] in PASSED]
    if not runs:
        return {"at": read_at, "read": 0, "new": 0, "last": ""}
    day = f"{run_time(runs[-1]):%Y-%m-%d}"
    of_day = [run for run in runs if f"{run_time(run):%Y-%m-%d}" == day]
    with_news = [run for run in runs if new_deals(run)]
    return {
        "at": max(f"{run_time(runs[-1]):%Y-%m-%d %H:%M}", read_at),
        "read": sum(int(run["fetched"] or 0) for run in of_day),
        "new": sum(map(new_deals, of_day)),
        "last": f"{run_time(with_news[-1]):%Y-%m-%d}" if with_news else "",
    }


# The land of the map


def outlines() -> list[tuple[str, list[tuple[float, float]]]]:
    """The outer line of each piece of land with the name of its country, as
    longitudes and latitudes.

    The file is a TopoJSON. It holds the borders once, as arcs: each point is
    the step from the point before. An outline lists its arcs by number. A
    number below 0 is an arc read backwards: -1 is arc 0.
    """
    atlas = json.loads(COUNTRIES.read_text(encoding="utf-8"))
    scale_x, scale_y = atlas["transform"]["scale"]
    move_x, move_y = atlas["transform"]["translate"]
    arcs = []
    for steps in atlas["arcs"]:
        x = y = 0
        points = []
        for step_x, step_y in steps:
            x, y = x + step_x, y + step_y
            points.append((x * scale_x + move_x, y * scale_y + move_y))
        arcs.append(points)
    found = []
    for country in atlas["objects"]["countries"]["geometries"]:
        one_piece = country["type"] == "Polygon"
        for piece in [country["arcs"]] if one_piece else country["arcs"]:
            line = []
            for number in piece[0]:
                arc = arcs[number] if number >= 0 else arcs[~number][::-1]
                # An arc starts where the arc before it ended
                line += arc[1:] if line else arc
            found.append((country["properties"]["name"], line))
    return found


@cache
def land_squares() -> dict[tuple[int, int], str]:
    """The country in the middle of each square of land, by row and column.

    It is worked out once per process: the land does not change.
    """
    squares: dict[tuple[int, int], str] = {}
    lons = [-180 + SQUARE * column + SQUARE / 2 for column in range(COLUMNS)]
    for country, line in outlines():
        name = SHORT_COUNTRIES.get(country, country)
        for row in range(ROWS):
            # The outline is closed, so the line of latitude enters the country
            # at one crossing and leaves it at the next: they come in pairs
            found = crossings(line, NORTH - SQUARE * row - SQUARE / 2)
            for west, east in zip(found[::2], found[1::2], strict=True):
                for column, lon in enumerate(lons):
                    if west <= lon < east:
                        squares.setdefault((row, column), name)
    return squares


def land_data(companies: list[dict]) -> dict[str, list[list[int]]]:
    """The land as strips of squares, [row, first column, length], for each
    country of a company on the map. The rest of the land is OTHER_LAND."""
    seated = [company for company in companies if company["lon"] is not None]
    named = {company["country"] for company in seated}
    squares = land_squares()
    land: dict[str, list[list[int]]] = defaultdict(list)
    for row in range(ROWS):
        name_before = ""
        for column in range(COLUMNS):
            name = squares.get((row, column), "")
            if name and name not in named:
                name = OTHER_LAND
            if name and name == name_before:
                # One square more for the strip that stands last
                land[name][-1][2] += 1
            elif name:
                land[name].append([row, column, 1])
            name_before = name
    # A country too small for a square gets the one of its first company. It
    # comes last, so that the script draws it over the land of a neighbour
    for company in seated:
        if company["country"] not in land:
            row = int((NORTH - company["lat"]) // SQUARE)
            column = int((company["lon"] + 180) // SQUARE)
            land[company["country"]].append([row, column, 1])
    return dict(land)


# All of it


def proof_data(store, measured: dict) -> dict:
    """What the intro and chapter 7 say of the reading of the filings (spec
    019): how many filings the model read and on which filing days, how many it
    marked as reporting a deal, and the two measurements that the start page
    names. "measured" holds them as page.build counts them: "person" (rows,
    first, final) and "lists" (agree, checked).

    "days" holds each filing day with the filings read and marked on it,
    [day, read, marked], the oldest first: the intro lays the filings out in
    rows by their day (spec 020)."""
    answers = store.rows("answers")
    days = {row["accession"]: row["day"] for row in store.rows("filings")}
    read = [days[row["accession"]] for row in answers if row["accession"] in days]
    flagged = [row for row in answers if row["label"] in ("yes", "borderline")]
    marked = Counter(
        days[row["accession"]] for row in flagged if row["accession"] in days
    )
    per_day = Counter(read)
    return {
        "read": len(answers),
        "flagged": len(flagged),
        "first": min(read, default=""),
        "last": max(read, default=""),
        "days": [[day, per_day[day], marked[day]] for day in sorted(per_day)],
        **measured,
    }


def story_data(store, report: Details, read: dict, measured: dict) -> dict:
    """Everything the start page shows. "read" holds under "run_time" when the
    filings were last read, such as "2026-12-16 18:13 UTC". "measured": see
    proof_data()."""
    story = Story(report, deals_of(store, report), read["run_time"][:7])
    companies = story.company_rows()
    off_rank = [deal for deal in story.deals if deal.group not in RANKED]
    return {
        "asof": read["run_time"][:10],
        "deals": len(story.ranked),
        "total": billions(story.total, 3),
        "floors": story.floor_rows(),
        "countries": story.country_rows(),
        "abroad": story.abroad_rows(),
        "noseat": billions(story.without_seat(), 1),
        "companies": companies,
        "links": story.link_rows(),
        "list": [story.deal_row(deal) for deal in story.largest],
        "new": story.new_data(),
        "run": run_data(store.rows("daily_runs"), read["run_time"][:16]),
        "news": story.news_rows(),
        "sources": [
            {"name": a["name"], "url": a["page"], "by": a["keeper"], "id": name}
            for name, a in LISTS.items()
        ],
        "land": land_data(companies),
        "rank": story.rankings(),
        "sum": {
            "inv": billions(total_of(story.investments)),
            "ord": billions(total_of(story.orders)),
            "off": billions(total_of(off_rank)),
        },
        "labs": [report.names[lab] for lab in story.labs],
        "said": story.said(),
        "proof": proof_data(store, measured),
        "licence": {"name": LICENCE, "url": LICENCE_ADDRESS},
    }
