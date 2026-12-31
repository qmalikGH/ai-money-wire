"""Tests of the deals and companies as the start page reads them: page/details.py,
page/common.py and page/stack.py, and of the line about the seats in
page/check.py.

They came over from the tests of the report of 2026-12-14, which was removed
(spec 024, part B). What the data must hold is counted here from the copy of
the tables in data/, not with the code that reads it for the page.
"""

from decimal import Decimal

import pytest
from test_extraction import COPY

from database.store import FolderStore
from deals.floors import FLOORS, NOT_PLACED
from page import build, check, common, details, places, stack
from page.map import earlier_facts


def fact(
    deal="1",
    status="definitive",
    payer="a",
    receiver="b",
    amount="5",
    unit="USD",
    usd="5",
):
    return {
        "deal": deal,
        "status": status,
        "payer": payer,
        "receiver": receiver,
        "amount": Decimal(amount) if amount is not None else None,
        "unit": unit,
        "usd": Decimal(usd) if usd is not None else None,
    }


@pytest.fixture(scope="module")
def report() -> details.Details:
    data = build.page_data(COPY)
    return details.Details(COPY, data["facts"] + earlier_facts(COPY), data["groups"])


def test_a_deal_counts_in_the_sums_only_when_final_with_both_sides_and_dollars():
    assert common.counts_in_sums(fact())
    assert common.counts_in_sums(fact(status="change to an earlier agreement"))
    assert not common.counts_in_sums(fact(status="planned"))
    assert not common.counts_in_sums(fact(status="not binding"))
    assert not common.counts_in_sums(fact(payer=None, receiver=None))
    assert not common.counts_in_sums(fact(amount=None, unit="", usd=None))
    # Another currency counts once it has its dollars (spec 025)
    assert not common.counts_in_sums(fact(unit="EUR", usd=None))
    assert common.counts_in_sums(fact(unit="EUR", usd="6"))


def test_a_line_of_latitude_crosses_a_ring_in_pairs():
    square = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
    assert common.crossings(square, 5.0) == [0.0, 10.0]
    assert common.crossings(square, 20.0) == []


def test_the_amount_reads_as_people_say_it():
    amount = {"amount": Decimal(51300000000), "unit": "USD", "stated": "up to"}
    assert details.big_amount(amount) == "Up to $51.3 billion"
    assert details.big_amount({"amount": None}) == "No amount stated"


def test_a_company_without_a_floor_stands_on_not_placed_yet():
    floors = stack.floor_list(["cik-1", "cik-2"], {"cik-1": "money"})
    assert floors[-1] == (stack.UNPLACED, NOT_PLACED)
    assert stack.floor_list(["cik-1"], {"cik-1": "money"}) == list(FLOORS)


def test_every_deal_of_the_tables_is_there_once_with_its_amount(report):
    ids = [details.panel_id(found) for found in report.facts]
    assert len(ids) == len(set(ids))
    filings = {"deal-" + row["deal"] for row in COPY.rows("deals")}
    listed = {
        "earlier-" + row["deal"]: row
        for row in COPY.rows("earlier_deals")
        if row["status"] != "superseded"
    }
    assert set(ids) == filings | set(listed)
    for found in report.listed_facts:
        amount = listed[details.panel_id(found)]["amount_usd"]
        assert found["amount"] == (Decimal(amount) if amount else None), found["deal"]


def test_every_company_of_the_tables_is_there_with_its_floor_and_its_seat(report):
    floors = {row["key"]: row["floor"] for row in COPY.rows("company_floors")}
    keys = {row["key"] for row in COPY.rows("companies")}
    assert set(report.keys) == keys
    for key in keys:
        assert report.floor(key) == floors.get(key, "unplaced"), key
    lists = places.read_lists()
    placed = {r["key"] for r in COPY.rows("company_seats") if places.point_of(r, lists)}
    assert set(report.seats) == placed


# The line about the seats in page.check


def test_the_check_reads_the_seats_from_the_table(tmp_path):
    rule = check.SEATS_PATH.read_text()
    ok, detail = check.seats_match(COPY, rule)
    assert ok, detail
    ok, detail = check.seats_match(COPY, rule.replace("## What a seat is not", ""))
    assert not ok and "What a seat is not" in detail


def test_the_check_finds_a_seat_that_breaks_the_rule(tmp_path):
    for name in ("companies", "company_seats"):
        path = COPY.folder / f"{name}.csv"
        (tmp_path / path.name).write_bytes(path.read_bytes())
    store = FolderStore(tmp_path)
    rows = store.rows("company_seats")
    rows[0]["by"] = "somebody"
    store.replace({"company_seats": rows})
    ok, detail = check.seats_match(store, check.SEATS_PATH.read_text())
    assert not ok and detail
