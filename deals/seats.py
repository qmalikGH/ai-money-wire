"""The seat of each company (spec 015, In scope 8).

Usage:
    python -m deals.seats               how many companies have a seat, and
                                        how many of the seats stand on the map
    python -m deals.seats fetch         fetches the business address of each
                                        company with the SEC's number that has
                                        no seat yet
    python -m deals.seats place FILE    writes Claude's seats into the table

The rule is docs/seats.md. A seat is the city of a company's head office:

- For a key with the SEC's number, the business address in the SEC's JSON
  service, https://data.sec.gov/submissions/CIK##########.json, one request
  per company. The table keeps the city, the code and name of the state or
  country, and the postcode, as the SEC writes them, and nothing else of the
  answer: no street and no phone number. Such a row says "SEC".
- For a key without it, Claude gives the seat by hand, with one sentence why.
  Such a row says "Claude".
- Where the lists of page/geo/ do not find the city of the SEC, Claude names
  the place of the lists that stands for it in the column listed_as, with one
  sentence why. The row still says "SEC": the address is the SEC's.

FILE is a CSV file with the columns key, city, region, country, postcode,
listed_as and why. A row for a key with the SEC's number may only fill
listed_as and why; the address stays the SEC's. Each row replaces the row of
its key, the other rows stay, and running it twice changes nothing.

It reads and writes the tables of the database (spec 014), so it needs
SUPABASE_URL, and "fetch" needs the SEC contact string in SEC_USER_AGENT. No
model is asked.
"""

import csv
import json
import sys
from pathlib import Path

from database.store import StoreError, holding_lock, open_store
from deals.companies import shown_names
from deals.files import BY_CLAUDE, sec_client
from page.places import Lists, point_of, read_lists
from source_check.sec_client import (
    REFUSAL_STATUSES,
    ContactStringMissing,
    RunEnded,
    read_contact_string,
)

BY_SEC = "SEC"
SUBMISSIONS_ADDRESS = "https://data.sec.gov/submissions/CIK{:010d}.json"
# Requests to the SEC (spec 015, criterion 12): in the package, and in a daily run
MAX_REQUESTS = 120
MAX_REQUESTS_A_RUN = 20
SEAT_COLUMNS = [
    "key",
    "city",
    "region",
    "country",
    "postcode",
    "listed_as",
    "by",
    "why",
]
# The count of the companies whose seat no list places, so they are not on the map
NO_SEAT = "No seat yet"


def cik_of(key: str) -> int | None:
    """The SEC's number in a key such as "cik-1018724", or None."""
    number = key.removeprefix("cik-")
    return int(number) if key.startswith("cik-") and number.isdigit() else None


def seat_of(key: str, answer: bytes | None) -> dict:
    """The seat in the SEC's answer: the city, the state or country and the
    postcode of the business address. An answer without one gives a row with
    empty fields, so the company is not asked for again.

    The SEC writes the state or country of an address in the United States,
    and of many addresses abroad, as "stateOrCountry" with its name in
    "stateOrCountryDescription". For some addresses abroad it leaves those
    empty and writes "countryCode" and "country" instead.

    A city with a digit in it is no plain city: it holds a postcode or a part
    of a street, and no street is stored. The field stays empty then
    (docs/seats.md, "Where a seat comes from").
    """
    data = json.loads(answer) if answer else {}
    address = (data.get("addresses") or {}).get("business") or {}

    def field(*names: str) -> str:
        for name in names:
            value = " ".join(str(address.get(name) or "").split())
            if value:
                return value
        return ""

    city = field("city")
    if any(character.isdigit() for character in city):
        city = ""
    return {
        "key": key,
        "city": city,
        "region": field("stateOrCountry", "countryCode"),
        "country": field("stateOrCountryDescription", "country"),
        "postcode": field("zipCode"),
        "listed_as": "",
        "by": BY_SEC,
        "why": "",
    }


def one_sentence(text: str) -> bool:
    return text.strip() == text and text.endswith(".") and "\n" not in text


def problems_of(rows: list[dict], company_rows: list[dict], lists: Lists) -> list[str]:
    """What is wrong with the seats, against the table companies and the lists.

    Each row names a key of the companies, once. A row of the SEC belongs to a
    key with the SEC's number, a row of Claude to a key without it, with a
    city, a country and one sentence why. A place named in listed_as is one of
    the lists, with one sentence why. A key without a row is no problem: it
    is not on the map, and counts() counts it under "No seat yet".
    """
    keys = set(shown_names(company_rows))
    problems = []
    seen = set()
    for row in rows:
        key = row["key"]
        if key in seen:
            problems.append(f"{key}: two rows")
        seen.add(key)
        if key not in keys:
            problems.append(f"{key}: not a key of the table companies")
        if row["by"] == BY_SEC:
            if cik_of(key) is None:
                problems.append(f"{key}: a seat of the SEC without the SEC's number")
            if bool(row["listed_as"]) != bool(row["why"]):
                problems.append(f"{key}: a place of the lists needs one sentence why")
        elif row["by"] == BY_CLAUDE:
            if cik_of(key) is not None:
                problems.append(
                    f"{key}: Claude gave the seat of a key with the SEC's number"
                )
            if not row["city"] or not row["country"]:
                problems.append(f"{key}: a seat of Claude without a city or a country")
            if not row["why"]:
                problems.append(f"{key}: a seat of Claude without one sentence why")
        else:
            problems.append(f"{key}: neither the SEC nor Claude gave the seat")
        if row["why"] and not one_sentence(row["why"]):
            problems.append(f"{key}: not one sentence why")
        if row["listed_as"] and point_of(row, lists) is None:
            problems.append(f"{key}: {row['listed_as']} is no place of the lists")
    return problems


