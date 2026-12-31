"""Tests of the check of the start page (page/check_story.py, spec 018).

Most of them use a small world of ten companies and 18 deals, with the page
that belongs to it. Its numbers were added up by hand, so that they do not come
from the code they test. The last ones read the committed page and the copy of
the tables in data/, which change every day, so they hold no value of a day.
"""

import copy
import json
from decimal import Decimal

import pytest
from test_extraction import COPY, database

from page import check, check_story

START_PAGE = check.SITE_FOLDER / "index.html"
LEDGER_PAGE = "https://www.regardsofwallstreet.com/data/ai-deals"
TRACKER_PAGE = "https://carbonneutraldatacenter.com/tracker"
PROSPECTUS = "https://www.sec.gov/Archives/edgar/data/9/prospectus.htm"

# The small world: its tables

NEW_YORK = {"city": "New York", "country": "United States"}
# Name, layer and head office. Grey has no layer yet, Fund and Tiny no seat
COMPANIES = [
    ("Lab A", "models", NEW_YORK),
    ("Lab B", "models", {"city": "London", "country": "United Kingdom"}),
    ("Cloud One", "cloud", NEW_YORK),
    ("Cloud Two", "cloud", {"city": "Paris", "country": "France"}),
    ("Hall", "data-centres", {"city": "Toronto", "country": "Canada"}),
    ("Bank", "money", {"city": "Tokyo", "country": "Japan"}),
    ("Fund", "money", None),
    ("Chipco", "chips", NEW_YORK),
    ("Grey", None, NEW_YORK),
    ("Tiny", "outside", None),
]
ROUND = "Bank, Cloud One (co-leads); Fund, $3B retail"
# What a list calls several companies at once
VALUES = {
    ROUND: "Bank; Cloud One; Fund",
    "Lab A; Bank": "Lab A; Bank",
    "Various buyers": "unnamed",
}
# Day, provider, buyer, financiers, kind, billions, status
LISTED = {
    "a-cloud-one": "2025-03-10|Cloud One|Lab A||cloud_services|100|binding",
    "a-hall": "2026-08-04|Hall|Lab A; Bank||capacity_lease|40|binding",
    "b-cloud-two": "2026-09-01|Cloud Two|Lab B||cloud_services|30|binding",
    "round-a": f"2026-02-02|Lab A||{ROUND}|equity|50|confirmed",
    "round-b": "2026-04-20||Lab B|Cloud Two|compute_equity|10|binding",
    "guarantee": "2026-08-17||Lab A|Chipco|backstop_guarantee|20|binding",
    # Three that do not count: not final, superseded, and no named buyer
    "plan": "2025-09-22||Lab A|Fund|compute_equity|60|loi_mou",
    "old": "2025-01-01|Cloud One|Lab A||cloud_services|90|superseded",
    "backlog": "2026-09-10|Cloud One|Various buyers||cloud_services|500|binding",
}
# Day, filer, other party, who pays, kind, stated, amount, unit, status
FILED = {
    "1": "2026-12-01|Grey|Chipco|the filer|hardware|exact|2000000000|USD|definitive",
    "3": "2026-12-05|Grey|Chipco|the other party||exact|500000000|USD|definitive",
    "4": "2026-12-06|Cloud One|Tiny|the filer|purchase|exact|300000000|USD|definitive",
    "5": "2026-12-07|Cloud One|Bank|the other party|debt|exact|1500000000|USD|definitive",
    "6": "2026-12-14|Lab B|Cloud One|the filer|capacity|exact|5000000|EUR|definitive",
    "7": "2026-12-15|Grey||not stated|other|none|||unclear",
    # One deal in two filings. The newest one says the amount
    "8": "2026-12-08|Lab B|Hall|the filer|capacity|exact|1000000000|USD|definitive",
    "8b": "2026-12-14|Hall|Lab B|the other party|capacity|exact|1200000000|USD|definitive",
    "9": "2026-12-14|Lab A|Hall|the filer|capacity|exact|50|MW|definitive",
    "lease": "2026-12-04|Cloud One|Fund|the other party|hardware|up to|5000000000|USD|definitive",
}
# The one deal that the rules except by its number: a lease
ACCESSIONS = {name: f"0000000001-26-00000{name}" for name in FILED} | {
    "8b": "0000000001-26-000018",
    "lease": "0001628280-26-077444",
}


def index_of(name: str) -> str:
    """The address of a filing at the SEC."""
    accession = ACCESSIONS[name]
    folder = f"https://www.sec.gov/Archives/edgar/data/77/{accession.replace('-', '')}"
    return f"{folder}/{accession}-index.htm"


