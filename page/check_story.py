"""The lines of page.check for spec 018: every number of the start page.

The start page carries its numbers as one block of JSON (id "story-data"). Its
script draws them and puts them into sentences, and adds no number of its own.
So each value of the block is counted here once more from the tables of the
database, as spec 018 and DESIGN.md say it, and not with the code of
page.story_data. A mistake in the build shows here.

What counts in the sums of money (docs/design.md): a deal that is final, names
who pays whom and states dollars. Since spec 019 only its investments and orders
make the total and the dollars of each company; a deal that is not ranked stands
in the list alone. Who pays in a deal, and which of its filings
gives its facts, is the rule of spec 013, as page.check_design reads it.

Three things to know when you read this file:

- A company is known by the name the page shows for it. The block holds no
  keys, and each company has one name (spec 012).
- Dollars are in billions. The page adds up exact amounts and rounds each sum
  once, so compare() allows half a step of the last digit and no more.
- Where two companies have the same dollars, the rules do not say which one
  comes first. Both orders are right here, so a tie never stops a daily run.

Not independent of the build: the one name of each company (deals.companies)
and the place and country of its head office (page.places). A mistake in these
readers changes the page and this check alike.

Not counted: the squares of the world map (land), which are a drawing, and the
order of the companies that do not stand in the city.
"""

import csv
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from dataclasses import field as default
from decimal import Decimal
from itertools import pairwise
from pathlib import Path

from daily.files import PASSED
from deals.companies import earlier_names, shown_names
from page.check_design import (
    FINAL,
    filing_deals,
    listed_deals,
    result,
    said,
    with_dollars_in_front,
)
from page.corrections import corrected
from page.places import city_of, country_of, point_of, read_lists

DATA_ID = "story-data"
# Every key of the block, of its parts and of each kind of row. A key that is not
# here is a number that nobody counts. One with a "?" may be missing. The sources
# and the licence are compared as a whole (sources_match)
KEYS = {
    "": (
        "asof deals total floors countries abroad noseat companies links land list "
        "new run news sources rank sum labs said proof licence"
    ),
    "floors": "id name rec pay tp tr n",
    "countries": "id name rec pay tp tr n",
    "companies": "id name floor lon lat country place rec pay open city tp tr",
    "links": "p r usd who",
    "list": "g by p pf to r f usd day who n q ks src via from y",
    "new": "since now in out",
    "new.in": "name i f usd day",
    "new.out": "name f usd day seen",
    "run": "at read new last",
    "news": "day title amount stated src",
    "rank": "inv ord pay fund dep",
    "rank.inv": "name i f usd",
    "rank.ord": "name i f usd",
    "rank.pay": "name i f usd",
    "rank.fund": "name i f usd lab?",
    "rank.dep": "name i f usd lost",
    "sum": "inv ord off",
    "said": "inv ord pay new fund city world from",
    "said.inv": "names share",
    "said.ord": "names share",
    "said.pay": "names share",
    "said.new": "payer most count",
    "said.fund": "lab names orders rounds upto together others more",
    "said.city": "companies share",
    "said.world": "country share seats",
    "said.from": "ledger tracker filing",
    "proof": "read flagged first last days person lists",
    "proof.person": "rows first final",
    "proof.lists": "agree checked",
}

# The groups and their kinds of deal. Cash for the company is an investment, what
# it sells is an order. The rest is not ranked: a guarantee is no cash, a takeover
# pays the old owners, and an empty kind was not confirmed (spec 018, In scope 7)
INVESTMENT, ORDER = "inv", "ord"
GROUPS = {
    INVESTMENT: "equity, compute equity, debt, project finance, JV",
    ORDER: "cloud services, capacity, capacity lease, chip purchase, hardware, other",
    "guarantee": "backstop guarantee",
    "takeover": "M&A, purchase",
    "unstated": "",
}
GROUP_OF = {kind: group for group, text in GROUPS.items() for kind in text.split(", ")}
# Apollo buys equipment and leases it to SpaceX: no order, and no cash either
EXCEPTIONS = {"0001628280-26-077444": "lease"}
# A backlog is all the orders a company has at a time, not one deal: not ranked
# either (spec 019). The ledger marks it in its column value_basis
BACKLOG = "backlog"
BACKLOG_BASES = {"total_backlog", "order_intake", "program_envelope"}

# The rankings of chapters 2 and 4: whose dollars each one adds up, and over
# which deals
RANKINGS = {
    "inv": ("receiver", INVESTMENT),
    "ord": ("receiver", ORDER),
    "pay": ("payer", ORDER),
}

# The six layers of the city, in the order of the block, and where a company
# stands that Claude has not placed yet
LAYERS = {
    "models": "Models & software",
    "cloud": "Cloud & computing",
    "data-centres": "Data centres",
    "money": "Money",
    "chips": "Chips & hardware",
    "power": "Power & land",
}
NOT_PLACED = "unplaced"
# The countries whose name the page writes shorter than Natural Earth
HOME = "United States"
SHORT_COUNTRIES = {
    "United States of America": HOME,
    "Hong Kong S.A.R.": "Hong Kong",
}

# "New" is who was first seen in the last six months, with the month of the
# last run, in one of these layers, with a billion dollars or more
NEW_MONTHS = 6
NEW_LAYERS = {"cloud", "data-centres"}
LARGE = 1
# The city shows at most nine towers of a layer, a ranking nine in a row
TOWERS = 9
# Chapter 5 shows at most three companies beside each of the two payers
BESIDE_A_PAYER = 3
# The sentence of chapter 6 calls less than this, in billions, no orders left
NOTHING_LEFT = Decimal("0.05")

# The two lists and the credit that their licence asks for
SOURCES = [
    {
        "name": "AI Compute Deal Ledger",
        "url": "https://www.regardsofwallstreet.com/data/ai-deals",
        "by": "Regards of Wallstreet",
        "id": "ledger",
    },
    {
        "name": "AI data center buildout and funding tracker",
        "url": "https://carbonneutraldatacenter.com/tracker",
        "by": "Carbon Neutral Data Center",
        "id": "tracker",
    },
]
LIST_PAGES = {source["id"]: source["url"] for source in SOURCES}
LICENCE = {
    "name": "CC BY 4.0",
    "url": "https://creativecommons.org/licenses/by/4.0/",
}
FILING = "filing"
SEC = "https://www.sec.gov/Archives/"
FILING_INDEX = SEC + "edgar/data/{cik}/{folder}/{accession}-index.htm"
# The copy of the ledger says which of its amounts are limits. The table
# earlier_deals does not
LEDGER_PATH = Path(__file__).parent.parent / "earlier" / "data" / "ledger.csv"
LIMITS = {"up_to": "up to", "at_least": "at least"}

# A bank that signs for a group of lenders is marked behind its name
AGENT_IN_QUOTE = "administrative agent"
AGENT_ON_PAGE = " (agent for the lenders)"
# How a list writes the banks that sell shares for a company
PROGRAM = "At-the-market program via "

RUN_TIME = re.compile(r"(\d{4})(\d\d)(\d\d)T(\d\d)(\d\d)")
FILING_DAY = re.compile(r"\d{4}-\d\d-\d\d")

