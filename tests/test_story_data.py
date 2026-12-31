"""Tests of page/story_data.py, the data of the start page (spec 018).

The rules are tested on a few deals made by hand: a company is called by its
name there, which is its key too, and has a seat in San Francisco and the
floor "cloud" unless a test says otherwise. Every such set of data also goes
through complete(), which says what must hold for any data.

The tests at the end build the data from the copy of the tables in data/. The
daily run changes it every day, so they test only what is true on any day.
"""

import json
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import pairwise

import pytest
from test_extraction import COPY

from page import build, check_story, story_data
from page.common import counts_in_sums
from page.details import Details
from page.map import earlier_facts
from page.story_data import story_data as data_of

READ = {"run_time": "2026-12-16 18:13 UTC"}
DAY = "2026-12-10"
SIX_FLOORS = {"models", "cloud", "data-centres", "money", "chips", "power"}
SAN_FRANCISCO = {
    "city": "SAN FRANCISCO",
    "region": "CA",
    "country": "CA",
    "postcode": "94103",
    "listed_as": "",
}
SINGAPORE = {
    "city": "SINGAPORE",
    "region": "U0",
    "country": "SINGAPORE",
    "postcode": "",
    "listed_as": "",
}


# Deals made by hand


class Tables:
    """A store that holds a few rows made by hand."""

    def __init__(self, tables: dict[str, list[dict]]):
        self.tables = tables

    def rows(self, name: str) -> list[dict]:
        return self.tables.get(name, [])


def filed(payer, receiver, billions, kind="capacity", day=DAY, **more) -> dict:
    """A final deal in a filing of the receiver, in billions of dollars."""
    deal = {
        "filer": receiver,
        "other_party": payer,
        "companies": f"{payer} and {receiver}",
        "day": day,
        "kind": kind,
        "status": "definitive",
        "stated": "exact",
        "amount": Decimal(str(billions)) * 10**9,
        "unit": "USD",
        "payer": payer,
        "receiver": receiver,
        "from_filing": True,
        **more,
    }
    in_dollars = deal["unit"] == "USD"
    return {"usd": deal["amount"] if in_dollars else None, **deal}


def listed(receiver, financiers, billions, day=DAY, **more) -> dict:
    """A round as a list records it, a row of the table earlier_deals."""
    return {
        "list": "tracker",
        "announced": day,
        "provider": receiver,
        "buyer": "",
        "financiers": financiers,
        "kind": "equity",
        "amount_usd": str(int(Decimal(str(billions)) * 10**9)),
        "status": "confirmed",
        "also_in": "",
        "sec_sources": "",
        **more,
    }


def report_of(deals, floors, seats, fields) -> tuple[Tables, Details]:
    """The report of the deals, as page.build makes it from the tables."""
    filings = [
        {**deal, "deal": f"filing-{n}"}
        for n, deal in enumerate(deals)
        if "from_filing" in deal
    ]
    rounds = [
        {"deal": f"round-{n}", **deal}
        for n, deal in enumerate(deals)
        if "from_filing" not in deal
    ]
    values = {
        value: story_data.names_in(value)
        for deal in rounds
        for value in (deal["provider"], deal["buyer"], deal["financiers"])
        if value
    }
    names = {name for found in values.values() for name in found}
    for fact in filings:
        names |= {name for name in (fact["payer"], fact["receiver"]) if name}
    floors = {name: "cloud" for name in names} | floors
    seats = {name: SAN_FRANCISCO for name in names} | seats
    store = Tables(
        {
            "companies": [
                {"name": name, "key": name, "shown": name, "by": "Claude"}
                for name in sorted(names)
            ],
            "company_floors": [
                {"key": name, "floor": floor, "why": "A test."}
                for name, floor in floors.items()
                if floor
            ],
            "company_seats": [
                {"key": name, **seat} for name, seat in seats.items() if seat
            ],
            "earlier_deals": rounds,
            "earlier_names": [
                {"value": value, "names": "; ".join(found)}
                for value, found in values.items()
            ],
            "deal_filings": [
                {
                    "deal": fact["deal"],
                    "accession": fact["deal"],
                    "day": fact["day"],
                    "filer": fact["filer"],
                    "other_party": fact["other_party"],
                }
                for fact in filings
            ],
            "fields": fields,
        }
    )
    groups = [
        {
            "deal": fact["deal"],
            "rows": [
                {
                    "accession": fact["deal"],
                    "filing_address": f"https://www.sec.gov/Archives/{fact['deal']}",
                }
            ],
        }
        for fact in filings
    ]
    return store, Details(store, filings + earlier_facts(store), groups)


# The measurements that the intro and chapter 7 name, as page.build gives them
MEASURED = {
    "person": {"rows": 19, "first": 4, "final": 17},
    "lists": {"agree": 11, "checked": 15},
}


def story(*deals, floors=None, seats=None, fields=(), read=READ) -> dict:
    """The data of the start page for these deals. A floor or a seat that is
    None is not known."""
    store, report = report_of(deals, floors or {}, seats or {}, list(fields))
    data = data_of(store, report, read, MEASURED)
    complete(data)
    return data


def names(rows: list[dict]) -> list[str]:
    return [row["name"] for row in rows]


def company(data: dict, name: str) -> dict:
    return next(row for row in data["companies"] if row["name"] == name)


def deal_to(data: dict, receiver: str) -> dict:
    return next(row for row in data["list"] if row["to"] == receiver)