def tables_of_the_world() -> dict[str, list[dict]]:
    key = {name: f"name-{name}" for name, _, _ in COMPANIES}
    listed, filings, fields, deals, deal_filings = [], [], [], [], []
    for deal, text in LISTED.items():
        day, provider, buyer, financiers, kind, billions, status = text.split("|")
        listed.append(
            {"deal": deal, "announced": day, "kind": kind, "status": status}
            | {"list": "tracker" if deal == "round-a" else "ledger"}
            | {"provider": provider, "buyer": buyer, "financiers": financiers}
            | {"amount_usd": int(billions) * 10**9}
            | {"sec_sources": PROSPECTUS if deal == "a-cloud-one" else ""}
        )
    for name, text in FILED.items():
        day, filer, other, who, kind, stated, amount, unit, status = text.split("|")
        accession = ACCESSIONS[name]
        # Filing 8b belongs to the deal of filing 8
        deal = ACCESSIONS[name.removesuffix("b")]
        filings.append({"accession": accession, "day": day, "cik": 77})
        fields.append(
            {"accession": accession, "state": "answered", "other_party": other}
            | {"other_party_quote": f"{other}, as administrative agent"}
            | {"who_pays": who, "kind": kind, "status": status}
            | {"amount_stated": stated, "amount": amount, "amount_unit": unit}
        )
        deal_filings.append(
            {"deal": deal, "accession": accession, "day": day}
            | {"filer": key[filer], "other_party": key.get(other, "")}
        )
        if deal == accession:
            companies = f"{filer} and {other or 'a party not named'}"
            deals.append({"deal": deal, "companies": companies, "first_day": day})
    # Only the bank signs for others
    for row in fields:
        if row["other_party"] != "Bank":
            row["other_party_quote"] = row["other_party"]
    values = VALUES | {name: name for name in key}
    return {
        "companies": [{"name": n, "key": k, "shown": n} for n, k in key.items()],
        "company_floors": [
            {"key": key[name], "floor": floor} for name, floor, _ in COMPANIES if floor
        ],
        "company_seats": [
            {"key": key[name], **seat} for name, _, seat in COMPANIES if seat
        ],
        "earlier_names": [{"value": v, "names": n} for v, n in values.items()],
        "earlier_deals": listed,
        "filings": filings,
        "fields": fields,
        "deals": deals,
        "deal_filings": deal_filings,
        "answers": [
            {"accession": ACCESSIONS["1"], "label": "yes"},
            {"accession": ACCESSIONS["5"], "label": "borderline"},
            {"accession": ACCESSIONS["7"], "label": "no"},
        ],
        "answer_runs": [
            {"run": "answer-20261215T035940Z", "filings": "2026-12-14"},
            {"run": "answer-20261216T181354Z", "filings": "2026-12-15"},
            {"run": "answer-20261217T090000Z", "filings": "trial"},
        ],
        "daily_runs": [
            {"run": "daily-20261215T034637Z", "outcome": "published"}
            | {"fetched": 377, "new_deals": 15},
            {"run": "daily-20261216T180420Z", "outcome": "nothing new"}
            | {"fetched": 2, "new_deals": 0},
            {"run": "daily-20261216T190000Z", "outcome": "failed check"}
            | {"fetched": 9, "new_deals": 9},
        ],
    }


@pytest.fixture
def store(tmp_path, monkeypatch):
    """The tables of the small world. Every field is shown, and the ledger says
    "at least" of one deal."""
    ledger = tmp_path / "ledger.csv"
    text = "# The ledger\nid,value_qualifier\na-cloud-one,at_least\nround-b,up_to\n"
    ledger.write_text(text, encoding="utf-8")
    monkeypatch.setattr(check_story, "LEDGER_PATH", ledger)
    shown = dict.fromkeys(check.FIELD_KEYS, True)
    monkeypatch.setattr(check, "shown_fields", lambda: shown)
    small = database(tmp_path)
    small.replace(tables_of_the_world())
    return small


# The small world: its page, added up by hand

# Fund pays only in a lease, which is not ranked, and has no seat: since spec 019
# it has no dollars, and the page does not show it
NAMES = [
    *("Lab A", "Lab B", "Cloud One", "Cloud Two", "Hall"),
    *("Bank", "Chipco", "Grey"),
]
FLOOR = {name: floor or "unplaced" for name, floor, _ in COMPANIES}


def company(name, rec, pay, tp, tr, place="", **more):
    """A row of "companies". The places of the cities are those of page/geo."""
    country, lon, lat = {
        "New York": ("United States", -73.98, 40.75),
        "London": ("United Kingdom", -0.12, 51.5),
        "Paris": ("France", 2.33, 48.87),
        "Toronto": ("Canada", -79.42, 43.7),
        "Tokyo": ("Japan", 139.75, 35.69),
        "": ("", None, None),
    }[place]
    return (
        {"id": NAMES.index(name), "name": name, "floor": FLOOR[name]}
        | {"rec": rec, "pay": pay, "open": 0, "city": 1, "tp": tp, "tr": tr}
        | {"country": country, "place": place, "lon": lon, "lat": lat}
        | more
    )


def deal(g, by, to, usd, day, source, src, **more):
    """A row of "list"."""
    return (
        {"g": g, "by": by, "pf": FLOOR[by], "to": to, "f": FLOOR[to]}
        | {"p": NAMES.index(by) if by in NAMES else -1}
        | {"r": NAMES.index(to) if to in NAMES else -1}
        | {"usd": usd, "day": day, "from": source, "src": src}
        | {"via": "SEC filing" if "sec.gov" in src else "Deal list"}
        | {"who": by, "n": 1, "q": "", "ks": [], "y": 0}
        | more
    )


def ranks(*rows):
    """Rows of a ranking: a name, its dollars, and what else the row holds."""
    return [
        {"name": name, "i": NAMES.index(name), "f": FLOOR[name], "usd": usd, **more}
        for name, usd, more in rows
    ]


def place(name, rec, pay, tp, tr, n, **more):
    """A row of "floors" or "countries"."""
    row = {"id": name, "name": name, "rec": rec, "pay": pay, "tp": tp, "tr": tr, "n": n}
    return row | more


def link(payer, receiver, usd, who=None):
    p, r = NAMES.index(payer), NAMES.index(receiver)
    return {"p": p, "r": r, "usd": usd, "who": who or payer}


def news(day, title, amount, filing):
    stated = amount != "No amount stated"
    row = {"day": day, "title": title, "amount": amount, "stated": stated}
    return row | {"src": index_of(filing)}