# How far the page rounds the numbers inside its sentences: shares to whole
# percent, dollars to a thousand
SAID_DIGITS = {"share": 0, "orders": 6, "rounds": 6, "together": 6}
PROBLEMS_SHOWN = 5


# What the tables say


@dataclass
class Tables:
    """What the tables say, read once for all lines."""

    # By name: floor, lat, lon, country, place
    companies: dict[str, dict]
    # Every deal, then those that count in the sums, then of these the
    # investments and orders, which make the total
    deals: list[dict]
    final: list[dict]
    ranked: list[dict]
    daily_runs: list[dict]
    # When the filings were last read, as "2026-12-16 18:13"
    read_at: str
    # The answers of the model to the filings, and the filing day of each filing
    answers: list[dict] = default(default_factory=list)
    filing_days: dict[str, str] = default(default_factory=dict)

    def group(self, *groups: str) -> list[dict]:
        return [deal for deal in self.final if deal["group"] in groups]

    def since(self) -> str:
        """The first of the six months that end with the last run: "2026-07" for a
        run in December 2026."""
        months = int(self.read_at[:4]) * 12 + int(self.read_at[5:7]) - NEW_MONTHS
        return f"{months // 12}-{months % 12 + 1:02d}"


def read_tables(store) -> Tables:
    company_rows = store.rows("companies")
    deals = [
        *deals_in_filings(store, company_rows),
        *deals_in_lists(store, company_rows),
    ]
    return Tables(
        companies=read_companies(store, company_rows),
        deals=deals,
        final=[deal for deal in deals if deal["counts"]],
        ranked=[
            deal
            for deal in deals
            if deal["counts"] and deal["group"] in (INVESTMENT, ORDER)
        ],
        daily_runs=store.rows("daily_runs"),
        # A run for a filing day has the day as the name of its filings
        read_at=max(
            minute(row["run"])
            for row in store.rows("answer_runs")
            if FILING_DAY.fullmatch(row["filings"])
        ),
        answers=store.rows("answers"),
        filing_days={row["accession"]: row["day"] for row in store.rows("filings")},
    )


def minute(run: str) -> str:
    """When a run started, from its name: "2026-12-16 18:04"."""
    year, month, day, hour, minutes = RUN_TIME.search(run).groups()
    return f"{year}-{month}-{day} {hour}:{minutes}"


def read_companies(store, company_rows: list[dict]) -> dict[str, dict]:
    """The layer and the head office of each company."""
    floors = {row["key"]: row["floor"] for row in store.rows("company_floors")}
    seats = {row["key"]: row for row in store.rows("company_seats")}
    lists = read_lists()
    companies = {}
    for key, name in shown_names(company_rows).items():
        seat = seats.get(key)
        point = point_of(seat, lists) if seat else None
        country = country_of(seat) if seat else ""
        companies[name] = {
            "floor": floors.get(key, NOT_PLACED),
            "lat": Decimal(str(point[0])) if point else None,
            "lon": Decimal(str(point[1])) if point else None,
            "country": SHORT_COUNTRIES.get(country, country),
            "place": city_of(seat) if seat else "",
        }
    return companies


NO_AMOUNT = "No amount stated"


def amount_text(deal: dict) -> str:
    """The amount in words: "Up to $15.7 billion", "50 MW"."""
    amount = deal["amount"]
    if amount is None:
        return NO_AMOUNT
    start = "Up to " if deal["up_to"] else ""
    if deal["unit"] != "USD":
        if deal["usd"] is None:
            return f"{start}{said(amount)} {deal['unit']}"
        return start + with_dollars_in_front(deal)
    for size, word in ((10**9, "billion"), (10**6, "million")):
        if amount >= size:
            number = f"{amount / size:,.2f}".rstrip("0").rstrip(".")
            return f"{start}${number} {word}"
    return f"{start}${amount:,.0f}"


def deal_in_story(deal: dict, names: dict[str, str], **more) -> dict:
    """A deal of page.check_design with what the start page says of it.

    "more" holds what differs between a filing and a list:

    - source: "filing", "ledger" or "tracker"
    - payers: every payer, as the source writes them
    - who: the texts in which the page may name them
    - named: every company of the deal
    - links: the addresses to which the page may link
    - limit: "up to", "at least" or ""
    """
    in_dollars = deal["usd"] is not None
    kind = deal["kind"].replace("_", " ")
    is_final = deal["status"].replace("_", " ") in FINAL
    return {
        "id": deal["deal"],
        "day": deal["day"],
        "kind": kind,
        # None for a kind that the rules do not know
        "group": EXCEPTIONS.get(deal["deal"]) or GROUP_OF.get(kind),
        "payer": names.get(deal["payer"]),
        "receiver": names.get(deal["receiver"]),
        "usd": deal["usd"] / 10**9 if in_dollars else None,
        "counts": bool(is_final and deal["payer"] and in_dollars),
        **more,
    }


def deals_in_filings(store, company_rows: list[dict]) -> list[dict]:
    # Here and not on top, because page.check imports this file
    from page.check import shown_fields

    names = shown_names(company_rows)
    cik = {row["accession"]: row["cik"] for row in store.rows("filings")}
    stored = {
        row["accession"]: row
        for row in corrected(store.rows("fields"))
        if row["state"] == "answered"
    }
    filings = defaultdict(list)
    for row in store.rows("deal_filings"):
        filings[row["deal"]].append(row)
    found = []
    for deal in filing_deals(stored, shown_fields(), store):
        rows = filings[deal["deal"]]
        payer, receiver = names.get(deal["payer"]), names.get(deal["receiver"])
        # The quote of a filing speaks of its other party. With several filings,
        # one may call the payer an agent and another not
        who = set()
        for row in rows:
            quote = stored.get(row["accession"], {}).get("other_party_quote", "")
            is_agent = AGENT_IN_QUOTE in quote and deal["payer"] == row["other_party"]
            who.add(f"{payer}{AGENT_ON_PAGE if is_agent else ''}")
        keys = {key for row in rows for key in (row["filer"], row["other_party"])}
        found.append(
            deal_in_story(
                deal,
                names,
                source=FILING,
                payers=[payer],
                who=who,
                named={names[key] for key in keys if key},
                links=[
                    FILING_INDEX.format(
                        cik=cik.get(row["accession"], ""),
                        folder=row["accession"].replace("-", ""),
                        accession=row["accession"],
                    )
                    for row in rows
                ],
                limit="up to" if deal["up_to"] else "",
                term=0,
                # Only the newest deals show these two
                title=f"{payer} pays {receiver}" if payer else deal["companies"],
                amount=amount_text(deal),
            )
        )
    return found


def deals_in_lists(store, company_rows: list[dict]) -> list[dict]:
    rows = {row["deal"]: row for row in store.rows("earlier_deals")}
    names = shown_names(company_rows)
    key_of = {row["name"]: row["key"] for row in company_rows}
    names_in = earlier_names(store.rows("earlier_names"))
    limits = ledger_limits()
    backlogs = ledger_backlogs()
    terms = ledger_terms()

    def named(value: str) -> list[str]:
        """The companies that a value of a list names."""
        return [names[key_of[n]] for n in names_in.get(value, []) if n in key_of]

    found = []
    for deal in listed_deals(store):
        row = rows[deal["deal"]]
        # The buyer pays the provider. Without one of them the financiers pay
        buyer_pays = named(row["buyer"]) and named(row["provider"])
        who = row["buyer"] if buyer_pays else row["financiers"]
        sides = (row["provider"], row["buyer"], row["financiers"])
        found.append(
            deal_in_story(
                deal,
                names,
                source=row["list"],
                payers=payers_in(who),
                who={text_of_payers(who)},
                named={name for value in sides for name in named(value)},
                links=row["sec_sources"].split()[:1] or [LIST_PAGES[row["list"]]],
                limit=limits.get(deal["deal"], ""),
                term=terms.get(deal["deal"], 0),
                **({"group": BACKLOG} if deal["deal"] in backlogs else {}),
            )
        )
    return found