# What must hold for any data


def largest_first(numbers, slack: float = 0) -> bool:
    return all(one >= other - slack for one, other in pairwise(numbers))


def complete(data: dict) -> None:
    """The data can be written as JSON, their numbers add up, and every
    company that the page can show has its place in the list of companies."""
    assert json.loads(json.dumps(data, allow_nan=False)) == data
    companies = data["companies"]
    standing = names(companies)
    assert [row["id"] for row in companies] == list(range(len(companies)))
    assert len(set(standing)) == len(standing)

    # The towers of the chapters
    rank = data["rank"]
    towers = [row for key in ("inv", "ord", "pay", "dep") for row in rank[key][:9]]
    for row in [*towers, *rank["fund"], *data["new"]["in"]]:
        assert standing[row["i"]] == row["name"] and row["i"] >= 0, row
        assert companies[row["i"]]["floor"] == row["f"], row
    for row in [*rank["inv"], *rank["ord"], *rank["pay"], *rank["dep"]]:
        assert row["i"] == -1 or standing[row["i"]] == row["name"], row
    # The script finds a tower of chapter 5 by its company
    assert len({row["i"] for row in rank["fund"]}) == len(rank["fund"])
    for row in rank["fund"]:
        if "lab" in row:
            assert standing[row["lab"]] in data["labs"]

    # The deals and the links
    for row in data["list"]:
        for side, name in (("r", "to"), ("p", "by")):
            wanted = standing.index(row[name]) if row[name] in standing else -1
            assert row[side] == wanted, row
        assert row["r"] not in row["ks"] and (row["g"] == "inv" or not row["ks"])
        assert all(0 <= place < len(companies) for place in row["ks"])
        assert row["who"] and row["src"].startswith("https://")
    for row in data["links"]:
        assert row["p"] != row["r"] and min(row["p"], row["r"]) >= 0

    # The sums
    sums = Counter()
    for row in data["list"]:
        sums[row["g"] if row["g"] in ("inv", "ord") else "off"] += row["usd"]
    for group in ("inv", "ord", "off"):
        assert data["sum"][group] == pytest.approx(sums[group], abs=1e-4)
    # Only the investments and orders make the total (spec 019)
    ranked = data["sum"]["inv"] + data["sum"]["ord"]
    assert ranked == pytest.approx(data["total"], abs=0.001)
    assert sum(data["said"]["from"].values()) == pytest.approx(data["total"], abs=0.001)
    assert data["deals"] == sum(row["g"] in ("inv", "ord") for row in data["list"])
    for key, group in (("inv", "inv"), ("ord", "ord"), ("pay", "ord")):
        of_all = sum(row["usd"] for row in rank[key])
        assert of_all == pytest.approx(data["sum"][group], abs=1e-4)
        assert largest_first(row["usd"] for row in rank[key])
    # The dollars of each lab are rounded on their own
    assert largest_first((sum(row["lost"].values()) for row in rank["dep"]), 1e-5)
    assert largest_first(row["usd"] for row in data["new"]["out"])

    # The city: one of the six floors, at most nine companies on each
    city = [row for row in companies if row["city"]]
    assert city == companies[: len(city)]
    on_floor = Counter(row["floor"] for row in city)
    assert set(on_floor) <= SIX_FLOORS and max(on_floor.values(), default=0) <= 9
    for floor in on_floor:
        assert largest_first(row["rec"] for row in city if row["floor"] == floor)
    assert data["said"]["city"]["companies"] == len(city)

    # The countries, also of a payer whose country is not known
    assert all(country for country, _ in data["abroad"])
    received = {row["id"]: row["rec"] for row in data["countries"]}
    if received:
        assert received[data["said"]["world"]["country"]] == max(received.values())

    # The land: squares inside the map, none twice in a country, and some for
    # every country of the table
    for runs in data["land"].values():
        squares = [
            (row, column)
            for row, first, length in runs
            for column in range(first, first + length)
        ]
        assert len(set(squares)) == len(squares)
        assert all(0 <= row < 64 and 0 <= column < 180 for row, column in squares)
    assert {row["id"] for row in data["countries"]} <= set(data["land"])


# The groups


def test_each_kind_has_the_group_that_the_spec_gives_it():
    kinds = {
        "inv": ["equity", "compute equity", "debt", "project finance", "JV"],
        "ord": [
            "cloud services",
            "capacity",
            "capacity lease",
            "chip purchase",
            "hardware",
            "other",
        ],
        "guarantee": ["backstop guarantee"],
        "takeover": ["M&A", "purchase"],
        "unstated": [""],
    }
    for group, of_group in kinds.items():
        for kind in of_group:
            assert story_data.group_of("deal-1", kind) == group, kind


def test_a_kind_without_a_group_stops_the_build_and_is_named():
    with pytest.raises(story_data.UnknownKind, match='"build contract"'):
        story(filed("Alpha", "Beta", 5, "build contract"))
    # A deal that does not count in the sums needs no group
    data = story(filed("Alpha", "Beta", 5, "build contract", status="planned"))
    assert data["deals"] == 0


def test_a_deal_by_its_id_can_stand_outside_the_rule_of_its_kind():
    (deal,) = story_data.EXCEPTIONS
    assert story_data.group_of(deal, "hardware") == "lease"
    assert story_data.group_of("deal-1", "hardware") == "ord"