def page_of_the_world() -> dict:
    ledger, tracker, filing = "ledger", "tracker", "filing"
    return {
        "asof": "2026-12-16",
        # Only the investments and orders (spec 019)
        "deals": 8,
        "total": 234.7,
        "floors": [
            place(
                "Models & software",
                60,
                171.2,
                ["Bank and others", 50],
                ["Cloud One", 100],
                2,
                id="models",
            ),
            place(
                "Cloud & computing",
                131.5,
                10,
                ["Lab A", 100],
                ["Lab B", 10],
                2,
                id="cloud",
            ),
            place(
                "Data centres",
                41.2,
                0,
                ["Lab A and Bank", 40],
                None,
                1,
                id="data-centres",
            ),
            place("Money", 0, 51.5, None, ["Lab A", 50], 1, id="money"),
            place("Chips & hardware", 2, 0, ["Grey", 2], None, 1, id="chips"),
            place("Power & land", 0, 0, None, None, 0, id="power"),
        ],
        "countries": [
            place("United States", 153.5, 142, ["Lab A", 100], ["Cloud One", 100], 4),
            place("Japan", 0, 51.5, None, ["Lab A", 50], 1),
            place("Canada", 41.2, 0, ["Lab A and Bank", 40], None, 1),
            place("United Kingdom", 10, 31.2, ["Cloud Two", 10], ["Cloud Two", 30], 1),
            place("France", 30, 10, ["Lab B", 30], ["Lab B", 10], 1),
        ],
        "abroad": [["Japan", 51.5]],
        "noseat": 0,
        "companies": [
            company(
                "Lab A",
                50,
                140,
                ["Bank and others", 50],
                ["Cloud One", 100],
                "New York",
                open=60,
            ),
            company("Lab B", 10, 31.2, ["Cloud Two", 10], ["Cloud Two", 30], "London"),
            company("Cloud One", 101.5, 0, ["Lab A", 100], None, "New York"),
            company("Cloud Two", 30, 10, ["Lab B", 30], ["Lab B", 10], "Paris"),
            company("Hall", 41.2, 0, ["Lab A and Bank", 40], None, "Toronto"),
            company("Bank", 0, 51.5, None, ["Lab A", 50], "Tokyo"),
            company("Chipco", 2, 0, ["Grey", 2], None, "New York"),
            company("Grey", 0, 2, None, ["Chipco", 2], "New York", city=0),
        ],
        "links": [
            link("Lab A", "Cloud One", 100),
            link("Bank", "Lab A", 50, "Bank and others"),
            link("Lab A", "Hall", 40, "Lab A and Bank"),
            link("Lab B", "Cloud Two", 30),
            link("Cloud Two", "Lab B", 10),
            link("Grey", "Chipco", 2),
            link("Bank", "Cloud One", 1.5),
            link("Lab B", "Hall", 1.2),
        ],
        "land": {
            "_": [[0, 0, 9]],
            "United States": [[17, 50, 1]],
            "Japan": [[19, 159, 1]],
            "Canada": [[15, 50, 1]],
            "United Kingdom": [[11, 89, 1]],
            "France": [[13, 91, 1]],
        },
        "list": [
            deal(
                "ord",
                "Lab A",
                "Cloud One",
                100,
                "2025-03-10",
                ledger,
                PROSPECTUS,
                q="at least",
            ),
            deal(
                "inv",
                "Bank",
                "Lab A",
                50,
                "2026-02-02",
                tracker,
                TRACKER_PAGE,
                n=3,
                ks=[5, 2],
                who="Bank, Cloud One (co-leads), Fund, $3 bn from retail investors",
            ),
            deal(
                "ord",
                "Lab A",
                "Hall",
                40,
                "2026-08-04",
                ledger,
                LEDGER_PAGE,
                n=2,
                who="Lab A, Bank",
            ),
            deal("ord", "Lab B", "Cloud Two", 30, "2026-09-01", ledger, LEDGER_PAGE),
            deal("guarantee", "Chipco", "Lab A", 20, "2026-08-17", ledger, LEDGER_PAGE),
            deal(
                "inv",
                "Cloud Two",
                "Lab B",
                10,
                "2026-04-20",
                ledger,
                LEDGER_PAGE,
                q="up to",
                ks=[3],
            ),
            deal(
                "lease",
                "Fund",
                "Cloud One",
                5,
                "2026-12-04",
                filing,
                index_of("lease"),
                q="up to",
            ),
            deal("ord", "Grey", "Chipco", 2, "2026-12-01", filing, index_of("1")),
            deal(
                "inv",
                "Bank",
                "Cloud One",
                1.5,
                "2026-12-07",
                filing,
                index_of("5"),
                ks=[5],
                who="Bank (agent for the lenders)",
            ),
            deal("ord", "Lab B", "Hall", 1.2, "2026-12-08", filing, index_of("8")),
            deal(
                "unstated", "Chipco", "Grey", 0.5, "2026-12-05", filing, index_of("3")
            ),
            deal(
                "takeover",
                "Cloud One",
                "Tiny",
                0.3,
                "2026-12-06",
                filing,
                index_of("4"),
            ),
        ],
        "new": {
            "since": "2026-07",
            "now": "2026-12",
            "in": ranks(("Hall", 41.2, {"day": "2026-08-04"})),
            "out": [
                {"name": "Cloud Two", "f": "cloud", "usd": 30}
                | {"day": "2026-09-01", "seen": "2026-04-20"},
                {"name": "Chipco", "f": "chips", "usd": 2}
                | {"day": "2026-12-01", "seen": ""},
            ],
        },
        "run": {"at": "2026-12-16 18:13", "read": 2, "new": 0, "last": "2026-12-15"},
        "news": [
            news("2026-12-15", "Grey and a party not named", "No amount stated", "7"),
            news("2026-12-14", "Lab B pays Cloud One", "5 million EUR", "6"),
            news("2026-12-14", "Lab A pays Hall", "50 MW", "9"),
            news("2026-12-08", "Lab B pays Hall", "$1.2 billion", "8"),
            news("2026-12-07", "Bank pays Cloud One", "$1.5 billion", "5"),
            news("2026-12-06", "Cloud One pays Tiny", "$300 million", "4"),
            news("2026-12-05", "Chipco pays Grey", "$500 million", "3"),
            news("2026-12-04", "Fund pays Cloud One", "Up to $5 billion", "lease"),
            news("2026-12-01", "Grey pays Chipco", "$2 billion", "1"),
        ],
        "sources": copy.deepcopy(check_story.SOURCES),
        "rank": {
            "inv": ranks(("Lab A", 50, {}), ("Lab B", 10, {}), ("Cloud One", 1.5, {})),
            "ord": ranks(
                ("Cloud One", 100, {}),
                ("Hall", 41.2, {}),
                ("Cloud Two", 30, {}),
                ("Chipco", 2, {}),
            ),
            "pay": ranks(("Lab A", 140, {}), ("Lab B", 31.2, {}), ("Grey", 2, {})),
            "fund": ranks(
                ("Lab A", 50, {}),
                ("Lab B", 10, {}),
                ("Cloud One", 100, {"lab": 0}),
                ("Cloud Two", 30, {"lab": 1}),
            ),
            "dep": ranks(
                ("Cloud One", 100, {"lost": {"Lab A": 100}}),
                ("Hall", 41.2, {"lost": {"Lab A": 40, "Lab B": 1.2}}),
                ("Cloud Two", 30, {"lost": {"Lab B": 30}}),
            ),
        },
        "sum": {"inv": 61.5, "ord": 173.2, "off": 25.8},
        "labs": ["Lab A", "Lab B"],
        "said": {
            "inv": {"names": ["Lab A", "Lab B"], "share": 98},
            "ord": {"names": ["Cloud One", "Hall"], "share": 82},
            "pay": {"names": ["Lab A", "Lab B"], "share": 99},
            "new": {"payer": "Lab A", "most": 1, "count": 1},
            "fund": {
                "lab": "Lab A",
                "names": ["Cloud One"],
                "orders": 100,
                "rounds": 50,
            }
            | {"upto": False, "together": 50, "others": ["Bank"]}
            | {"more": True},
            "city": {"companies": 7, "share": 99},
            "world": {"country": "United States", "share": 65, "seats": 8},
            "from": {"ledger": 180, "tracker": 50, "filing": 4.7},
        },
        "proof": {"read": 3, "flagged": 2, "first": "2026-12-01", "last": "2026-12-15"}
        | {"days": [["2026-12-01", 1, 1], ["2026-12-07", 1, 1], ["2026-12-15", 1, 0]]}
        | {"person": {"rows": 19, "first": 4, "final": 17}}
        | {"lists": {"agree": 11, "checked": 15}},
        "licence": dict(check_story.LICENCE),
    }