def ledger_limits() -> dict[str, str]:
    """The deals of the ledger whose amount is a limit: "up to" or "at least"."""
    with LEDGER_PATH.open(newline="", encoding="utf-8") as file:
        rows = csv.DictReader(line for line in file if not line.startswith("#"))
        return {row["id"]: LIMITS.get(row["value_qualifier"], "") for row in rows}


def ledger_terms() -> dict[str, Decimal]:
    """The years a deal of the ledger runs, where the ledger says so."""
    with LEDGER_PATH.open(newline="", encoding="utf-8") as file:
        rows = csv.DictReader(line for line in file if not line.startswith("#"))
        return {
            row["id"]: Decimal(row["term_years"])
            for row in rows
            if row.get("term_years")
        }


def ledger_backlogs() -> set[str]:
    """The deals of the ledger whose amount is a backlog, not one deal."""
    with LEDGER_PATH.open(newline="", encoding="utf-8") as file:
        rows = csv.DictReader(line for line in file if not line.startswith("#"))
        return {row["id"] for row in rows if row.get("value_basis") in BACKLOG_BASES}


def payers_in(text: str) -> list[str]:
    """The payers as a list writes them, without brackets and amounts.

    "PIMCO (~$10B of ~$14B bonds); $2B equity from Related Digital" names
    "PIMCO" and "Related Digital".
    """
    names = []
    for part in re.split("[;,]", re.sub(r"\([^)]*\)", "", text)):
        name = part.strip().removeprefix(PROGRAM)
        name = re.sub(r"^\$[\d.]+B equity from ", "", name)
        # "$3B retail" and "and others" name nobody
        if name and not name.startswith(("$", "and others")):
            names.append(name)
    return names


def text_of_payers(text: str) -> str:
    """The payers of a list as the page writes them: every word of the list, with
    commas between them, and the banks of a program marked as such."""
    if text.startswith(PROGRAM):
        text = text.removeprefix(PROGRAM) + " (underwriters)"
    text = text.replace(";", ",").replace(", and others", " and others")
    return re.sub(r"\$([\d.]+)B retail", r"$\1 bn from retail investors", text)


# Adding up


def dollars(deals: list[dict]) -> Decimal:
    return sum((deal["usd"] for deal in deals), Decimal(0))


def by_company(deals: list[dict], side: str) -> dict[str, Decimal]:
    """The dollars of the deals for each company on one side of them: what each
    "receiver" receives, or what each "payer" pays."""
    sums = defaultdict(Decimal)
    for deal in deals:
        sums[deal[side]] += deal["usd"]
    return dict(sums)


def ranked(tables: Tables, rank: str) -> dict[str, Decimal]:
    """The companies of a ranking with their dollars."""
    side, group = RANKINGS[rank]
    return by_company(tables.group(group), side)


def money_of(tables: Tables) -> dict[str, Decimal]:
    """What each company receives and pays together in the final deals. Without
    those whose deals state 0 dollars: they are on no map and in no count."""
    sums = Counter(by_company(tables.ranked, "receiver"))
    sums.update(by_company(tables.ranked, "payer"))
    return {name: usd for name, usd in sums.items() if usd}


def leading(
    on_page: list[str], sums: dict[str, Decimal], number: int | None = None
) -> list[str]:
    """The names with the most dollars, the most first. All without a "number".

    Those of the page, if they have the same dollars as the largest: then the
    page only chose between equals.
    """
    largest = sorted(sums, key=lambda name: -sums[name])[:number]
    same = [sums.get(name) for name in on_page] == [sums[name] for name in largest]
    return on_page if same and len(set(on_page)) == len(on_page) else largest


def first_of(on_page: str, sums: dict[str, Decimal]) -> str:
    """The name with the most, as "leading" finds it, or "" if there is none."""
    return next(iter(leading([on_page], sums, 1)), "")


def percent(part: Decimal, whole: Decimal) -> Decimal:
    return part / whole * 100 if whole else Decimal(0)


def two_payers(data: dict, tables: Tables) -> list[str]:
    """The two largest payers of orders, whom chapters 5 and 6 are about."""
    return leading(data["labs"], ranked(tables, "pay"), 2)


# Comparing


def written(value) -> str:
    """A value in a message. A number without the long tail of a division."""
    if not isinstance(value, Decimal):
        return repr(value)
    text = f"{round(value, 6):f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def is_bool(value) -> bool:
    return isinstance(value, bool)


def compare(key: str, on_page, counted, digits: int | None = None) -> list[str]:
    """Nothing if the page says what was counted, else one sentence that names
    the key and both values. "digits" is how far the page rounds a number."""
    if digits is None:
        # To Python, true is 1. To the script of the page it is no position
        same = on_page == counted and is_bool(on_page) == is_bool(counted)
    else:
        same = (
            type(on_page) in (int, Decimal)
            and on_page == round(on_page, digits)
            and abs(on_page - counted) <= Decimal(10) ** -digits / 2
        )
    if same:
        return []
    return [f"{key}: the page says {written(on_page)}, counted {written(counted)}"]


def compare_names(key: str, on_page, counted) -> list[str]:
    """Like compare, for names whose order means nothing. Each stands there once."""
    on_page, counted = Counter([*on_page]), Counter([*counted])
    return [
        *(f"{key}: {name} does not belong there" for name in on_page - counted),
        *(f"{key}: {name} is missing" for name in counted - on_page),
    ]


def of_type(key: str, on_page, kind: type) -> list[str]:
    """A value that the script walks through has the type it expects: a list or
    an object. A comparison of names alone would let a text pass."""
    if isinstance(on_page, kind):
        return []
    return [f"{key}: {on_page!r} is no {kind.__name__}"]


def compare_text(key: str, on_page: str, allowed) -> list[str]:
    """Like compare, where more than one text can be right."""
    if on_page in allowed:
        return []
    return compare(key, on_page, " or ".join(sorted(allowed)))


def largest_first(key: str, numbers: list, step: Decimal = Decimal(0)) -> list[str]:
    """The numbers of a list fall. "step" is what their rounding can hide."""
    if all(after <= before + step for before, after in pairwise(numbers)):
        return []
    return [f"{key}: the largest does not come first"]


def ranking_problems(
    key: str, names: list[str], sums: dict[str, Decimal], at_most: int | None = None
) -> list[str]:
    """A ranking names every company of "sums" once, the most dollars first. With
    "at_most" it names only so many, the largest."""
    counted = leading(names, sums, at_most)
    problems = compare_names(key, names, counted)
    if names != counted and not problems:
        problems = [f"{key}: the largest does not come first"]
    return problems