def test_only_investments_and_orders_are_ranked_and_make_the_total():
    data = story(
        filed("Fund", "Alpha", 8, "equity"),
        filed("Alpha", "Beta", 5),
        filed("Bank", "Guaranteed", 100, "backstop guarantee"),
        filed("Buyer", "Bought", 30, "purchase"),
        filed("Alpha", "Unclear", 2, ""),
    )
    assert data["sum"] == {"inv": 8, "ord": 5, "off": 132}
    assert data["total"] == 13
    assert names(data["rank"]["inv"]) == ["Alpha"]
    assert names(data["rank"]["ord"]) == ["Beta"]
    assert names(data["rank"]["pay"]) == ["Alpha"]
    groups = {row["to"]: row["g"] for row in data["list"]}
    assert groups["Guaranteed"] == "guarantee" and groups["Bought"] == "takeover"
    assert groups["Unclear"] == "unstated"


def test_only_deals_that_count_in_the_sums_are_in_the_data():
    data = story(
        filed("Alpha", "Beta", 5),
        filed("Alpha", "Beta", 40, status="planned"),
        filed("Alpha", "Beta", 7, unit="EUR"),
        filed("Alpha", "Beta", 0, amount=None, unit="", stated=""),
    )
    assert data["deals"] == 1 and data["total"] == 5
    # What is agreed but not final stands beside the tower
    assert company(data, "Beta")["open"] == 40


# The rankings


def test_companies_with_equal_dollars_stand_in_the_order_of_the_deals():
    data = story(
        filed("Alpha", "Zeta", 5),
        filed("Alpha", "Beta", 5),
        filed("Alpha", "Eta", 2),
        filed("Alpha", "Eta", 3),
    )
    assert names(data["rank"]["ord"]) == ["Zeta", "Beta", "Eta"]
    assert data["said"]["ord"] == {"names": ["Zeta", "Beta"], "share": 67}


def test_a_share_is_rounded_as_the_browser_rounds_it():
    assert story_data.percent(Decimal(125), Decimal(1000)) == 13
    assert story_data.percent(Decimal(124), Decimal(1000)) == 12
    assert story_data.percent(Decimal(0), Decimal(0)) == 0


def test_nothing_is_lost_when_small_amounts_are_added():
    deals = [filed("Alpha", "Beta", "0.1") for _ in range(10)]
    assert story(*deals)["rank"]["ord"][0]["usd"] == 1


# Who is new


def test_new_is_first_seen_in_six_months_with_a_billion_on_two_floors():
    data = story(
        # Exactly a billion is enough
        filed("Payer", "July", 1, day="2026-07-01"),
        filed("Payer", "June", 3, day="2026-06-30"),
        filed("Payer", "Small", "0.9", day="2026-08-01"),
        filed("Payer", "Maker", 6, day="2026-07-02"),
        filed("Payer", "Known", 5, day="2026-08-03"),
        # Seen before, in another role and in a deal that does not count
        filed("Known", "Other", 1, day="2026-01-05", status="planned"),
        floors={"July": "data-centres", "Maker": "chips"},
    )
    assert data["new"]["since"] == "2026-07" and data["new"]["now"] == "2026-12"
    assert names(data["new"]["in"]) == ["July"]
    assert [(row["name"], row["seen"]) for row in data["new"]["out"]] == [
        ("Maker", ""),
        ("Known", "2026-01-05"),
    ]


def test_a_guarantee_or_a_takeover_is_no_first_money():
    data = story(
        filed("Bank", "Alpha", 50, "backstop guarantee", day="2026-08-01"),
        filed("Payer", "Alpha", 3, day="2026-09-01"),
        filed("Payer", "Bought", 9, "purchase"),
    )
    assert [(row["name"], row["day"], row["usd"]) for row in data["new"]["in"]] == [
        ("Alpha", "2026-09-01", 3)
    ]


def test_newcomers_stand_by_their_first_day_and_then_by_their_dollars():
    data = story(
        filed("Payer", "Late", 9, day="2026-09-02"),
        filed("Payer", "Little", 2, day="2026-09-01"),
        filed("Payer", "Much", 4, day="2026-09-01"),
    )
    assert names(data["new"]["in"]) == ["Much", "Little", "Late"]


def test_the_sentence_names_who_pays_most_newcomers_more_than_half():
    data = story(
        filed("Alpha", "One", 3),
        filed("Alpha", "Two", 3),
        filed("Beta", "Two", 2, "equity"),
        filed("Beta", "Three", 8),
        # Exactly half is not more than half
        filed("Alpha", "Four", 2),
        filed("Beta", "Four", 2),
        floors={"Alpha": "models", "Beta": "models"},
    )
    assert data["said"]["new"] == {"payer": "Alpha", "most": 2, "count": 4}


def test_a_month_without_a_newcomer():
    data = story(
        filed("Alpha", "Beta", 5, day="2026-12-10"),
        read={"run_time": "2027-08-01 07:30 UTC"},
    )
    assert data["new"] == {"since": "2027-03", "now": "2027-08", "in": [], "out": []}
    assert data["said"]["new"] == {"payer": "", "most": 0, "count": 0}


def test_the_six_months_cross_the_turn_of_the_year():
    assert story_data.months_before("2026-12", 5) == "2026-07"
    assert story_data.months_before("2027-03", 5) == "2026-10"
    assert story_data.months_before("2027-01", 1) == "2026-12"


# Which companies are shown