def html_of(data) -> str:
    block = json.dumps(data, ensure_ascii=False, default=float).replace("<", "\\u003c")
    opening = '<script type="application/json" id="story-data">'
    return f"<!DOCTYPE html><html><body>{opening}{block}</script></body></html>"


def failed(html: str, store) -> dict[str, str]:
    """The lines that fail, with what they say."""
    results = check_story.story_results(html, store)
    return {
        name.removeprefix("018-8 "): detail for name, (ok, detail) in results if not ok
    }


def changed(data: dict, path: str, value) -> dict:
    """A copy of the data with one value changed: "sum.inv", "list.0.usd"."""
    data = copy.deepcopy(data)
    *parts, last = [int(p) if p.isdigit() else p for p in path.split(".")]
    inside = data
    for part in parts:
        inside = inside[part]
    inside[last] = value
    return data


# The small world


def test_every_line_is_ok_for_a_page_that_says_what_the_tables_say(store):
    results = check_story.story_results(html_of(page_of_the_world()), store)

    assert [(name, detail) for name, (ok, detail) in results if not ok] == []
    assert len(results) == len(check_story.LINES)
    assert all(name.startswith(("018-8 ", "019-9 ")) for name, _ in results)


# One value changed: the one line that fails, and what it has to say
CHANGES = [
    (
        "total",
        235.7,
        "the deals and the total",
        "total: the page says 235.7, counted 234.7",
    ),
    (
        "list.0.usd",
        101,
        "the deals and the total",
        "Lab A pays Cloud One, 2025-03-10, ledger, usd",
    ),
    ("sum.inv", 60, "the three groups", "sum.inv: the page says 60, counted 61.5"),
    (
        "list.4.g",
        "inv",
        "the three groups",
        "g: the page says 'inv', counted 'guarantee'",
    ),
    ("list.10.g", "ord", "the three groups", "the page says 'ord', counted 'unstated'"),
    ("list.1.who", "Bank, Cloud One (co-leads)", "who pays in each deal", "Fund"),
    ("list.2.who", "Bank, Lab A", "who pays in each deal", "counted 'Lab A, Bank'"),
    ("list.2.who", "lab a, bank", "who pays in each deal", "counted 'Lab A, Bank'"),
    ("list.8.who", "Bank", "who pays in each deal", "Bank (agent for the lenders)"),
    (
        "list.0.q",
        "",
        "who pays in each deal",
        "q: the page says '', counted 'at least'",
    ),
    ("list.9.pf", "cloud", "who pays in each deal", "Lab B, pf: the page says 'cloud'"),
    (
        "list.3.src",
        TRACKER_PAGE,
        "every deal links to a filing or to its list",
        LEDGER_PAGE,
    ),
    (
        "list.7.src",
        index_of("3"),
        "every deal links to a filing or to its list",
        index_of("1"),
    ),
    (
        "rank.inv.1.usd",
        11,
        "the ranking of investments",
        "rank.inv, Lab B, usd: the page says 11, counted 10",
    ),
    (
        "rank.ord.2.name",
        "Bank",
        "the ranking of orders",
        "rank.ord: Bank does not belong there",
    ),
    # The last of six digits: a thousand dollars
    (
        "rank.pay.2.usd",
        2.000001,
        "the ranking of payers",
        "rank.pay, Grey, usd: the page says 2.000001, counted 2",
    ),
    ("sum.off", 25.800001, "the three groups", "sum.off: the page says 25.800001"),
    (
        "rank.pay.0.i",
        3,
        "the ranking of payers",
        "rank.pay, Lab A, i: the page says 3, counted 0",
    ),
    ("labs", ["Lab B", "Lab A"], "the ranking of payers", "labs"),
    (
        "new.in.0.day",
        "2026-08-05",
        "the newcomers and those not shown",
        "new.in, Hall, day: the page says '2026-08-05', counted '2026-08-04'",
    ),
    (
        "new.out.0.seen",
        "",
        "the newcomers and those not shown",
        "new.out, Cloud Two, seen: the page says '', counted '2026-04-20'",
    ),
    ("new.since", "2026-06", "the newcomers and those not shown", "new.since"),
    (
        "rank.fund.2.usd",
        90,
        "the rounds and orders of chapter 5",
        "rank.fund, Cloud One, orders from Lab A, usd: the page says 90, counted 100",
    ),
    (
        "rank.fund.0.usd",
        70,
        "the rounds and orders of chapter 5",
        "rank.fund, Lab A, its rounds, usd: the page says 70, counted 50",
    ),
    (
        "rank.dep.1.lost",
        {"Lab A": 41.2},
        "what is left in chapter 6",
        "Hall, lost without Lab B: the page says None, counted 1.2",
    ),
    (
        "said.pay.share",
        98,
        "the numbers inside the sentences",
        "said.pay.share: the page says 98, counted 98.8",
    ),
    (
        "said.new.payer",
        "Lab B",
        "the numbers inside the sentences",
        "said.new.payer: the page says 'Lab B', counted 'Lab A'",
    ),
    ("said.fund.upto", True, "the numbers inside the sentences", "said.fund.upto"),
    ("said.fund.more", False, "the numbers inside the sentences", "said.fund.more"),
    (
        "said.world.seats",
        9,
        "the numbers inside the sentences",
        "said.world.seats: the page says 9, counted 8",
    ),
    (
        "companies.0.open",
        0,
        "the companies",
        "companies, Lab A, open: the page says 0, counted 60",
    ),
    (
        "companies.4.tp",
        ["Lab A", 40],
        "the companies",
        "companies, Hall, tp: the page says 'Lab A', counted 'Lab A and Bank'",
    ),
    ("companies.1.lat", 51, "the companies", "companies, Lab B, lat"),
    (
        "floors.1.rec",
        132,
        "the layers and the countries",
        "floors, Cloud & computing, rec: the page says 132, counted 131.5",
    ),
    ("countries.0.n", 5, "the layers and the countries", "countries, United States, n"),
    (
        "abroad.0.1",
        50,
        "the money from abroad",
        "abroad, Japan: the page says 50, counted 51.5",
    ),
    (
        "links.2.who",
        "Lab A",
        "the links between the companies",
        "links, Lab A pays Hall, who",
    ),
    (
        "said.from.tracker",
        49,
        "the sources and their shares",
        "said.from.tracker: the page says 49, counted 50",
    ),
    ("licence.url", "https://example.com/", "the sources and their shares", "licence"),
    ("run.at", "2026-12-16 18:04", "the last run", "run.at"),
    (
        "run.last",
        "2026-12-16",
        "the last run",
        "run.last: the page says '2026-12-16', counted '2026-12-15'",
    ),
    ("news.7.amount", "$5 billion", "the newest deals", "counted 'Up to $5 billion'"),
    ("news.1.stated", False, "the newest deals", "stated: the page says False"),
]