def standing(data: dict) -> list[str]:
    """The names of the block's "companies", to which its other rows point."""
    return [company["name"] for company in data["companies"]]


def name_at(data: dict, position: int) -> str:
    names = standing(data)
    if position in range(len(names)) and not is_bool(position):
        return names[position]
    return f"no company (position {position})"


def company_problems(
    key: str,
    row: dict,
    data: dict,
    tables: Tables,
    fields: tuple[str, str, str] = ("name", "i", "f"),
    has_tower: bool = False,
) -> list[str]:
    """A row that names a company has its position in "companies" and its layer.

    The position is -1 for a company that does not stand there. One that the
    page can show as a tower has to. "fields" are the keys of the row.
    """
    name, position, floor = (row[field] for field in fields)
    names = standing(data)
    counted = names.index(name) if name in names else -1
    layer = tables.companies.get(name, {}).get("floor")
    problems = [
        *compare(f"{key}, {name}, {fields[1]}", position, counted),
        *compare(f"{key}, {name}, {fields[2]}", floor, layer),
    ]
    if has_tower and counted == -1:
        problems.append(f"{key}: {name} has a tower and is not in companies")
    return problems


def line(problems: list[str], detail: str) -> tuple[bool, str]:
    """A line of the check, with the first problems and the number of the others."""
    shown = problems[:PROBLEMS_SHOWN]
    if len(problems) > PROBLEMS_SHOWN:
        shown.append(f"and {len(problems) - PROBLEMS_SHOWN} more")
    return result(shown, detail)


# The deals


def agreement(row: dict, deal: dict) -> int:
    """How many values of a deal of the page are those of a deal of the tables."""
    return sum(
        (
            row["usd"] == round(deal["usd"], 6),
            row["src"] in deal["links"],
            row["g"] == deal["group"],
            row["who"] in deal["who"],
            row["q"] == deal["limit"],
        )
    )


def matched(data: dict, tables: Tables) -> tuple[list[tuple], list[str]]:
    """Each deal of the page with the deal of the tables, and the deals that
    only one of them has.

    The block holds no id. So a deal is known by who pays whom, its day and its
    source. Where several have that in common, each deal of the page gets the one
    that agrees with it most, so that two of the same dollars are not mixed up.
    """
    on_page, counted = defaultdict(list), defaultdict(list)
    for row in data["list"]:
        key = f"{row['by']} pays {row['to']}, {row['day']}, {row['from']}"
        on_page[key].append(row)
    for deal in tables.final:
        sides = f"{deal['payer']} pays {deal['receiver']}"
        counted[f"{sides}, {deal['day']}, {deal['source']}"].append(deal)
    pairs, problems = [], []
    for key in {**counted, **on_page}:
        left = counted[key]
        for row in on_page[key]:
            if not left:
                usd = written(row["usd"])
                problems.append(f"list: {key}: {usd} bn is not in the tables")
                continue
            agreeing = [agreement(row, deal) for deal in left]
            deal = left.pop(agreeing.index(max(agreeing)))
            pairs.append((f"list: {key}", row, deal))
        problems += [
            f"list: {key}: {written(deal['usd'])} bn is missing on the page"
            for deal in left
        ]
    return pairs, problems


def deals_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """Every final deal stands in the list once, with its dollars, and they add
    up to the total."""
    pairs, problems = matched(data, tables)
    for key, row, deal in pairs:
        problems += compare(f"{key}, usd", row["usd"], deal["usd"], 6)
    problems += largest_first("list", [row["usd"] for row in data["list"]])
    total = dollars(tables.ranked)
    problems += compare("deals", data["deals"], len(tables.ranked))
    problems += compare("total", data["total"], total, 3)
    return line(
        problems,
        f"{len(tables.ranked)} of {len(tables.final)} final deals ranked, "
        f"{written(total)} bn",
    )


def groups_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """Investments, orders and what is not ranked: each deal in its group, and
    the sums of the three, which together are the total."""
    problems = [
        f"the kind {deal['kind']!r} of the deal {deal['id']} has no group"
        for deal in tables.final
        if deal["group"] is None
    ]
    for key, row, deal in matched(data, tables)[0]:
        problems += compare(f"{key}, g", row["g"], deal["group"])
    sums = {group: dollars(tables.group(group)) for group in (INVESTMENT, ORDER)}
    sums["off"] = dollars(tables.final) - sum(sums.values())
    for group, usd in sums.items():
        problems += compare(f"sum.{group}", data["sum"][group], usd, 6)
    invested, ordered, off = map(written, sums.values())
    return line(
        problems,
        f"investments {invested} bn, orders {ordered} bn, not ranked {off} bn",
    )


def parties_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """Each deal names all its payers as its source does, the layers of both
    sides, every company of a round, and "up to" or "at least"."""
    problems = []
    for key, row, deal in matched(data, tables)[0]:
        problems += compare_text(f"{key}, who", row["who"], deal["who"])
        problems += compare(f"{key}, n", row["n"], len(deal["payers"]))
        problems += compare(f"{key}, q", row["q"], deal["limit"])
        problems += compare(f"{key}, y", row["y"], deal["term"])
        # The other companies of a round, for chapter 5, as far as they stand
        # in "companies"
        in_round = deal["named"] if deal["group"] == INVESTMENT else set()
        others = (in_round - {deal["receiver"]}) & set(standing(data))
        problems += of_type(f"{key}, ks", row["ks"], list)
        on_page = [name_at(data, position) for position in row["ks"]]
        problems += compare_names(f"{key}, ks", on_page, others)
        problems += company_problems(key, row, data, tables, ("by", "p", "pf"))
        problems += company_problems(key, row, data, tables, ("to", "r", "f"))
    several = sum(len(deal["payers"]) > 1 for deal in tables.final)
    return line(problems, f"{len(tables.final)} deals, {several} with several payers")


def links_lead_to_sources(data: dict, tables: Tables) -> tuple[bool, str]:
    """Every deal links to a filing at the SEC, or to the list it stands in."""
    problems = []
    to_filings = 0
    for key, row, deal in matched(data, tables)[0]:
        problems += compare_text(f"{key}, src", row["src"], deal["links"])
        is_filing = deal["links"][0].startswith(SEC)
        to_filings += is_filing
        label = "SEC filing" if is_filing else "Deal list"
        problems += compare(f"{key}, via", row["via"], label)
    to_lists = len(tables.final) - to_filings
    return line(problems, f"{to_filings} to a filing, {to_lists} to a list")


# The rankings


def ranking_matches(data: dict, tables: Tables, rank: str) -> tuple[bool, str]:
    """A ranking of chapter 2 or 4, with every company behind its nine towers."""
    rows = data["rank"][rank]
    key, sums = f"rank.{rank}", ranked(tables, rank)
    problems = ranking_problems(key, [row["name"] for row in rows], sums)
    for place, row in enumerate(rows):
        name = row["name"]
        problems += compare(f"{key}, {name}, usd", row["usd"], sums.get(name, 0), 6)
        problems += company_problems(key, row, data, tables, has_tower=place < TOWERS)
    if rank == "pay":
        problems += compare("labs", data["labs"], two_payers(data, tables))
    first = max(sums, key=sums.get, default="nobody")
    usd = written(sums.get(first, 0))
    return line(problems, f"{len(sums)} companies, {first} first with {usd} bn")