def test_a_company_of_a_row_without_floor_and_seat_is_shown_but_not_in_the_city():
    """Each of the three stands in one row only: who gets orders, who gets
    investments, who pays."""
    unknown = dict.fromkeys(("Unknown", "Funded", "Stranger"))
    data = story(
        filed("Alpha", "Beta", 900),
        filed("Alpha", "Aviation", 800),
        filed("Second", "Gamma", 650),
        filed("Stranger", "Unknown", 600),
        filed("Alpha", "Funded", 500, "equity"),
        filed("Alpha", "Nowhere", 700, "equity"),
        floors={**unknown, "Aviation": "outside"},
        seats={**unknown, "Nowhere": None},
    )
    assert data["labs"] == ["Alpha", "Second"]
    for name in unknown:
        row = company(data, name)
        assert row["floor"] == "unplaced" and row["city"] == 0
        assert (row["lon"], row["country"], row["place"]) == (None, "", "")
    assert company(data, "Aviation")["floor"] == "outside"
    assert company(data, "Aviation")["city"] == 0
    # A floor is enough for the city, the seat is for the map
    assert company(data, "Nowhere")["city"] == 1
    assert data["noseat"] == 1800


def test_a_company_that_only_chapter_5_or_only_chapter_6_shows_has_its_place():
    """The company "Hidden" has no floor and no seat, and ten get larger orders.
    complete() looks up its place."""
    sellers = [f"Seller {n}" for n in range(10)]
    unknown = {"floors": {"Hidden": None}, "seats": {"Hidden": None}}
    data = story(
        *(filed("Lab", seller, 10) for seller in sellers),
        # Exactly a billion is enough for a backer
        filed("Lab", "Hidden", 1),
        filed("Hidden", "Lab", 1, "equity"),
        **unknown,
    )
    assert "Hidden" not in names(data["rank"]["dep"][:9])
    assert names(data["rank"]["fund"]) == ["Lab", "Hidden"]
    data = story(
        *(filed(f"Payer of {seller}", seller, 10) for seller in sellers),
        filed("Lab", "Seller 0", 100),
        filed("Lab", "Hidden", 1),
        **unknown,
    )
    assert "Hidden" not in names(data["rank"]["ord"][:9] + data["rank"]["fund"])
    assert names(data["rank"]["dep"][:9]) == ["Seller 0", "Hidden"]


def test_a_floor_of_the_city_has_nine_places_for_those_of_the_rows_first():
    """Twelve companies of one floor: the nine of the row of orders stand in the
    city, also before a larger company that only pays."""
    data = story(
        *(filed("Payer", f"Seller {n:02d}", 20 - n) for n in range(11)),
        filed("Large", "Elsewhere", 500, "purchase"),
        floors={"Payer": "models", "Elsewhere": "power"},
    )
    cloud = [
        row for row in data["companies"] if row["city"] and row["floor"] == "cloud"
    ]
    assert names(cloud) == [f"Seller {n:02d}" for n in range(9)]
    # A takeover is not ranked: Large has no dollars on the page (spec 019)
    assert "Large" not in names(data["companies"])
    assert company(data, "Seller 10")["city"] == 0


def test_a_company_needs_a_billion_for_the_city():
    data = story(
        filed("Alpha", "Little", "0.2"),
        filed("Alpha", "Small", "0.4"),
        filed("Alpha", "Beta", 1),
    )
    assert [(row["name"], row["city"]) for row in data["companies"]] == [
        ("Beta", 1),
        ("Alpha", 1),
        ("Small", 0),
        ("Little", 0),
    ]


def test_a_company_whose_deals_state_0_dollars_is_not_on_the_map():
    data = story(filed("Alpha", "Beta", 5), filed("Alpha", "Zero", 0))
    assert company(data, "Beta")["lon"] and company(data, "Zero")["lon"] is None
    assert data["said"]["world"]["seats"] == 2
    cloud = next(row for row in data["floors"] if row["id"] == "cloud")
    assert cloud["n"] == data["countries"][0]["n"] == 2


def test_fewer_companies_than_places_and_no_deal_at_all():
    data = story(filed("Alpha", "Beta", 5))
    assert data["labs"] == ["Alpha"]
    assert data["said"]["pay"] == {"names": ["Alpha"], "share": 100}
    data = story()
    assert data["total"] == 0 and data["labs"] == [] and data["companies"] == []
    assert data["said"]["inv"] == {"names": [], "share": 0}
    assert data["said"]["fund"] is None
    assert data["said"]["world"] == {"country": "", "share": 0, "seats": 0}


# Chapters 5 and 6


def test_chapter_5_shows_three_backers_of_a_lab_that_get_its_orders():
    data = story(
        listed("Lab", "One, Two, Three, Four, Little, Fund", 50),
        filed("Lab", "One", 10),
        filed("Lab", "Two", 40),
        filed("Lab", "Three", 30),
        filed("Lab", "Four", 20),
        filed("Lab", "Little", "0.9"),
        filed("Lab", "No backer", 90),
        # An order from somebody else does not count
        filed("Else", "Fund", 60),
    )
    lab = company(data, "Lab")["id"]
    fund = data["rank"]["fund"]
    assert [(row["name"], row["usd"]) for row in fund] == [
        ("Lab", 50),
        ("Else", 0),
        ("Two", 40),
        ("Three", 30),
        ("Four", 20),
    ]
    assert [row["lab"] for row in fund[2:]] == [lab, lab, lab]
    assert data["said"]["fund"] == {
        "lab": "Lab",
        "names": ["Two", "Three", "Four"],
        "orders": 90,
        "rounds": 50,
        "upto": False,
        "together": 50,
        "others": ["One", "Little", "Fund"],
        "more": False,
    }