def counts(rows: list[dict], company_rows: list[dict], lists: Lists) -> dict[str, int]:
    """How many companies have a seat of the SEC or of Claude, how many seats
    the lists place, and how many companies have no point on the map, under
    "No seat yet"."""
    keys = set(shown_names(company_rows))
    found = {"SEC": 0, "Claude": 0, "on the map": 0, NO_SEAT: 0}
    seats = {row["key"]: row for row in rows}
    for key in keys:
        seat = seats.get(key)
        if seat:
            found[seat["by"]] = found.get(seat["by"], 0) + 1
        if seat and point_of(seat, lists):
            found["on the map"] += 1
        else:
            found[NO_SEAT] += 1
    return found


def wanted(seat_rows: list[dict], company_rows: list[dict]) -> list[str]:
    """The keys with the SEC's number that have no seat yet, by their number."""
    have = {row["key"] for row in seat_rows}
    return sorted(
        (key for key in shown_names(company_rows) if cik_of(key) and key not in have),
        key=cik_of,
    )


def with_new(old: list[dict], new: list[dict]) -> list[dict]:
    """The rows of the table with the new ones: a new row replaces the row of
    its key, the other rows stay."""
    rows = {row["key"]: row for row in old}
    rows.update({row["key"]: row for row in new})
    return [rows[key] for key in sorted(rows)]


def fetch(store, client, limit: int) -> tuple[list[dict], bool]:
    """Fetches the seats of at most `limit` keys and writes them.

    Returns the new rows, and whether the SEC refused a request: then it
    sends no more. An answer that is neither 200 nor 404 writes nothing, and
    a later run asks again.
    """
    new, refused = [], False
    for key in wanted(store.rows("company_seats"), store.rows("companies"))[:limit]:
        try:
            response = client.fetch(SUBMISSIONS_ADDRESS.format(cik_of(key)))
        except RunEnded:
            refused = True
            break
        if response.status in REFUSAL_STATUSES:
            refused = True
            break
        if response.status in (200, 404):
            new.append(seat_of(key, response.body if response.status == 200 else None))
    if new:
        store.replace({"company_seats": with_new(store.rows("company_seats"), new)})
    return new, refused


def read_seats(path: Path) -> list[dict]:
    """Claude's seats from a CSV file with the columns key, city, region,
    country, postcode, listed_as and why."""
    with Path(path).open(newline="", encoding="utf-8") as file:
        return [
            {column: row.get(column, "") for column in SEAT_COLUMNS[:-2]}
            | {"by": BY_CLAUDE, "why": row["why"]}
            for row in csv.DictReader(file)
        ]


def place(store, new: list[dict], lists: Lists) -> list[dict]:
    """Writes Claude's seats into the table company_seats.

    For a key with the SEC's number, Claude's row keeps the SEC's address and
    fills only listed_as and why. Stops before it writes anything if the table
    would break the rule.
    """
    old = {row["key"]: row for row in store.rows("company_seats")}
    rows = []
    for row in new:
        if cik_of(row["key"]) is not None:
            if row["key"] not in old:
                raise StoreError(
                    f"nothing written: {row['key']} has no seat of the SEC yet"
                )
            row = old[row["key"]] | {"listed_as": row["listed_as"], "why": row["why"]}
        rows.append(row)
    table = with_new(list(old.values()), rows)
    problems = problems_of(table, store.rows("companies"), lists)
    if problems:
        raise StoreError("nothing written: " + "; ".join(problems[:5]))
    store.replace({"company_seats": table})
    return table


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args not in ([], ["fetch"]) and not (len(args) == 2 and args[0] == "place"):
        print("Usage: python -m deals.seats [fetch | place FILE]", file=sys.stderr)
        return 2
    lists = read_lists()
    try:
        store = open_store()
        if args == ["fetch"]:
            contact_string = read_contact_string()
            client = sec_client("deals.seats", contact_string, store)
            client.max_requests = MAX_REQUESTS
            with holding_lock(store, "deals.seats"):
                new, refused = fetch(store, client, MAX_REQUESTS)
            print(f"{len(new)} seats fetched in {client.requests_sent} requests")
            if refused:
                print("The SEC refused a request, so the program stopped.")
        elif args:
            new = read_seats(Path(args[1]))
            with holding_lock(store, "deals.seats"):
                place(store, new, lists)
            print(f"{len(new)} seats of Claude written")
        found = counts(store.rows("company_seats"), store.rows("companies"), lists)
    except (StoreError, OSError, KeyError, ContactStringMissing) as problem:
        print(f"deals.seats: {problem}", file=sys.stderr)
        return 1
    for name, count in found.items():
        print(f"{name}: {count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