# Who is new


def first_days(tables: Tables) -> dict[str, str]:
    """The day on which each company first stands in any deal, in any role."""
    days = {}
    for deal in sorted(tables.deals, key=lambda deal: deal["day"]):
        for name in deal["named"]:
            days.setdefault(name, deal["day"])
    return days


def first_paid(tables: Tables) -> tuple[dict[str, dict], dict[str, dict]]:
    """The companies that got their first investment or order in these six
    months, and a billion dollars or more in all: the dollars, the day, and the
    day they were first seen.

    First the newcomers, who were also first seen in these months and are in the
    layers cloud and data centres. Then the others.
    """
    since, seen = tables.since(), first_days(tables)
    deals = tables.group(INVESTMENT, ORDER)
    days = {}
    for deal in sorted(deals, key=lambda deal: deal["day"]):
        days.setdefault(deal["receiver"], deal["day"])
    new, others = {}, {}
    for name, usd in by_company(deals, "receiver").items():
        if usd >= LARGE and days[name][:7] >= since:
            in_layer = tables.companies[name]["floor"] in NEW_LAYERS
            part = new if in_layer and seen[name][:7] >= since else others
            part[name] = {"usd": usd, "day": days[name], "seen": seen[name]}
    return new, others


def newcomers_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """Chapter 3: who is new, and who got money first in these months and is
    not shown, with the day it was seen before."""
    since = tables.since()
    new, others = first_paid(tables)
    problems = compare("new.now", data["new"]["now"], tables.read_at[:7])
    problems += compare("new.since", data["new"]["since"], since)
    for part, counted in (("in", new), ("out", others)):
        key, rows = f"new.{part}", data["new"][part]
        problems += compare_names(key, [row["name"] for row in rows], counted)
        for row in rows:
            company = counted.get(row["name"])
            if not company:
                continue
            of = f"{key}, {row['name']}"
            problems += compare(f"{of}, usd", row["usd"], company["usd"], 6)
            problems += compare(f"{of}, day", row["day"], company["day"])
            if part == "in":
                problems += company_problems(key, row, data, tables, has_tower=True)
            else:
                layer = tables.companies[row["name"]]["floor"]
                problems += compare(f"{of}, f", row["f"], layer)
                # Empty for a company that is new, but of another layer
                seen = company["seen"] if company["seen"][:7] < since else ""
                problems += compare(f"{of}, seen", row["seen"], seen)
    # The newcomers stand by their first day, the others by their dollars
    days = [(row["day"], -row["usd"]) for row in data["new"]["in"]]
    if days != sorted(days):
        problems.append("new.in: the first day does not come first")
    problems += largest_first("new.out", [row["usd"] for row in data["new"]["out"]])
    return line(problems, f"{len(new)} since {since}, {len(others)} more not shown")


def newcomers_said(data: dict, tables: Tables) -> dict:
    """The payer that gives more than half of their money to the most newcomers."""
    new, _ = first_paid(tables)
    deals = tables.group(INVESTMENT, ORDER)
    main_payers = Counter()
    for name, company in new.items():
        received = [deal for deal in deals if deal["receiver"] == name]
        for payer, usd in by_company(received, "payer").items():
            if usd > company["usd"] / 2:
                main_payers[payer] += 1
    return {
        "payer": first_of(data["said"]["new"]["payer"], main_payers),
        "most": max(main_payers.values(), default=0),
        "count": len(new),
    }


# Chapter 5: who puts money into the two largest payers


def backers(payers: list[str], tables: Tables) -> dict[str, dict[str, Decimal]]:
    """For each of the two payers: the companies named in one of its rounds that
    also get orders of a billion dollars or more from it, with the dollars of
    these orders.

    Each company once, under the payer that orders more from it, or under the
    first of the two if both order the same. The two themselves are no backers.
    """
    found = {}
    for payer in payers:
        in_rounds = set()
        for deal in tables.group(INVESTMENT):
            if deal["receiver"] == payer:
                in_rounds |= deal["named"]
        orders = [deal for deal in tables.group(ORDER) if deal["payer"] == payer]
        found[payer] = {
            name: usd
            for name, usd in by_company(orders, "receiver").items()
            if name in in_rounds - set(payers) and usd >= LARGE
        }
    if len(payers) == 2:
        first, second = found.values()
        for name in first.keys() & second.keys():
            del (second if first[name] >= second[name] else first)[name]
    return found


def rounds_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """Chapter 5: what the two largest payers get from investors, and beside
    each of them at most three investors that also get its orders."""
    payers = two_payers(data, tables)
    invested, counted = ranked(tables, "inv"), backers(payers, tables)
    problems = []
    # The names of the towers, and the company beside which each one stands
    towers, beside = [], defaultdict(list)
    for row in data["rank"]["fund"]:
        name, of, usd = row["name"], "its rounds", invested.get(row["name"], 0)
        if "lab" in row:
            payer = name_at(data, row["lab"])
            of, usd = f"orders from {payer}", counted.get(payer, {}).get(name, 0)
            beside[payer].append(name)
        towers.append(name)
        problems += compare(f"rank.fund, {name}, {of}, usd", row["usd"], usd, 6)
        problems += company_problems("rank.fund", row, data, tables, has_tower=True)
    for payer in {**counted, **beside}:
        key, orders = f"rank.fund, orders from {payer}", counted.get(payer, {})
        problems += ranking_problems(key, beside[payer], orders, BESIDE_A_PAYER)
    # First the two payers, then who stands beside the first, then the second
    in_order = payers + [name for payer in payers for name in beside[payer]]
    problems += compare("rank.fund, the order", towers, in_order)
    investors = len(in_order) - len(payers)
    return line(
        problems, f"{' and '.join(payers)}, {investors} investors that also get orders"
    )


def rounds_said(data: dict, tables: Tables) -> dict | None:
    """What the sentence of chapter 5 says, about the first of the two payers
    that has such an investor, or None if neither has one."""
    for payer, sums in backers(two_payers(data, tables), tables).items():
        if not sums:
            continue
        on_page = (data["said"]["fund"] or {}).get("names", [])
        names = leading(on_page, sums, BESIDE_A_PAYER)
        rounds = [
            deal
            for deal in tables.group(INVESTMENT)
            if deal["receiver"] == payer and deal["named"] & set(names)
        ]
        together = [deal for deal in rounds if len(deal["payers"]) > 1]
        in_sentence = set(names)
        for deal in together:
            in_sentence |= deal["named"] & set(standing(data)) - {payer}
        return {
            "lab": payer,
            "names": names,
            "orders": sum(sums[name] for name in names),
            "rounds": dollars(rounds),
            "upto": any(deal["limit"] == "up to" for deal in rounds),
            "together": dollars(together),
            "others": in_sentence - set(names),
            # A round names more payers than the sentence
            "more": any(
                len(deal["payers"]) > len(deal["named"] & in_sentence)
                for deal in together
            ),
        }
    return None


# Chapter 6: what is left without the two