def test_a_company_stands_in_chapter_5_once_and_a_lab_is_no_backer():
    data = story(
        listed("Lab A", "Both, One, Two, Same, Lab B", 50),
        listed("Lab B", "Both, Same", 20),
        filed("Lab A", "Lab B", 30),
        filed("Lab A", "Both", 9),
        filed("Lab B", "Both", 10),
        filed("Lab A", "One", 8),
        filed("Lab A", "Two", 7),
        # The same from both: it stands beside the first
        filed("Lab A", "Same", 4),
        filed("Lab B", "Same", 4),
    )
    standing = names(data["companies"])
    fund = data["rank"]["fund"]
    assert names(fund[:2]) == data["labs"] == ["Lab A", "Lab B"]
    assert [(row["name"], standing[row["lab"]], row["usd"]) for row in fund[2:]] == [
        ("One", "Lab A", 8),
        ("Two", "Lab A", 7),
        ("Same", "Lab A", 4),
        ("Both", "Lab B", 10),
    ]
    said = data["said"]["fund"]
    assert (said["names"], said["orders"]) == (["One", "Two", "Same"], 19)
    assert said["others"] == ["Both", "Lab B"]


def test_the_sentence_of_chapter_5_says_when_a_round_names_more_payers():
    def more(financiers: str) -> bool:
        data = story(
            listed("Lab", financiers, 50),
            listed("Lab", "Two", 5),
            filed("Lab", "One", 3),
            filed("Lab", "Two", 2),
            filed("Else", "Fund", 1),
        )
        said = data["said"]["fund"]
        assert (said["names"], said["others"]) == (["One", "Two"], ["Fund"])
        return said["more"]

    assert not more("One, Fund")
    # No deal says what the silent one pays, so the page does not show it
    assert more("One, Fund, Silent")


def test_the_sentence_of_chapter_5_is_about_the_first_lab_with_a_backer():
    data = story(
        filed("First", "Seller", 100),
        filed("Second", "Both", 20),
        filed("Both", "Second", 7, "equity", stated="up to"),
        filed("Fund", "Second", 9, "equity"),
    )
    assert data["labs"] == ["First", "Second"]
    said = data["said"]["fund"]
    # The round of the fund alone is not a round of the backer
    assert (said["lab"], said["names"], said["rounds"]) == ("Second", ["Both"], 7)
    assert (said["upto"], said["together"], said["others"]) == (True, 0, [])


def test_without_a_backer_chapter_5_shows_the_two_labs():
    data = story(
        filed("Lab", "Seller", 9),
        filed("Fund", "Lab", 5, "equity"),
        filed("Other", "Seller", 2),
    )
    assert names(data["rank"]["fund"]) == ["Lab", "Other"]
    assert data["said"]["fund"] is None


def test_chapter_6_says_what_each_lab_pays_those_who_depend_on_them():
    data = story(
        # Two orders: the dollars from the labs count, not the largest order
        filed("Lab A", "Seller", 30),
        filed("Lab A", "Seller", 30),
        filed("Lab B", "Seller", 5),
        filed("Third", "Seller", 4),
        filed("Lab B", "Second", 50),
        filed("Third", "Independent", 30),
        # No order: it is not lost
        filed("Lab A", "Second", 20, "equity"),
    )
    assert data["labs"] == ["Lab A", "Lab B"]
    rows = [(row["name"], row["usd"], row["lost"]) for row in data["rank"]["dep"]]
    assert rows == [
        ("Seller", 69, {"Lab A": 60, "Lab B": 5}),
        ("Second", 50, {"Lab B": 50}),
    ]


# The words and the source of a deal


def test_every_payer_of_a_round_is_named_as_the_list_names_it():
    in_words, names_in = story_data.in_words, story_data.names_in
    text = "SoftBank, MGX (co-leads); Nvidia; $3B retail"
    assert in_words(text) == (
        "SoftBank, MGX (co-leads), Nvidia, $3 bn from retail investors"
    )
    assert names_in(text) == ["SoftBank", "MGX", "Nvidia"]
    text = "At-the-market program via BofA, Citi, and others"
    assert in_words(text) == "BofA, Citi and others (underwriters)"
    assert names_in(text) == ["BofA", "Citi"]
    text = "PIMCO (~$10B of ~$14B bonds); $2B equity from Related Digital"
    assert names_in(text) == ["PIMCO", "Related Digital"]


def test_a_pair_with_several_payers_names_them():
    data = story(
        # The larger of its two rounds decides
        listed("Alpha", "One, Two, Three", 1),
        listed("Alpha", "One, Two", 5),
        listed("Beta", "One, Two, Three", 5),
        filed("One", "Gamma", 2),
    )
    who = {names(data["companies"])[row["r"]]: row["who"] for row in data["links"]}
    assert who == {"Alpha": "One and Two", "Beta": "One and others", "Gamma": "One"}
    assert company(data, "Alpha")["tp"] == ["One and Two", 6]
    assert (deal_to(data, "Beta")["who"], deal_to(data, "Beta")["n"]) == (
        "One, Two, Three",
        3,
    )
    cloud = next(row for row in data["floors"] if row["id"] == "cloud")
    assert cloud["tp"] == ["One and others", 13]