@pytest.mark.parametrize(("path", "value", "line", "words"), CHANGES)
def test_one_changed_value_fails_its_own_line(store, path, value, line, words):
    data = changed(page_of_the_world(), path, value)

    problems = failed(html_of(data), store)

    assert list(problems) == [line]
    assert words in problems[line]


def test_no_value_of_the_page_can_change_without_a_failed_line(store, monkeypatch):
    """Every value of the block, one after the other. Only the squares of the
    land are a drawing and may change."""
    data = page_of_the_world()
    tables = check_story.read_tables(store)
    monkeypatch.setattr(check_story, "read_tables", lambda store: tables)

    def paths(inside, path=""):
        rows = inside.items() if isinstance(inside, dict) else enumerate(inside)
        for key, value in rows:
            if isinstance(value, dict | list) and value:
                yield from paths(value, f"{path}{key}.")
            else:
                yield f"{path}{key}", value

    def another(value):
        if isinstance(value, bool) or value is None:
            return not value
        if isinstance(value, int | float):
            return value + 1
        return "another text"

    unseen = [
        path
        for path, value in paths({k: v for k, v in data.items() if k != "land"})
        if not failed(html_of(changed(data, path, another(value))), store)
    ]

    assert unseen == []


def test_a_deal_that_is_missing_or_moved_or_there_twice_is_named(store):
    data = page_of_the_world()
    missing, twice = copy.deepcopy(data), copy.deepcopy(data)
    del missing["list"][3]
    twice["list"].append(twice["list"][-1])
    other_day = changed(data, "list.3.day", "2026-09-02")

    line = "the deals and the total"
    deal_text = "Lab B pays Cloud Two, 2026-09-01, ledger: 30 bn is missing"
    assert deal_text in failed(html_of(missing), store)[line]
    assert deal_text in failed(html_of(other_day), store)[line]
    assert (
        "2026-09-02, ledger: 30 bn is not in" in failed(html_of(other_day), store)[line]
    )
    assert "Cloud One pays Tiny" in failed(html_of(twice), store)[line]


def test_a_tower_that_is_missing_or_too_many_fails_the_city(store):
    data = page_of_the_world()

    without = failed(html_of(changed(data, "companies.6.city", 0)), store)
    with_grey = failed(html_of(changed(data, "companies.7.city", 1)), store)

    line = "the towers of the city"
    assert "companies, city, Chips & hardware: Chipco is missing" in without[line]
    assert "companies, city: Grey does not belong there" in with_grey[line]