def losses_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """Chapter 6: who gets orders from the two largest payers, and how much of
    them goes without one or both."""
    payers = two_payers(data, tables)
    received = ranked(tables, "ord")
    orders = tables.group(ORDER)
    lost = {
        payer: by_company([d for d in orders if d["payer"] == payer], "receiver")
        for payer in payers
    }
    lost_both = by_company([d for d in orders if d["payer"] in payers], "receiver")
    rows = data["rank"]["dep"]
    problems = ranking_problems(
        "rank.dep, lost without both", [row["name"] for row in rows], lost_both
    )
    for place, row in enumerate(rows):
        name, key = row["name"], f"rank.dep, {row['name']}"
        problems += company_problems(
            "rank.dep", row, data, tables, has_tower=place < TOWERS
        )
        problems += compare(f"{key}, usd", row["usd"], received.get(name, 0), 6)
        mine = {payer: sums[name] for payer, sums in lost.items() if name in sums}
        problems += of_type(f"{key}, lost", row["lost"], dict)
        problems += compare_names(f"{key}, lost", row["lost"], mine)
        for payer, usd in mine.items():
            on_page = row["lost"].get(payer)
            problems += compare(f"{key}, lost without {payer}", on_page, usd, 6)
    left = [received[name] - usd for name, usd in lost_both.items()]
    return line(
        problems,
        f"{len(left)} companies get orders from {' and '.join(payers)}, "
        f"{sum(usd < NOTHING_LEFT for usd in left)} have none left without both",
    )


# The sentences


def sentences_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """The names and numbers inside the sentences ("said"), chapter by chapter.

    What comes from each source ("said.from") is in the line of the sources.
    """
    counted = {rank: first_two_said(data, tables, rank) for rank in RANKINGS}
    counted["new"] = newcomers_said(data, tables)
    counted["fund"] = rounds_said(data, tables)
    counted |= explore_said(data, tables)
    problems = []
    for part, values in counted.items():
        on_page = data["said"][part]
        if on_page is None or values is None:
            problems += compare(f"said.{part}", on_page, values)
            continue
        for key, value in values.items():
            of = f"said.{part}.{key}"
            if isinstance(value, set):
                problems += of_type(of, on_page[key], list)
                problems += compare_names(of, on_page[key], value)
            else:
                problems += compare(of, on_page[key], value, SAID_DIGITS.get(key))
    inv, orders, pay, city, world = (
        f"{counted[part]['share']:.0f} %" for part in (*RANKINGS, "city", "world")
    )
    new = counted["new"]
    return line(
        problems,
        f"the first two get {inv} of the investments and {orders} of the orders, two "
        f"pay {pay}; {new['most']} of {new['count']} newcomers get most from one payer; "
        f"{city} within the city, {world} to {counted['world']['country']}",
    )


def first_two_said(data: dict, tables: Tables, rank: str) -> dict:
    """The two names at the top of a ranking, and their share of it."""
    sums = ranked(tables, rank)
    names = leading(data["said"][rank]["names"], sums, 2)
    share = percent(sum(sums[name] for name in names), sum(sums.values()))
    return {"names": names, "share": share}


def explore_said(data: dict, tables: Tables) -> dict[str, dict]:
    """What Explore says: the towers of the city and the share of the dollars
    between them, and the country that receives the most."""
    total = dollars(tables.ranked)
    towers = {company["name"] for company in data["companies"] if company["city"]}
    between = [d for d in tables.ranked if {d["payer"], d["receiver"]} <= towers]
    countries = on_the_map(tables)
    received = {
        country: dollars([d for d in tables.ranked if d["receiver"] in names])
        for country, names in countries.items()
    }
    country = first_of(data["said"]["world"]["country"], received)
    return {
        "city": {
            "companies": len(towers),
            "share": percent(dollars(between), total),
        },
        "world": {
            "country": country,
            "share": percent(received.get(country, 0), total),
            "seats": sum(len(names) for names in countries.values()),
        },
    }


# The companies, layers and countries


def payer_labels(deals: list[dict]) -> set[str]:
    """How the page names who pays these deals, all of one payer to one
    receiver: by its name, or with the other payers of their largest round.

    More than one text only if two rounds are equally large.
    """
    rounds = [deal for deal in deals if len(deal["payers"]) > 1]
    if not rounds:
        return {deals[0]["payer"]}
    largest = max(deal["usd"] for deal in rounds)
    return {
        " and ".join(deal["payers"])
        if len(deal["payers"]) == 2
        else f"{deal['payer']} and others"
        for deal in rounds
        if deal["usd"] == largest
    }


def partner_problems(
    key: str, on_page: list | None, tables: Tables, names: set[str], side: str
) -> list[str]:
    """The largest partner of these companies, with its dollars: who pays them
    the most ("payer"), or whom they pay the most ("receiver")."""
    own_side = "receiver" if side == "payer" else "payer"
    deals = [deal for deal in tables.ranked if deal[own_side] in names]
    if not deals:
        return compare(key, on_page, None)
    sums = by_company(deals, side)
    most = max(sums.values())
    allowed = set()
    for partner in [name for name, usd in sums.items() if usd == most]:
        mine = [deal for deal in deals if deal[side] == partner]
        in_rounds = side == "payer" and any(len(d["payers"]) > 1 for d in mine)
        if in_rounds and len(names) == 1:
            allowed |= payer_labels(mine)
        else:
            allowed.add(f"{partner} and others" if in_rounds else partner)
    name, usd = on_page or (None, None)
    return [
        *compare_text(key, name, allowed),
        *compare(f"{key}, the dollars", usd, most, 3),
    ]


def sums_problems(
    key: str, row: dict, tables: Tables, names: set[str], digits: int
) -> list[str]:
    """What these companies receive and pay together, and their largest partners."""
    received = dollars([d for d in tables.ranked if d["receiver"] in names])
    paid = dollars([d for d in tables.ranked if d["payer"] in names])
    return [
        *compare(f"{key}, rec", row["rec"], received, digits),
        *compare(f"{key}, pay", row["pay"], paid, digits),
        *partner_problems(f"{key}, tp", row["tp"], tables, names, "payer"),
        *partner_problems(f"{key}, tr", row["tr"], tables, names, "receiver"),
    ]


def companies_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """Each company with its layer, its head office, its sums and its partners.
    Every company with final deals and a point on the map stands there."""
    money = money_of(tables)
    # Agreed and in dollars, but not final
    not_final = [d for d in tables.deals if d["payer"] and d["usd"] and not d["counts"]]
    still_open = by_company(not_final, "receiver")
    on_page = standing(data)
    on_map = {name for name in money if tables.companies[name]["lon"] is not None}
    # Others may stand there too. One whose deals state 0 dollars only for its
    # tower, on a day whose ranking has fewer than nine others, and off the map
    towers = {row["name"] for rows in data["rank"].values() for row in rows[:TOWERS]}
    others = (money.keys() | towers) & set(on_page)
    problems = compare_names("companies", on_page, on_map | others)
    for place, row in enumerate(data["companies"]):
        name, key = row["name"], f"companies, {row['name']}"
        problems += compare(f"{key}, id", row["id"], place)
        company = tables.companies.get(name)
        if not company:
            continue
        for field in ("floor", "country", "place"):
            problems += compare(f"{key}, {field}", row[field], company[field])
        for field in ("lon", "lat"):
            point, digits = (company[field], 4) if name in on_map else (None, None)
            problems += compare(f"{key}, {field}", row[field], point, digits)
        problems += sums_problems(key, row, tables, {name}, 3)
        problems += compare(f"{key}, open", row["open"], still_open.get(name, 0), 2)
    return line(problems, f"{len(on_page)} of {len(money)} with dollars in final deals")