def test_the_agent_of_the_lenders_is_called_one():
    quote = "Bank, as administrative agent for the lenders"
    data = story(
        filed("Bank", "Alpha", 5, "debt"),
        filed("Other", "Beta", 5, "debt"),
        # The company that files pays, and the quote speaks of the other party
        filed("Payer", "Bank", 5, filer="Payer", other_party="Bank"),
        fields=[
            {"accession": "filing-0", "other_party_quote": quote},
            {"accession": "filing-2", "other_party_quote": quote},
        ],
    )
    assert {row["to"]: row["who"] for row in data["list"]} == {
        "Alpha": "Bank (agent for the lenders)",
        "Beta": "Other",
        "Bank": "Payer",
    }


def test_a_deal_links_to_its_filing_or_else_to_its_list():
    data = story(
        filed("One", "Alpha", 5),
        listed("Beta", "One", 5, sec_sources="https://www.sec.gov/a https://x.test"),
        listed("Gamma", "One", 5),
    )
    sources = {row["to"]: (row["src"], row["via"], row["from"]) for row in data["list"]}
    assert sources == {
        "Alpha": ("https://www.sec.gov/Archives/filing-0", "SEC filing", "filing"),
        "Beta": ("https://www.sec.gov/a", "SEC filing", "tracker"),
        "Gamma": (
            "https://carbonneutraldatacenter.com/tracker",
            "Deal list",
            "tracker",
        ),
    }
    assert data["said"]["from"] == {"ledger": 0, "tracker": 10, "filing": 5}


def test_a_limit_is_said_for_a_filing_and_for_a_deal_of_the_ledger(
    monkeypatch, tmp_path
):
    ledger = tmp_path / "ledger.csv"
    ledger.write_text(
        "# a comment\nid,value_qualifier\na,up_to\nb,at_least\nc,approximately\n"
    )
    monkeypatch.setattr(story_data, "LEDGER_PATH", ledger)
    data = story(
        listed("Alpha", "One", 5, deal="a", list="ledger"),
        listed("Beta", "One", 5, deal="b", list="ledger"),
        listed("Gamma", "One", 5, deal="c", list="ledger"),
        filed("One", "Delta", 5, stated="up to"),
    )
    assert {row["to"]: row["q"] for row in data["list"]} == {
        "Alpha": "up to",
        "Beta": "at least",
        "Gamma": "",
        "Delta": "up to",
    }


def test_a_deal_of_the_ledger_says_how_many_years_it_runs(monkeypatch, tmp_path):
    """Where the ledger states a term, the page says it with the amount (spec
    019); elsewhere it says nothing."""
    ledger = tmp_path / "ledger.csv"
    ledger.write_text("id,value_qualifier,term_years\nlong,,5\nopen,,\n")
    monkeypatch.setattr(story_data, "LEDGER_PATH", ledger)
    data = story(
        listed("Alpha", "One", 5, deal="long", list="ledger"),
        listed("Beta", "One", 5, deal="open", list="ledger"),
        filed("One", "Gamma", 5),
    )
    assert {row["to"]: row["y"] for row in data["list"]} == {
        "Alpha": 5,
        "Beta": 0,
        "Gamma": 0,
    }


def test_a_backlog_of_the_ledger_is_not_ranked(monkeypatch, tmp_path):
    """The ledger marks a sum of all orders of a company as its backlog. It is
    not one deal, so it is not ranked and not in the total (spec 019)."""
    ledger = tmp_path / "ledger.csv"
    ledger.write_text(
        "id,value_qualifier,value_basis\nbacklog,,total_backlog\norder,,base_term\n"
    )
    monkeypatch.setattr(story_data, "LEDGER_PATH", ledger)
    data = story(
        listed("Alpha", "One", 400, deal="backlog", list="ledger", kind="capacity"),
        listed("Beta", "One", 5, deal="order", list="ledger", kind="capacity"),
    )
    assert {row["to"]: row["g"] for row in data["list"]} == {
        "Alpha": "backlog",
        "Beta": "ord",
    }
    assert data["total"] == 5 and data["sum"]["off"] == 400
    assert names(data["rank"]["ord"]) == ["Beta"]
    assert company(data, "One")["pay"] == 5


def test_the_news_are_all_filings_newest_first_also_those_outside_the_sums():
    data = story(
        *(filed("One", "Old", n, day="2026-12-01") for n in range(1, 9)),
        filed("One", "New", 1, day="2026-12-09"),
        filed("One", "Largest", 3, day="2026-12-09", status="planned", stated="up to"),
        listed("Alpha", "One", 5, day="2026-12-15"),
    )
    assert len(data["news"]) == 10
    assert data["news"][0] == {
        "day": "2026-12-09",
        "title": "One pays Largest",
        "amount": "Up to $3 billion",
        "stated": True,
        "src": "https://www.sec.gov/Archives/filing-9",
    }
    assert data["news"][1]["title"] == "One pays New"


def test_of_one_day_dollars_come_first_then_megawatts_then_no_amount():
    """Spec 025: an amount in another currency stands where its dollars put it."""
    data = story(
        filed("One", "Silent", 0, amount=None, unit="", stated=""),
        filed("One", "Power", 0, amount=Decimal(50), unit="MW"),
        filed("One", "Small", 1),
        filed("One", "Won", 0, amount=Decimal(3 * 10**12), unit="KRW")
        | {"usd": Decimal(2 * 10**9)},
        filed("One", "Unknown", 0, amount=Decimal(10**9), unit="TWD"),
    )
    assert [row["title"] for row in data["news"]] == [
        "One pays Won",
        "One pays Small",
        "One pays Power",
        "One pays Unknown",
        "One pays Silent",
    ]
    assert [row["stated"] for row in data["news"]] == [True] * 4 + [False]
    # A converted deal counts like one in dollars
    assert company(data, "Won")["rec"] == 2