def in_another_order(data: dict, *order: str) -> dict:
    """The page with its companies in this order, and every position with them."""
    data = copy.deepcopy(data)
    old = [company["name"] for company in data["companies"]]
    place = {old.index(name): new for new, name in enumerate(order)} | {-1: -1}
    data["companies"] = [
        data["companies"][old.index(name)] | {"id": new}
        for new, name in enumerate(order)
    ]
    for row in data["links"] + data["list"]:
        row["p"], row["r"] = place[row["p"]], place[row["r"]]
        row["ks"] = [place[position] for position in row.get("ks", [])]
    for link in data["links"]:
        del link["ks"]
    for row in sum(data["rank"].values(), data["new"]["in"]):
        row["i"] = place[row["i"]]
        if "lab" in row:
            row["lab"] = place[row["lab"]]
    return data


def test_the_city_stands_layer_by_layer_with_the_most_received_first(store):
    """The script gives each tower its place by its place in "companies"."""
    data = page_of_the_world()
    lab_a, lab_b, *others, bank, chipco, grey = NAMES

    def problem(*order: str) -> str:
        found = failed(html_of(in_another_order(data, *order)), store)
        assert list(found) in ([], ["the towers of the city"])
        return found.get("the towers of the city", "")

    assert problem(*NAMES) == ""
    assert "Models & software: the largest does not come first" in problem(
        lab_b, lab_a, *others, bank, chipco, grey
    )
    text = "the city does not come first, layer by layer"
    assert text in problem(chipco, lab_a, lab_b, *others, bank, grey)
    assert text in problem(lab_a, lab_b, *others, bank, grey, chipco)


def test_companies_with_the_same_dollars_may_stand_in_any_order(store):
    data = page_of_the_world()
    # Canada and the United Kingdom have 41.2 billion each, and two deals of
    # one day state no dollars
    data["countries"][2:4] = reversed(data["countries"][2:4])
    data["news"][1:3] = reversed(data["news"][1:3])

    assert failed(html_of(data), store) == {}


def test_a_ranking_that_is_not_in_order_fails(store):
    data = page_of_the_world()
    data["rank"]["ord"][1:3] = reversed(data["rank"]["ord"][1:3])
    data["list"].reverse()

    problems = failed(html_of(data), store)

    assert list(problems) == ["the deals and the total", "the ranking of orders"]
    assert (
        "rank.ord: the largest does not come first" in problems["the ranking of orders"]
    )


def test_a_month_without_a_newcomer_passes(store):
    """The run of a year later: nobody was first seen in the last six months."""
    runs = [{"run": "answer-20280203T000000Z", "filings": "2028-02-02"}]
    store.replace({"answer_runs": runs})
    data = page_of_the_world()
    data["asof"], data["run"]["at"] = "2028-02-03", "2028-02-03 00:00"
    data["new"] = {"since": "2027-09", "now": "2028-02", "in": [], "out": []}
    data["said"]["new"] = {"payer": "", "most": 0, "count": 0}

    assert failed(html_of(data), store) == {}


def test_a_kind_without_a_group_is_named(store):
    rows = store.rows("earlier_deals")
    for row in rows:
        if row["deal"] == "a-hall":
            row["kind"] = "build_contract"
    store.replace({"earlier_deals": rows})

    problems = failed(html_of(page_of_the_world()), store)

    text = "the kind 'build contract' of the deal a-hall has no group"
    assert text in problems["the three groups"]


def test_a_deal_of_0_dollars_puts_no_company_on_the_map(store):
    """Idle has a layer and a head office, and its only deal, a takeover, states
    0 dollars. It stands in the list of the deals and nowhere else."""
    world, idle = tables_of_the_world(), {"key": "name-Idle"}
    filing = {"accession": "0000000001-26-000099", "day": "2026-12-03"}
    number = {"deal": filing["accession"]}
    world["companies"].append(idle | {"name": "Idle", "shown": "Idle"})
    world["company_floors"].append(idle | {"floor": "chips"})
    world["company_seats"].append(idle | NEW_YORK)
    world["filings"].append(filing | {"cik": 77})
    world["deals"].append(
        number | {"companies": "Grey and Idle", "first_day": "2026-12-03"}
    )
    world["deal_filings"].append(
        number | filing | {"filer": "name-Grey", "other_party": "name-Idle"}
    )
    like = next(r for r in world["fields"] if r["kind"] == "purchase")
    world["fields"].append(
        like | {"accession": filing["accession"], "other_party": "Idle", "amount": "0"}
    )
    store.replace(world)
    data = page_of_the_world()
    # A takeover is not ranked, so the number of deals stays the same
    index = "77/000000000126000099/0000000001-26-000099-index.htm"
    data["list"].append(
        data["list"][7]
        | {"g": "takeover", "to": "Idle", "r": -1, "usd": 0, "day": "2026-12-03"}
        | {"src": f"https://www.sec.gov/Archives/edgar/data/{index}"}
    )
    # Among the newest deals it stands before the one of 2026-12-01
    data["news"].insert(
        -1,
        {"day": "2026-12-03", "title": "Grey pays Idle", "amount": "$0"}
        | {"stated": True}
        | {"src": f"https://www.sec.gov/Archives/edgar/data/{index}"},
    )

    assert failed(html_of(data), store) == {}


def test_the_page_tells_of_every_run_that_published_it(store):
    """A run that waits for the model has passed its checks, like the others of
    daily.files.PASSED, and the page is built by it."""
    waiting = {"run": "daily-20261217T072301Z", "outcome": "waiting"}
    runs = tables_of_the_world()["daily_runs"]
    store.replace({"daily_runs": [*runs, waiting | {"fetched": 410, "new_deals": 3}]})
    data = page_of_the_world()

    assert (
        "run.read: the page says 2, counted 410"
        in (failed(html_of(data), store)["the last run"])
    )
    data["run"] = {
        "at": "2026-12-17 07:23",
        "read": 410,
        "new": 3,
        "last": "2026-12-17",
    }
    assert failed(html_of(data), store) == {}