def city_matches(data: dict, tables: Tables) -> tuple[bool, str]:
    """The towers of the city: of each layer at most nine companies, with a
    billion dollars or more, received and paid together. Those with a tower in
    a ranking of chapter 2 are taken first, then the largest. They stand in the
    list layer by layer, who received the most first."""
    money = money_of(tables)
    in_rankings = set()
    for rank in ("inv", "ord"):
        names = [row["name"] for row in data["rank"][rank][:TOWERS]]
        in_rankings |= set(leading(names, ranked(tables, rank), TOWERS))

    def preference(name: str) -> tuple:
        return name not in in_rankings, -money[name]

    towers = [row["name"] for row in data["companies"] if row["city"]]
    received = by_company(tables.ranked, "receiver")
    problems, in_order = [], []
    for row in data["companies"]:
        name, counted = row["name"], int(row["name"] in towers)
        problems += compare(f"companies, {name}, city", row["city"], counted)
    for floor, layer in LAYERS.items():
        large = [
            name
            for name, usd in money.items()
            if usd >= LARGE and tables.companies[name]["floor"] == floor
        ]
        counted = sorted(large, key=preference)[:TOWERS]
        on_page = [name for name in towers if name in large]
        # Compared by preference, so that equals may stand for each other
        key = f"companies, city, {layer}"
        if sorted(map(preference, on_page)) != sorted(map(preference, counted)):
            problems += compare_names(key, on_page, counted)
        # The script gives a tower its place by its place in this list
        problems += largest_first(key, [received.get(name, 0) for name in on_page])
        in_order += on_page
    # The others are too small, or of no layer
    problems += compare_names("companies, city", towers, in_order)
    if standing(data)[: len(in_order)] != in_order:
        problems.append("companies: the city does not come first, layer by layer")
    return line(problems, f"{len(towers)} towers in {len(LAYERS)} layers")


def on_the_map(tables: Tables) -> dict[str, set[str]]:
    """The companies with final deals and a point on the map, by country."""
    countries = defaultdict(set)
    for name in money_of(tables):
        company = tables.companies[name]
        if company["lon"] is not None:
            countries[company["country"]].add(name)
    return countries


def places_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """The sums of each layer and of each country."""
    money = money_of(tables)
    layers = [(row["id"], row["name"]) for row in data["floors"]]
    problems = compare("floors", layers, list(LAYERS.items()))
    for row in data["floors"]:
        names = {n for n, c in tables.companies.items() if c["floor"] == row["id"]}
        key = f"floors, {row['name']}"
        problems += sums_problems(key, row, tables, names, 2)
        problems += compare(f"{key}, n", row["n"], len(names & set(money)))
    countries = on_the_map(tables)
    on_page = [row["name"] for row in data["countries"]]
    problems += compare_names("countries", on_page, countries)
    for row in data["countries"]:
        names = countries.get(row["name"], set())
        key = f"countries, {row['name']}"
        problems += compare(f"{key}, id", row["id"], row["name"])
        problems += sums_problems(key, row, tables, names, 2)
        problems += compare(f"{key}, n", row["n"], len(names))
    sums = [row["rec"] + row["pay"] for row in data["countries"]]
    problems += largest_first("countries", sums, Decimal("0.02"))
    # "_" is the land of all other countries
    problems += compare_names("land", set(data["land"]) - {"_"}, countries)
    return line(problems, f"{len(layers)} layers, {len(countries)} countries")


def flows_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """What comes into the United States from each other country, and what goes
    to companies without a head office on the map."""
    abroad = defaultdict(Decimal)
    unseated = Decimal(0)
    for deal in tables.ranked:
        payer = tables.companies[deal["payer"]]["country"]
        receiver = tables.companies[deal["receiver"]]
        if receiver["country"] == HOME and payer not in ("", HOME):
            abroad[payer] += deal["usd"]
        if receiver["lon"] is None:
            unseated += deal["usd"]
    names = [name for name, _ in data["abroad"]]
    problems = compare_names("abroad", names, abroad)
    for name, usd in data["abroad"]:
        problems += compare(f"abroad, {name}", usd, abroad.get(name, 0), 1)
    sums = [usd for _, usd in data["abroad"]]
    problems += largest_first("abroad", sums)
    problems += compare("noseat", data["noseat"], unseated, 1)
    return line(
        problems,
        f"{written(sum(abroad.values()))} bn into the {HOME} from {len(abroad)} "
        f"countries, {written(unseated)} bn to companies without a head office",
    )


def pairs_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """Each payer and receiver that both stand in "companies" make one link,
    with the sum of their deals and the names of who pays."""
    counted = defaultdict(list)
    names = set(standing(data))
    for deal in tables.ranked:
        if {deal["payer"], deal["receiver"]} <= names:
            counted[f"{deal['payer']} pays {deal['receiver']}"].append(deal)
    on_page = [
        f"{name_at(data, row['p'])} pays {name_at(data, row['r'])}"
        for row in data["links"]
    ]
    problems = compare_names("links", on_page, counted)
    for pair, row in zip(on_page, data["links"]):
        if pair not in counted:
            continue
        key, deals = f"links, {pair}", counted[pair]
        problems += compare(f"{key}, usd", row["usd"], dollars(deals), 3)
        problems += compare_text(f"{key}, who", row["who"], payer_labels(deals))
    sums = [row["usd"] for row in data["links"]]
    problems += largest_first("links", sums)
    return line(problems, f"{len(counted)} pairs of a payer and a receiver")


# The sources, the last run and the newest deals


def sources_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """The two lists with their credit and licence, and the dollars of each."""
    problems = compare("sources", data["sources"], SOURCES)
    problems += compare("licence", data["licence"], LICENCE)
    said = data["said"]["from"]
    parts = []
    for source in (*LIST_PAGES, FILING):
        usd = dollars([deal for deal in tables.ranked if deal["source"] == source])
        problems += compare(f"said.from.{source}", said[source], usd, 6)
        parts.append(f"{source} {written(usd)} bn")
    return line(problems, ", ".join(parts))


def run_matches(data: dict, tables: Tables) -> tuple[bool, str]:
    """The last run that passed, and so wrote the page: when it started, and the
    filings read and the new deals of all runs that passed on its day."""
    passed = [row for row in tables.daily_runs if row["outcome"] in PASSED]

    def new_deals(row: dict) -> int:
        # The first runs counted the new rows of the page, not the deals
        return int(row["new_deals"] or row["new_rows"] or 0)

    last, run = passed[-1], data["run"]
    day = minute(last["run"])[:10]
    of_day = [row for row in passed if minute(row["run"])[:10] == day]
    read = sum(int(row["fetched"] or 0) for row in of_day)
    new = sum(new_deals(row) for row in of_day)
    with_news = [minute(row["run"])[:10] for row in passed if new_deals(row)]
    at = max(minute(last["run"]), tables.read_at)
    problems = [
        *compare("asof", data["asof"], tables.read_at[:10]),
        *compare("run.at", run["at"], at),
        *compare("run.read", run["read"], read),
        *compare("run.new", run["new"], new),
        *compare("run.last", run["last"], with_news[-1] if with_news else ""),
    ]
    return line(problems, f"{at} UTC, {read} filings and {new} new deals that day")