# The last run


def run(at: str, outcome="published", fetched="9", new="0", rows="0") -> dict:
    return {
        "run": f"daily-{at}Z",
        "outcome": outcome,
        "fetched": fetched,
        "new_deals": new,
        "new_rows": rows,
    }


def test_the_top_names_the_last_run_that_published_the_page():
    runs = [
        run("20261212T205101", new="", rows="16"),
        run("20261214T072301", outcome="nothing new", fetched="0"),
        run("20261215T072301", outcome="broke off", new="3"),
    ]
    assert story_data.run_data(runs, "2026-12-12 20:55") == {
        "at": "2026-12-14 07:23",
        "read": 0,
        "new": 0,
        "last": "2026-12-12",
    }
    # The filings were read after the run started
    assert story_data.run_data(runs[:1], "2026-12-12 20:55") == {
        "at": "2026-12-12 20:55",
        "read": 9,
        "new": 16,
        "last": "2026-12-12",
    }
    # These publish the page too, with what they found
    for outcome in ("waiting", "stopped: budget", "no filing day"):
        runs[2] = run("20261215T072301", outcome=outcome, fetched="410", new="3")
        assert story_data.run_data(runs, "2026-12-12 20:55") == {
            "at": "2026-12-15 07:23",
            "read": 410,
            "new": 3,
            "last": "2026-12-15",
        }
    assert story_data.run_data([], "2026-12-12 20:55") == {
        "at": "2026-12-12 20:55",
        "read": 0,
        "new": 0,
        "last": "",
    }


def test_a_second_run_of_the_day_does_not_hide_the_news_of_the_first():
    """Two runs of one day: the page says when the last one started, and the
    filings and new deals of both (spec 019)."""
    runs = [
        run("20261216T215101", fetched="9", new="1"),
        run("20261217T142743", fetched="335", new="12"),
        run("20261217T150111", outcome="nothing new", fetched="0", new="0"),
    ]
    assert story_data.run_data(runs, "2026-12-17 14:35") == {
        "at": "2026-12-17 15:01",
        "read": 335,
        "new": 12,
        "last": "2026-12-17",
    }


# The countries and the land


def test_the_countries_add_up_their_companies_and_what_comes_from_abroad():
    data = story(
        filed("Asian", "Texan", 5),
        filed("Asian", "Neighbour", 2),
        filed("Texan", "Other", 1),
        seats={"Asian": SINGAPORE, "Neighbour": SINGAPORE},
    )
    assert [
        (row["id"], row["rec"], row["pay"], row["n"]) for row in data["countries"]
    ] == [
        ("Singapore", 2, 7, 2),
        ("United States", 6, 1, 2),
    ]
    assert data["abroad"] == [["Singapore", 5]]
    assert data["said"]["world"] == {
        "country": "United States",
        "share": 75,
        "seats": 4,
    }
    # Too small for a square of two degrees, so it gets the one of its company.
    # It comes last, so that the script draws it over the land of a neighbour
    assert len(data["land"]["Singapore"]) == 1
    assert list(data["land"])[-1] == "Singapore"