def test_a_backlog_of_the_ledger_is_not_ranked(store, tmp_path, monkeypatch):
    """When the ledger marks the order to Hall as a backlog, it is not ranked,
    and a page that ranks it fails (spec 019)."""
    ledger = tmp_path / "backlogs.csv"
    ledger.write_text(
        "id,value_qualifier,value_basis\na-cloud-one,at_least,\na-hall,,total_backlog\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(check_story, "LEDGER_PATH", ledger)

    problems = failed(html_of(page_of_the_world()), store)

    assert "the page says 'ord', counted 'backlog'" in problems["the three groups"]
    assert (
        "total: the page says 234.7, counted 194.7"
        in problems["the deals and the total"]
    )


def test_a_round_that_names_more_payers_than_the_sentence_says_so(store):
    """Stranger is a payer of the round and no company of the page, like Fund,
    which pays only in a lease that is not ranked."""
    tables = tables_of_the_world()
    longer = ROUND.replace("Fund,", "Fund, Stranger,")
    for row in tables["earlier_deals"]:
        row["financiers"] = row["financiers"].replace(ROUND, longer)
    for row in tables["earlier_names"]:
        if row["value"] == ROUND:
            row.update(value=longer, names="Bank; Cloud One; Fund; Stranger")
    store.replace(tables)
    data = page_of_the_world()
    row = data["list"][1]
    row["n"], row["who"] = 4, row["who"].replace("Fund,", "Fund, Stranger,")

    line = "the numbers inside the sentences"
    text = "said.fund.more: the page says False, counted True"
    assert text in failed(html_of(changed(data, "said.fund.more", False)), store)[line]
    assert failed(html_of(data), store) == {}


def test_a_map_without_a_company_is_counted_and_not_broken(store):
    store.replace({"company_seats": []})

    problems = failed(html_of(page_of_the_world()), store)

    words = problems["the numbers inside the sentences"]
    assert "said.world.country: the page says 'United States', counted ''" in words
    assert "said.world.seats: the page says 8, counted 0" in words


def test_a_broken_block_is_a_failed_line_and_no_exception(store):
    data = page_of_the_world()
    page = html_of(data)
    broken = {
        "<html></html>": "0 blocks",
        page + page: "2 blocks",
        page.replace("{", "", 1): "no data",
    }
    for html, words in broken.items():
        problems = failed(html, store)
        assert list(problems) == ["the data of the start page"]
        assert words in problems["the data of the start page"]

    assert "the data of the start page" in failed(html_of([data]), store)
    for value in (None, "100", [], {}, True):
        problems = failed(html_of(changed(data, "list.0.usd", value)), store)
        assert "the deals and the total" in problems
        problems = failed(html_of(changed(data, "said", value)), store)
        assert "the numbers inside the sentences" in problems


def test_every_part_and_every_row_has_the_keys_that_are_counted(store, monkeypatch):
    """One key more, and one key less, in each part of the block in turn."""
    tables = check_story.read_tables(store)
    monkeypatch.setattr(check_story, "read_tables", lambda store: tables)
    data, line = page_of_the_world(), "the data of the start page"
    for path, keys in check_story.KEYS.items():
        more, less = copy.deepcopy(data), copy.deepcopy(data)
        for page in (more, less):
            part = page
            for key in path.split(".") if path else ():
                part = part[key]
            # The last row: one without a check of its own would go unnoticed
            part = part[-1] if isinstance(part, list) else part
            if page is more:
                part["record"] = 12
            else:
                del part[keys.split()[-1].removesuffix("?")]
        where = path or "the block"
        found = failed(html_of(more), store)
        assert found[line].endswith(f"{where}: nothing counts record"), path
        if not keys.endswith("?"):
            text = f"{where}: {keys.split()[-1]} is missing"
            assert text in failed(html_of(less), store)[line]


def test_a_position_that_is_no_position_fails(store):
    # true is 1 to Python, but no position to the script
    for value in (99, -1, None, "1", True):
        data = changed(page_of_the_world(), "rank.fund.3.lab", value)
        assert "the rounds and orders of chapter 5" in failed(html_of(data), store)
        data = changed(page_of_the_world(), "list.3.p", value)
        assert "who pays in each deal" in failed(html_of(data), store)


# The rules one by one


def tables_with(
    final: list[dict], read_at: str = "2026-12-16 18:13"
) -> check_story.Tables:
    """Tables that hold nothing but these final deals."""
    ranked = [deal for deal in final if deal.get("group") in ("inv", "ord")]
    return check_story.Tables({}, final, final, ranked, [], read_at)


def test_the_six_months_run_across_the_turn_of_the_year():
    assert tables_with([], "2026-12-16 18:13").since() == "2026-07"
    assert tables_with([], "2027-05-01 07:23").since() == "2026-12"
    assert tables_with([], "2027-06-30 07:23").since() == "2027-01"


def test_the_payers_of_a_list_are_its_names_without_brackets_and_amounts():
    names = check_story.payers_in

    assert names("PIMCO (~$10B of ~$14B bonds); $2B equity from Related Digital") == [
        "PIMCO",
        "Related Digital",
    ]
    assert names("At-the-market program via BofA, Citi") == ["BofA", "Citi"]
    assert names("BofA, HSBC, and others (underwriters)") == ["BofA", "HSBC"]
    assert names("SoftBank (co-lead); D.E. Shaw, $3B retail") == [
        "SoftBank",
        "D.E. Shaw",
    ]


def test_an_amount_is_written_as_the_report_writes_it():
    def text(amount, unit="USD", up_to=False):
        amount = None if amount is None else Decimal(amount)
        usd = amount if unit == "USD" else None
        row = {"amount": amount, "unit": unit, "usd": usd, "up_to": up_to}
        return check_story.amount_text(row)

    assert text("15700000000", up_to=True) == "Up to $15.7 billion"
    assert text("42000000000") == "$42 billion"
    assert text("1555310000") == "$1.56 billion"
    assert text("2500000") == "$2.5 million"
    assert text("125000") == "$125,000"
    assert text("50", unit="MW") == "50 MW"
    assert text(None) == "No amount stated"


def test_the_payers_of_a_list_are_written_as_the_page_writes_them():
    written = check_story.text_of_payers

    assert written(ROUND) == (
        "Bank, Cloud One (co-leads), Fund, $3 bn from retail investors"
    )
    assert written("BofA, HSBC, and others (underwriters)") == (
        "BofA, HSBC and others (underwriters)"
    )
    assert written("At-the-market program via BofA, Citi") == (
        "BofA, Citi (underwriters)"
    )


def test_a_number_is_compared_at_the_digits_the_page_shows():
    def same(on_page, counted, digits):
        return check_story.compare("key", on_page, Decimal(counted), digits) == []

    assert same(Decimal("0.675"), "0.67493", 3)
    assert not same(Decimal("0.675"), "0.674", 3)
    # A thousand dollars are the last digit of six
    assert same(Decimal("0.000125"), "0.0001254", 6)
    assert not same(Decimal("0.000126"), "0.000125", 6)
    # More digits than the page may show, and no number
    assert not same(Decimal("84.4"), "84.4", 0)
    assert not same(True, "1", 0)
    assert same(84, "84.499", 0)
    assert not same(85, "84.499", 0)
    assert check_story.percent(Decimal(0), Decimal(0)) == 0


def test_a_ranking_may_leave_out_only_a_smaller_company():
    sums = {
        name: Decimal(usd) for name, usd in [("A", 9), ("B", 5), ("C", 5), ("D", 1)]
    }

    def problems(*names, at_most=2):
        return check_story.ranking_problems("rank", list(names), sums, at_most)

    # B and C are equal: either one may stand there
    assert problems("A", "B") == problems("A", "C") == []
    assert problems("A", "D") == ["rank: D does not belong there", "rank: B is missing"]
    assert problems("A", "B", "C") == ["rank: C does not belong there"]
    assert problems("A", "B", "B", at_most=3) == [
        "rank: B does not belong there",
        "rank: C is missing",
    ]
    assert problems("A", "C", "B", at_most=None) == ["rank: D is missing"]
    assert problems("B", "A") == ["rank: the largest does not come first"]


def test_two_deals_of_one_day_are_told_apart_by_their_links():
    """Same companies, same day, and dollars that the page writes alike."""
    both = {"payer": "Lab A", "receiver": "Hall", "day": "2026-12-14"}
    both |= {"source": "filing", "group": "ord", "who": {"Lab A"}, "limit": ""}
    first = both | {"usd": Decimal("0.0590004"), "links": ["first", "later"]}
    second = both | {"usd": Decimal("0.059"), "links": ["second"]}
    row = {"by": "Lab A", "to": "Hall", "day": "2026-12-14", "from": "filing"}
    row |= {"g": "ord", "who": "Lab A", "q": "", "usd": Decimal("0.059")}
    for links in (["first", "second"], ["second", "first"], ["second", "later"]):
        rows = [row | {"src": link} for link in links]

        pairs, problems = check_story.matched(
            {"list": rows}, tables_with([first, second])
        )

        assert problems == []
        assert all(on_page["src"] in deal["links"] for _, on_page, deal in pairs)


def test_a_company_backs_one_of_the_two_payers_and_neither_is_a_backer():
    def deal(group, payer, receiver, usd):
        names = {payer, receiver}
        deal = {"group": group, "payer": payer, "receiver": receiver, "named": names}
        return deal | {"usd": Decimal(usd)}

    rounds = [deal("inv", name, lab, 5) for name in "CDEF" for lab in ("A", "B")]
    rounds += [deal("inv", "A", "B", 1), deal("inv", "G", "A", 1)]
    orders = {"AC": 3, "BC": 4, "AD": 4, "BD": 3, "AE": 2, "BE": 2, "BA": 9}
    # F gets too little from B, and G is in no round of B
    orders |= {"AF": 1, "BF": "0.9", "AG": 1, "BG": 8}
    found = check_story.backers(
        ["A", "B"],
        tables_with(rounds + [deal("ord", *pair, usd) for pair, usd in orders.items()]),
    )

    assert found == {"A": {"D": 4, "E": 2, "F": 1, "G": 1}, "B": {"C": 4}}
    assert check_story.backers([], tables_with([])) == {}


# The committed page, against the copy of the tables. Both change every day


@pytest.fixture(scope="module")
def committed() -> dict:
    if not START_PAGE.exists():
        pytest.skip("page/site/index.html is not built yet")
    html = START_PAGE.read_text(encoding="utf-8")
    assert failed(html, COPY) == {}
    return check_story.read_block(html)


def test_the_committed_start_page_says_what_the_tables_say(committed):
    # The deals of the total are the investments and orders (spec 019)
    ranked = [row for row in committed["list"] if row["g"] in ("inv", "ord")]
    assert committed["deals"] == len(ranked)


def test_the_check_sees_a_change_in_the_committed_page(committed):
    first = committed["list"][0]
    changes = [
        ("total", committed["total"] + 1, "the deals and the total"),
        ("list", committed["list"][1:], "the deals and the total"),
        ("list.0.g", "another group", "the three groups"),
        ("sum.ord", committed["sum"]["ord"] + 1, "the three groups"),
        (
            "list.0.src",
            first["src"] + "x",
            "every deal links to a filing or to its list",
        ),
        ("rank.pay.0.name", "Nobody", "the ranking of payers"),
        (
            "said.ord.share",
            committed["said"]["ord"]["share"] - 2,
            "the numbers inside the sentences",
        ),
        ("run.read", committed["run"]["read"] + 1, "the last run"),
    ]
    for path, value, line in changes:
        problems = failed(html_of(changed(committed, path, value)), COPY)
        assert line in problems, path


def test_names_that_are_no_list_fail():
    """The script walks through a list of names, or the object of "lost"; a
    comparison of names alone would let an object or a text pass."""
    for wrong in ({}, "", {"Nvidia": 1}):
        assert check_story.of_type("ks", wrong, list)
    assert check_story.of_type("lost", [], dict)
    assert check_story.of_type("ks", [], list) == []