def news_match(data: dict, tables: Tables) -> tuple[bool, str]:
    """Every deal in filings, the newest first, also those that are not final,
    each with a link to its filing."""
    filings = [deal for deal in tables.deals if deal["source"] == FILING]

    def age(deal: dict) -> tuple:
        return deal["day"], deal["usd"] or 0, deal["amount"] != NO_AMOUNT

    newest = sorted(filings, key=age, reverse=True)
    problems, on_page = [], []
    for row in data["news"]:
        key = f"news, {row['title']}, {row['day']}"
        deal = next((d for d in filings if row["src"] in d["links"]), None)
        if not deal:
            problems.append(f"{key}, src: {row['src']} is no filing of a deal")
            continue
        on_page.append(deal)
        for field in ("day", "title", "amount"):
            problems += compare(f"{key}, {field}", row[field], deal[field])
        stated = deal["amount"] != NO_AMOUNT
        problems += compare(f"{key}, stated", row["stated"], stated)
    # Compared by day and dollars, so that equals may stand for each other
    once = len({deal["id"] for deal in on_page}) == len(on_page)
    if not once or list(map(age, on_page)) != list(map(age, newest)):
        titles = [deal["title"] for deal in newest]
        problems += compare("news", [row["title"] for row in data["news"]], titles)
    days = " to ".join(sorted({deal["day"] for deal in (newest[:1] + newest[-1:])}))
    return line(problems, f"{len(newest)} deals in filings, {days}")


# The check


# The two measurements that the intro and chapter 7 name, as the programs of
# packages 007 and 010 wrote them into their numbers files (spec 019)
DOCS = Path(__file__).parent.parent / "docs"
PERSON_NUMBERS = DOCS / "fresh-sample-numbers.md"
PERSON_LINE = re.compile(
    r"\| The same label as the model \| (\d+) of (\d+) \| (\d+) of \d+ \|"
)
LISTS_NUMBERS = DOCS / "earlier-numbers.md"
LISTS_LINE = re.compile(r"\*\*(\d+) of the (\d+) deals with a filing agreed")


def proof_matches(data: dict, tables: Tables) -> tuple[bool, str]:
    """The filings that the model read, on which filing days, those it marked as
    reporting a deal, the filings read and marked on each day (spec 020), and
    the measurements of a person and of the lists."""
    proof = data["proof"]
    days = [tables.filing_days[row["accession"]] for row in tables.answers]
    flagged = sum(row["label"] in ("yes", "borderline") for row in tables.answers)
    marked = Counter(
        tables.filing_days[row["accession"]]
        for row in tables.answers
        if row["label"] in ("yes", "borderline")
    )
    per_day = Counter(days)
    each_day = [[day, per_day[day], marked[day]] for day in sorted(per_day)]
    first, rows, final = map(
        int, PERSON_LINE.search(PERSON_NUMBERS.read_text()).groups()
    )
    agree, checked = map(int, LISTS_LINE.search(LISTS_NUMBERS.read_text()).groups())
    problems = [
        *compare("proof.read", proof["read"], len(tables.answers)),
        *compare("proof.flagged", proof["flagged"], flagged),
        *compare("proof.first", proof["first"], min(days, default="")),
        *compare("proof.last", proof["last"], max(days, default="")),
        *compare("proof.days", proof["days"], each_day),
        *compare(
            "proof.person",
            proof["person"],
            {"rows": rows, "first": first, "final": final},
        ),
        *compare("proof.lists", proof["lists"], {"agree": agree, "checked": checked}),
    ]
    return line(
        problems,
        f"{len(tables.answers)} filings read, {flagged} marked; a person agreed on "
        f"{final} of {rows}, the lists on {agree} of {checked}",
    )


def keys_match(data: dict, _: Tables) -> tuple[bool, str]:
    """The block, its parts and each kind of row have the keys of KEYS, no other."""
    problems = []
    for path, keys in KEYS.items():
        rows = [data]
        for part in path.split(".") if path else ():
            inside = [row[part] for row in rows if part in row]
            rows = [
                row
                for part in inside
                for row in (part if isinstance(part, list) else [part])
            ]
        # Only said.fund can be null. The lines below find any other part that is
        found = [set(row) for row in rows if row is not None]
        known = {key.removesuffix("?") for key in keys.split()}
        needed = set(keys.split()) & known
        where = path or "the block"
        lacking = {key for row in found for key in needed - row}
        unknown = {key for row in found for key in row - known}
        problems += [f"{where}: {key} is missing" for key in sorted(lacking)]
        problems += [f"{where}: nothing counts {key}" for key in sorted(unknown)]
    count = sum(len(keys.split()) for keys in KEYS.values())
    return line(problems, f"{count} keys in the block and in {len(KEYS) - 1} parts")


LINES = (
    ("018-8 the data of the start page", keys_match),
    ("018-8 the deals and the total", deals_match),
    ("018-8 the three groups", groups_match),
    ("018-8 who pays in each deal", parties_match),
    ("018-8 every deal links to a filing or to its list", links_lead_to_sources),
    ("018-8 the ranking of investments", lambda d, t: ranking_matches(d, t, "inv")),
    ("018-8 the ranking of orders", lambda d, t: ranking_matches(d, t, "ord")),
    ("018-8 the ranking of payers", lambda d, t: ranking_matches(d, t, "pay")),
    ("018-8 the newcomers and those not shown", newcomers_match),
    ("018-8 the rounds and orders of chapter 5", rounds_match),
    ("018-8 what is left in chapter 6", losses_match),
    ("018-8 the numbers inside the sentences", sentences_match),
    ("018-8 the companies", companies_match),
    ("018-8 the towers of the city", city_matches),
    ("018-8 the layers and the countries", places_match),
    ("018-8 the money from abroad", flows_match),
    ("018-8 the links between the companies", pairs_match),
    ("018-8 the sources and their shares", sources_match),
    ("018-8 the last run", run_matches),
    ("018-8 the newest deals", news_match),
    ("019-9 the filings read and how they were checked", proof_matches),
)
# What a value raises that is missing, or of another type than the page needs
BROKEN = (LookupError, TypeError, ValueError, ArithmeticError, AttributeError)


def read_block(html: str) -> dict:
    """The data of the page. A ValueError says why they cannot be read."""
    blocks = re.findall(
        rf'<script\b[^>]*\bid="{DATA_ID}"[^>]*>(.*?)</script>', html, re.DOTALL
    )
    if len(blocks) != 1:
        raise ValueError(f'{len(blocks)} blocks with the id "{DATA_ID}", not one')
    # As decimals, so that 161.2 is 161.2
    return json.loads(blocks[0], parse_float=Decimal)


def story_results(html: str, store) -> list[tuple[str, tuple[bool, str]]]:
    """Every line of the check of the start page."""
    try:
        data = read_block(html)
    except ValueError as error:
        return [(LINES[0][0], (False, f"no data: {error}"))]
    tables, results = read_tables(store), []
    for name, check in LINES:
        try:
            results.append((name, check(data, tables)))
        except BROKEN as error:
            problem = f"a value is broken: {type(error).__name__}: {error}"
            results.append((name, (False, problem)))
    return results
