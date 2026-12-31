"""Tests of the exchange rates and of the amounts in dollars (spec 025):
deals/rates.py, and how page/map.py and page/check_design.py write such an amount.

No test asks the ECB: its file is made up here, in the form of the real one.
"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from database.store import FolderStore
from deals import rates
from page import build, check_design, details
from page import map as deal_map

NOW = datetime(2026, 12, 31, 14, 0, tzinfo=UTC)
FRIDAY, SATURDAY, MONDAY = "2026-12-11", "2026-12-12", "2026-12-14"


def ecb(days: dict[str, dict[str, str]]) -> bytes:
    """A file as the ECB writes it."""
    cubes = "".join(
        f'<Cube time="{day}">'
        + "".join(f'<Cube currency="{c}" rate="{r}"/>' for c, r in of_day.items())
        + "</Cube>"
        for day, of_day in days.items()
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?><gesmes:Envelope '
        'xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01" '
        'xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref">'
        f"<Cube>{cubes}</Cube></gesmes:Envelope>"
    ).encode()


FILE = ecb(
    {
        MONDAY: {"USD": "1.2", "KRW": "1600"},
        FRIDAY: {"USD": "1.1", "KRW": "1500"},
    }
)


@pytest.fixture
def store(tmp_path):
    """Deals by accession number: the filing day, the amount and its unit."""

    def with_deals(**deals: tuple[str, str, str]) -> FolderStore:
        store = FolderStore(tmp_path)
        store.replace(
            {
                "deal_filings": [
                    {"accession": name, "deal": name, "day": day, "filer": "cik-1"}
                    for name, (day, _, _) in deals.items()
                ],
                "fields": [
                    {
                        "accession": name,
                        "state": "answered",
                        "amount_stated": "exact",
                        "amount": amount,
                        "amount_unit": unit,
                    }
                    for name, (_, amount, unit) in deals.items()
                ],
            }
        )
        return store

    return with_deals


def test_a_rate_is_that_of_the_filing_day_or_of_the_last_day_before_it(store):
    tables = store(
        a=(FRIDAY, "1500", "KRW"), b=(SATURDAY, "1500", "KRW"), c=(MONDAY, "1", "KRW")
    )
    assert rates.fetch(tables, NOW, lambda: FILE) == (3, "")
    found = {row["day"]: row["rate_day"] for row in tables.rows("exchange_rates")}
    # Saturday takes the rate of Friday, never that of Monday
    assert found == {FRIDAY: FRIDAY, SATURDAY: FRIDAY, MONDAY: MONDAY}
    stored = rates.stored_rates(tables)
    assert rates.in_dollars(Decimal(3000000), "KRW", SATURDAY, stored) == 2200
    assert check_design.rates_hold(tables)[0]


def test_only_amounts_in_another_currency_need_a_rate(store):
    tables = store(
        a=(FRIDAY, "5", "USD"), b=(FRIDAY, "50", "MW"), c=(FRIDAY, "", ""),
        d=(FRIDAY, "7", "KRW"),
    )  # fmt: skip
    # A filing that is in no deal is on no page and needs none
    tables.replace({"fields": [*tables.rows("fields"), dict(tables.rows("fields")[-1], accession="x", amount_unit="JPY")]})  # fmt: skip
    assert rates.wanted(tables) == [(FRIDAY, "KRW")]


def test_a_second_run_fetches_nothing_when_no_rate_is_missing(store):
    tables = store(a=(FRIDAY, "7", "KRW"))
    asked = []

    def get() -> bytes:
        asked.append(1)
        return FILE

    assert rates.fetch(tables, NOW, get) == (1, "")
    before = tables.rows("exchange_rates")
    assert rates.fetch(tables, NOW, get) == (0, "")
    assert len(asked) == 1 and tables.rows("exchange_rates") == before


def test_a_currency_without_a_rate_is_left_and_the_others_are_stored(store):
    tables = store(a=(FRIDAY, "7", "TWD"), b=(FRIDAY, "7", "KRW"))
    done, note = rates.fetch(tables, NOW, lambda: FILE)
    assert (done, note) == (1, "no exchange rate yet for TWD")
    stored = rates.stored_rates(tables)
    assert rates.in_dollars(Decimal(7), "TWD", FRIDAY, stored) is None
    ok, detail = check_design.rates_hold(tables)
    assert ok and f"without a rate: TWD of {FRIDAY}" in detail


def test_the_euro_needs_no_rate_of_its_own(store):
    tables = store(a=(FRIDAY, "1000", "EUR"))
    rates.fetch(tables, NOW, lambda: FILE)
    stored = rates.stored_rates(tables)
    assert rates.in_dollars(Decimal(1000), "EUR", FRIDAY, stored) == 1100


def test_no_old_rate_stands_in_for_a_missing_one(store):
    # The file ends on Monday: a filing of nine days later gets none, and the
    # rates of today may still come
    tables = store(a=("2026-12-23", "7", "KRW"), b=("2026-12-10", "7", "KRW"))
    assert rates.fetch(tables, NOW, lambda: FILE)[0] == 0
    today = store(a=(MONDAY, "7", "KRW"))
    noon = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
    assert rates.fetch(today, noon, lambda: FILE)[0] == 0


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"<html>Sorry</html>",
        b"not a file",
        ecb({}),
        ecb({FRIDAY: {"KRW": "1500"}}),
        ecb({FRIDAY: {"USD": "0", "KRW": "1500"}}),
        ecb({FRIDAY: {"USD": "NaN"}}),
        ecb({FRIDAY: {"USD": "abc"}}),
        ecb({"yesterday": {"USD": "1.1"}}),
        FILE.replace(b"<gesmes", b'<!DOCTYPE x [<!ENTITY a "b">]><gesmes', 1),
    ],
)
def test_a_file_that_is_not_as_expected_stores_nothing(store, body):
    tables = store(a=(FRIDAY, "7", "KRW"))
    done, note = rates.fetch(tables, NOW, lambda: body)
    assert done == 0 and note.startswith("no exchange rates: ")
    assert tables.rows("exchange_rates") == []


def test_an_ecb_that_does_not_answer_stops_nothing(store, monkeypatch):
    def fails(*_, **__):
        raise TimeoutError

    monkeypatch.setattr(rates.urllib.request, "urlopen", fails)
    tables = store(a=(FRIDAY, "7", "KRW"))
    assert rates.fetch(tables, NOW) == (0, "no exchange rates: the ECB did not answer")


def fact(amount: str, unit: str, usd: str | None, stated="exact") -> dict:
    return {
        "amount": Decimal(amount),
        "unit": unit,
        "usd": Decimal(usd) if usd else None,
        "stated": stated,
        "up_to": stated == "up to",
    }


@pytest.mark.parametrize(
    ("amount", "unit", "usd", "text"),
    [
        ("13400000000000", "KRW", "10004354", "≈ $10 million (13.4 trillion KRW)"),
        ("450800000", "EUR", "489343400", "≈ $489 million (450.8 million EUR)"),
        ("1000000", "CNY", "149632", "≈ $150,000 (1 million CNY)"),
        ("900", "CNY", "126", "≈ $126 (900 CNY)"),
        ("7", "CNY", "1", "≈ $1 (7 CNY)"),
        ("7000000", "EUR", "999600", "≈ $1 million (7 million EUR)"),
    ],
)
def test_a_converted_amount_has_its_dollars_in_front(amount, unit, usd, text):
    deal = fact(amount, unit, usd)
    assert details.big_amount(deal) == deal_map.amount_words(deal) == text
    # The check writes it with code of its own
    assert check_design.amount_text(deal) == text
    limit = fact(amount, unit, usd, "up to")
    assert details.big_amount(limit) == "Up to " + text
    assert check_design.amount_text(limit) == "up to " + text


def test_an_amount_without_a_rate_stays_in_its_own_currency():
    assert details.big_amount(fact("450800000", "TWD", None)) == "450.8 million TWD"
    assert details.big_amount(fact("50", "MW", None)) == "50 MW"


def test_the_row_of_a_filing_shows_the_dollars_of_its_filing_day():
    stored = {"amount_stated": "exact", "amount": "3000000", "amount_unit": "KRW"}
    known = {(FRIDAY, "KRW"): (Decimal(1500), Decimal("1.1"))}
    assert build.amount_text(stored, FRIDAY, known) == "≈ $2,200 (3 million KRW)"
    assert build.amount_text(stored, MONDAY, known) == "3,000,000 KRW"


def test_the_check_finds_a_rate_of_a_later_day(store):
    tables = store(a=(FRIDAY, "7", "KRW"))
    rates.fetch(tables, NOW, lambda: FILE)
    row = tables.rows("exchange_rates")[0]
    tables.replace({"exchange_rates": [{**row, "rate_day": MONDAY}]})
    ok, detail = check_design.rates_hold(tables)
    assert not ok and f"KRW of {FRIDAY} has the rate of {MONDAY}" in detail