def test_the_squares_of_land_lie_in_their_countries():
    squares = story_data.land_squares()

    def at(lat: float, lon: float) -> str | None:
        return squares.get((int((75 - lat) // 2), int((lon + 180) // 2)))

    assert at(39, -98) == "United States"
    assert at(-25, 135) == "Australia"
    assert at(47, 3) == "France"
    assert at(65, 100) == "Russia"
    assert at(30, -40) is None
    # Land without a company on the map is drawn without its name
    data = story(filed("Alpha", "Beta", 5))
    assert set(data["land"]) == {"United States", "_"}
    strips = data["land"]["United States"] + data["land"]["_"]
    assert sum(length for _, _, length in strips) == len(squares)


# The copy of the tables: what is true on any day


@pytest.fixture(scope="module")
def report() -> Details:
    read = build.page_data(COPY)
    facts = read["facts"] + earlier_facts(COPY)
    return Details(COPY, facts, read["groups"])


@pytest.fixture(scope="module")
def data(report) -> dict:
    run_time = build.last_run(COPY.rows("answer_runs"))
    return data_of(COPY, report, {"run_time": run_time}, MEASURED)


def test_the_data_of_the_copy_are_complete(data):
    complete(data)
    assert set(data) == {
        "asof",
        "deals",
        "total",
        "floors",
        "countries",
        "abroad",
        "noseat",
        "companies",
        "links",
        "list",
        "new",
        "run",
        "news",
        "sources",
        "land",
        "rank",
        "sum",
        "labs",
        "said",
        "proof",
        "licence",
    }


def ranked_sums(data: dict) -> dict[str, dict[str, float]]:
    """What each company receives and pays in the investments and orders of
    the list, by its name."""
    sums = defaultdict(lambda: {"receives": 0.0, "pays": 0.0})
    for row in data["list"]:
        if row["g"] in ("inv", "ord"):
            sums[row["to"]]["receives"] += row["usd"]
            sums[row["by"]]["pays"] += row["usd"]
    return sums


def test_the_total_is_the_sum_of_the_investments_and_orders(report, data):
    """Since spec 019 a deal that counts in the sums but is not ranked, such
    as a guarantee, adds nothing to the total or to a company."""
    sums = ranked_sums(data)
    for side in ("receives", "pays"):
        total = sum(entry[side] for entry in sums.values())
        assert data["total"] == pytest.approx(total, abs=0.001)
    counted = sum(fact["amount"] for fact in report.facts if counts_in_sums(fact))
    assert data["total"] < counted / 10**9
    for row in data["companies"]:
        assert row["rec"] == pytest.approx(sums[row["name"]]["receives"], abs=0.0011)
        assert row["pay"] == pytest.approx(sums[row["name"]]["pays"], abs=0.0011)


def on_the_map(data: dict) -> set[str]:
    """The names of the companies with a place on the map, after making sure
    that the page counts as many in its sentence and in its countries."""
    names_on_map = {row["name"] for row in data["companies"] if row["lon"] is not None}
    assert data["said"]["world"]["seats"] == len(names_on_map)
    assert sum(row["n"] for row in data["countries"]) == len(names_on_map)
    return names_on_map


def test_every_company_with_money_and_a_seat_is_on_the_map(report, data):
    # The dollars come from the tables and not from the list of the page: there
    # an amount of 500 dollars or less is rounded to 0. A filing can state an
    # amount of 0 dollars, and money_of leaves such a company out
    money = check_story.money_of(check_story.read_tables(COPY))
    seated = {report.names[key] for key in report.seats}
    assert on_the_map(data) == seated & set(money)


def test_a_company_with_a_few_dollars_is_on_the_map():
    """Its amount is 0 in the list, which holds billions with six digits."""
    data = story(filed("Alpha", "Beta", 5), filed("Gamma", "Tiny", "0.0000001"))
    assert deal_to(data, "Tiny")["usd"] == 0
    assert on_the_map(data) == {"Alpha", "Beta", "Gamma", "Tiny"}


def test_the_newcomers_of_the_copy_obey_their_rule(report, data):
    new = data["new"]
    first_day = {}
    for deal in data["list"]:
        if deal["g"] in ("inv", "ord"):
            day = first_day.setdefault(deal["to"], deal["day"])
            first_day[deal["to"]] = min(day, deal["day"])
    for row in new["in"] + new["out"]:
        assert row["usd"] >= 1 and row["day"][:7] >= new["since"], row
        assert row["day"] == first_day[row["name"]], row
    for row in new["in"]:
        assert row["f"] in ("cloud", "data-centres"), row
    earlier = {
        report.names[key]
        for fact in report.facts
        if fact["day"][:7] < new["since"]
        for key in (fact["payer"], fact["receiver"])
        if key
    }
    assert not earlier & set(names(new["in"]))
    for row in new["out"]:
        assert row["seen"] or row["f"] not in ("cloud", "data-centres"), row


def test_the_links_hold_the_deals_between_the_companies_shown(data):
    between = [
        row["usd"]
        for row in data["list"]
        if min(row["r"], row["p"]) >= 0 and row["g"] in ("inv", "ord")
    ]
    links = [row["usd"] for row in data["links"]]
    assert sum(links) == pytest.approx(sum(between), abs=0.001 * len(links) + 0.001)
    assert links == sorted(links, reverse=True)


def test_chapters_5_and_6_stand_on_the_deals_of_the_copy(data):
    standing = names(data["companies"])
    orders = [row for row in data["list"] if row["g"] == "ord"]
    for row in data["rank"]["fund"]:
        if "lab" not in row:
            continue
        lab = standing[row["lab"]]
        its = [d["usd"] for d in orders if (d["by"], d["to"]) == (lab, row["name"])]
        assert row["usd"] == pytest.approx(sum(its), abs=1e-4) and row["usd"] >= 1
        assert any(
            row["i"] in deal["ks"]
            for deal in data["list"]
            if deal["g"] == "inv" and deal["to"] == lab
        )
    for row in data["rank"]["dep"]:
        assert row["lost"] and set(row["lost"]) <= set(data["labs"])
        for lab, usd in row["lost"].items():
            its = [d["usd"] for d in orders if (d["by"], d["to"]) == (lab, row["name"])]
            assert usd == pytest.approx(sum(its), abs=1e-4)


def test_the_news_and_the_run_of_the_copy_come_from_the_tables(data):
    assert len(data["news"]) == len(COPY.rows("deals"))
    days = [row["day"] for row in data["news"]]
    assert days == sorted(days, reverse=True)
    assert days[0] == max(row["first_day"] for row in COPY.rows("deals"))
    assert data["run"]["at"][:10] >= data["asof"] >= days[0]
    assert data["licence"]["url"].startswith("https://creativecommons.org/")


def test_the_proof_counts_the_filings_read_and_marked(data):
    """Chapter 7 and the intro: the filings that the model has read, on which
    filing days, and those it marked as reporting a deal (spec 019)."""
    answers = COPY.rows("answers")
    proof = data["proof"]
    assert proof["read"] == len(answers)
    assert proof["flagged"] == sum(
        row["label"] in ("yes", "borderline") for row in answers
    )
    assert proof["first"] <= proof["last"]
    assert proof["person"] == MEASURED["person"] and proof["lists"] == MEASURED["lists"]
