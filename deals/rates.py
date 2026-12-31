"""The exchange rates that turn an amount into US dollars (spec 025).

Usage:
    python -m deals.rates          how many amounts are in another currency,
                                   and how many of them have a rate
    python -m deals.rates fetch    fetches the rates that are missing

The rule is docs/rates.md. The European Central Bank (ECB) publishes one
reference rate per currency and working day: its units for one euro. An amount
in another currency becomes dollars through the euro:

    amount / units of its currency for one euro * dollars for one euro

The rate is that of the day on which the filing was filed, or of the last
working day of the ECB before it, never of a later one. The table
exchange_rates keeps, for each filing day and currency that a deal needs, the
rates and the day they are of. So a stored amount in dollars never changes,
and anyone can count it again from data/exchange_rates.csv.

The file of the ECB holds the last 90 days. It is fetched at most once in a
run, and only when a rate is missing. Without an answer, or for a currency
that the ECB has no rate for, nothing is stored: the page then shows the
amount as the filing states it, and the next run tries again.
"""

import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree

from database.store import StoreError, holding_lock, open_store
from page.corrections import corrected

ADDRESS = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"
TIMEOUT_SECONDS = 30
# The file has about 100 kB
MAX_BYTES = 2_000_000
# The rates of one day, and of one currency in it
CUBE = "{http://www.ecb.int/vocabulary/2002-08-01/eurofxref}Cube"
DOLLAR, EURO = "USD", "EUR"
# Units of an amount that are no currency to convert
NOT_CONVERTED = ("", DOLLAR, "MW")
# The ECB rests at most five days in a row, around Christmas and Easter. An
# older rate means that the file has a gap, and no rate is better than a wrong one
MAX_DAYS_BACK = 7

Rates = dict[str, dict[str, Decimal]]


class RatesError(RuntimeError):
    """The ECB did not answer, or its file is not as expected."""


# Which rates are needed


def wanted(store) -> list[tuple[str, str]]:
    """The filing day and the currency of every amount of a deal that is in
    another currency, whether its rate is stored or not."""
    in_deals = {row["accession"]: row["day"] for row in store.rows("deal_filings")}
    return sorted(
        {
            (in_deals[row["accession"]], row["amount_unit"])
            for row in corrected(store.rows("fields"))
            if row["accession"] in in_deals
            and row["amount"]
            and row["amount_unit"] not in NOT_CONVERTED
        }
    )


def missing(store) -> list[tuple[str, str]]:
    stored = {(row["day"], row["currency"]) for row in store.rows("exchange_rates")}
    return [need for need in wanted(store) if need not in stored]


# The file of the ECB


def download() -> bytes:
    """The ECB's file. Raises RatesError when it does not come whole."""
    try:
        with urllib.request.urlopen(ADDRESS, timeout=TIMEOUT_SECONDS) as answer:
            body = answer.read(MAX_BYTES + 1)
    except (urllib.error.URLError, OSError) as problem:
        raise RatesError("the ECB did not answer") from problem
    if len(body) > MAX_BYTES:
        raise RatesError("the file of the ECB is too large")
    return body


def read_rates(body: bytes) -> Rates:
    """The rates of each day: the units of each currency for one euro.

    Raises RatesError when the file is not one of rates with the dollar in
    every day. A file that defines a type of its own is refused unread.
    """
    if b"<!" in body:
        raise RatesError("the file of the ECB is not as expected")
    rates: Rates = {}
    try:
        for cube in ElementTree.fromstring(body).iter(CUBE):
            if "time" not in cube.attrib:
                continue
            day = date.fromisoformat(cube.attrib["time"]).isoformat()
            rates[day] = {EURO: Decimal(1)} | {
                one.attrib["currency"]: Decimal(one.attrib["rate"]) for one in cube
            }
    except (ElementTree.ParseError, KeyError, ValueError, InvalidOperation) as problem:
        raise RatesError("the file of the ECB is not as expected") from problem
    for of_day in rates.values():
        if DOLLAR not in of_day or not all(
            rate.is_finite() and rate > 0 for rate in of_day.values()
        ):
            raise RatesError("the file of the ECB is not as expected")
    if not rates:
        raise RatesError("the file of the ECB is not as expected")
    return rates


def row_for(day: str, currency: str, rates: Rates, today: str) -> dict | None:
    """The row of the table for a filing day and a currency, or None without a
    rate. The rates of today may still come, so today waits for a later run."""
    before = [rate_day for rate_day in rates if rate_day <= day]
    if not before or day >= today:
        return None
    rate_day = max(before)
    age = date.fromisoformat(day) - date.fromisoformat(rate_day)
    if age.days > MAX_DAYS_BACK or currency not in rates[rate_day]:
        return None
    return {
        "day": day,
        "currency": currency,
        "rate_day": rate_day,
        "per_euro": str(rates[rate_day][currency]),
        "dollars_per_euro": str(rates[rate_day][DOLLAR]),
    }


def fetch(store, now: datetime, get: Callable[[], bytes] = download) -> tuple[int, str]:
    """Stores the rates that are missing. Returns how many it stored, and a note
    for the log of the run when one is still missing. Never raises RatesError:
    a run goes on without a rate."""
    needs = missing(store)
    if not needs:
        return 0, ""
    try:
        rates = read_rates(get())
    except RatesError as problem:
        return 0, f"no exchange rates: {problem}"
    found = [row_for(*need, rates, now.date().isoformat()) for need in needs]
    rows = [row for row in found if row]
    if rows:
        store.replace({"exchange_rates": [*store.rows("exchange_rates"), *rows]})
    without = sorted(
        {need[1] for need, row in zip(needs, found, strict=True) if not row}
    )
    note = f"no exchange rate yet for {', '.join(without)}" if without else ""
    return len(rows), note


# From an amount to dollars


def stored_rates(store) -> dict[tuple[str, str], tuple[Decimal, Decimal]]:
    """The two rates of each filing day and currency: the units of the currency
    and the dollars for one euro."""
    return {
        (row["day"], row["currency"]): (
            Decimal(row["per_euro"]),
            Decimal(row["dollars_per_euro"]),
        )
        for row in store.rows("exchange_rates")
    }


def in_dollars(amount: Decimal | None, unit: str, day: str, rates) -> Decimal | None:
    """An amount in dollars: as it is, converted at the rate of the filing day
    and rounded to a dollar, or None for megawatts, for no amount, and for a
    currency without a rate."""
    if amount is None or unit == DOLLAR:
        return amount
    if (day, unit) not in rates:
        return None
    per_euro, dollars_per_euro = rates[(day, unit)]
    return round(amount * dollars_per_euro / per_euro, 0)


def main(argv: list[str]) -> int:
    if argv not in ([], ["fetch"]):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    try:
        store = open_store()
        if argv:
            with holding_lock(store, "rates"):
                stored, note = fetch(store, datetime.now(UTC))
            print(f"{stored} rates stored. {note}".strip())
        needs = wanted(store)
        print(
            f"{len(needs)} filing days and currencies need a rate, "
            f"{len(needs) - len(missing(store))} have one"
        )
    except StoreError as problem:
        print(f"The database: {problem}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
