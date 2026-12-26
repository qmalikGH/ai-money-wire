"""Tests of the seats of spec 015, In scope 8: the lists, the point of a seat,
the answer of the SEC, and the table company_seats.

No test reaches the database or the SEC: the tables are a folder of CSV files,
the SEC is a stand-in, and the seats of the repository are the copy in data/.
"""

import json
from pathlib import Path

import pytest

from database.store import FolderStore, StoreError
from deals import seats
from deals.companies import shown_names
from page import places
from source_check.sec_client import Response, RunEnded

REPOSITORY = Path(__file__).parent.parent
COPY = FolderStore(REPOSITORY / "data")

COMPANIES = [
    {"name": "Alpha Corp.", "key": "cik-1", "shown": "Alpha", "by": "daily index"},
    {"name": "Beta Inc.", "key": "cik-2", "shown": "Beta", "by": "daily index"},
    {"name": "Gamma Ltd.", "key": "cik-3", "shown": "Gamma", "by": "daily index"},
    {"name": "Delta", "key": "name-delta", "shown": "Delta", "by": "daily index"},
]

LISTS = places.Lists(
    zips={"98052": (47.68, -122.12), "10001": (40.75, -74.0), "10003": (40.73, -73.99)},
    prefixes={"980": (47.68, -122.12), "100": (40.74, -73.995)},
    places={
        ("tel aviv-yafo", "israel"): (32.08, 34.77),
        ("london", "united kingdom"): (51.5, -0.12),
        ("toronto", "canada"): (43.7, -79.42),
    },
)


def answer(**business) -> bytes:
    """An answer of the SEC's JSON service, with a street and a phone number
    that must not reach the table."""
    address = {"street1": "1 Main Street", "street2": "Suite 9", **business}
    return json.dumps(
        {"cik": "1", "phone": "555 0100", "addresses": {"business": address}}
    ).encode()


def seat(key="cik-1", city="", region="", country="", postcode="", **rest):
    return {
        "key": key,
        "city": city,
        "region": region,
        "country": country,
        "postcode": postcode,
        "listed_as": rest.get("listed_as", ""),
        "by": rest.get("by", "SEC"),
        "why": rest.get("why", ""),
    }


# The lists of page/geo/


CENSUS = (
    "GEOID\tALAND\tAWATER\tALAND_SQMI\tAWATER_SQMI\tINTPTLAT\tINTPTLONG                \n"
    "98052\t1\t2\t3\t4\t47.678922\t-122.122211          \n"
    "00601\t1\t2\t3\t4\t18.180555\t-66.749961          \n"
)


def test_the_census_file_gives_each_zip_area_its_inner_point_rounded():
    assert places.zip_rows(CENSUS) == [
        ("00601", 18.18, -66.75),
        ("98052", 47.68, -122.12),
    ]


def test_the_places_of_natural_earth_come_largest_first():
    def place(name, country, population):
        return {
            "properties": {
                "nameascii": name,
                "adm0name": country,
                "pop_max": population,
                "latitude": 1.234,
                "longitude": 5.678,
            }
        }

    geojson = {"features": [place("Small", "X", 10), place("Large", "X", 1000)]}
    assert places.place_rows(geojson) == [
        ("Large", "X", 1.23, 5.68),
        ("Small", "X", 1.23, 5.68),
    ]


def test_the_land_leaves_out_antarctica_and_keeps_a_hole():
    def land(*rings):
        return {"geometry": {"type": "Polygon", "coordinates": list(rings)}}

    outer = [[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 0.0]]
    hole = [[2.0, 2.0], [3.0, 2.0], [3.0, 3.0], [2.0, 2.0]]
    antarctica = [[0.0, -70.0], [10.0, -80.0], [20.0, -70.0], [0.0, -70.0]]
    geojson = {"features": [land(outer, hole), land(antarctica)]}
    assert places.land_rings(geojson) == [outer, hole]


def test_the_committed_lists_are_those_the_program_writes(tmp_path):
    """The three files of page/geo/ hold what they should: every ZIP area of
    the Census file once, the places with a country, and rings of land."""
    lists = places.read_lists()
    assert len(lists.zips) > 33000
    assert all(len(code) == 5 and code.isdigit() for code in lists.zips)
    assert len(lists.prefixes) == len({code[:3] for code in lists.zips})
    assert len(lists.places) > 7000
    rings = json.loads(places.LAND.read_text())
    assert len(rings) > 100
    assert all(lat >= -60 for ring in rings for _, lat in ring if ring[0][1] > -60)


# From a seat to a point


def test_a_postcode_of_the_united_states_stands_at_its_zip_area():
    found = places.point_of(
        seat(city="REDMOND", region="WA", country="WA", postcode="98052-6399"), LISTS
    )
    assert found == (47.68, -122.12, "ZIP area 98052")


def test_a_postcode_that_is_no_zip_area_stands_at_the_mean_of_its_first_three_digits():
    found = places.point_of(
        seat(city="NEW YORK", region="NY", country="NY", postcode="10099"), LISTS
    )
    assert found == (40.74, -73.995, "ZIP areas 100")


def test_a_seat_abroad_stands_at_the_place_of_its_city_and_country():
    found = places.point_of(
        seat(city="LONDON", region="X0", country="UNITED KINGDOM"), LISTS
    )
    assert found == (51.5, -0.12, "place London, United Kingdom")
    province = seat(city="TORONTO", region="A6", country="ONTARIO, CANADA")
    assert places.point_of(province, LISTS)[2] == "place Toronto, Canada"


def test_a_place_claude_names_stands_for_a_city_the_lists_do_not_hold():
    unlisted = seat(city="HERZELIA", region="L3", country="Israel")
    assert places.point_of(unlisted, LISTS) is None
    named = dict(
        unlisted, listed_as="Tel Aviv-Yafo", why="It is the nearest listed place."
    )
    assert places.point_of(named, LISTS)[2] == "place Tel Aviv-Yafo, Israel"


def test_a_seat_no_list_places_has_no_point():
    assert (
        places.point_of(seat(city="NOWHERE", region="Z9", country="ATLANTIS"), LISTS)
        is None
    )
    assert places.point_of(seat(), LISTS) is None


def test_the_page_writes_a_seat_in_words():
    assert places.seat_text(seat(city="MOUNTAIN VIEW", region="CA", country="CA")) == (
        "Mountain View, CA, United States"
    )
    assert places.seat_text(
        seat(city="LONDON", region="X0", country="UNITED KINGDOM")
    ) == ("London, United Kingdom")
    assert places.seat_text(
        seat(city="TAIPEI", region="F5", country="TAIWAN, PROVINCE OF CHINA")
    ) == ("Taipei, Taiwan")
    assert (
        places.seat_text(seat(city="Singapore", country="Singapore", by="Claude"))
        == "Singapore"
    )


# The answer of the SEC


def test_the_seat_keeps_the_city_state_and_postcode_and_nothing_else():
    found = seats.seat_of(
        "cik-1",
        answer(
            city="REDMOND",
            stateOrCountry="WA",
            stateOrCountryDescription="WA",
            zipCode="98052",
        ),
    )
    assert found == seat(city="REDMOND", region="WA", country="WA", postcode="98052")
    assert "Main" not in json.dumps(found) and "555" not in json.dumps(found)


def test_an_address_abroad_may_name_its_country_in_other_fields():
    found = seats.seat_of(
        "cik-1",
        answer(
            city="AMSTERDAM",
            stateOrCountry=None,
            countryCode="P7",
            country="Netherlands",
            zipCode="1076 ER",
        ),
    )
    assert (found["region"], found["country"]) == ("P7", "Netherlands")


@pytest.mark.parametrize("city", ["BEIJING 100020", "12 MAIN STREET, AUSTIN"])
def test_a_city_with_a_digit_is_not_stored(city):
    """It holds a postcode or a street. The rest of the seat is kept."""
    found = seats.seat_of(
        "cik-1",
        answer(city=city, stateOrCountry="F4", stateOrCountryDescription="China"),
    )
    assert found == seat(region="F4", country="China")


def test_an_answer_without_an_address_gives_an_empty_seat():
    assert seats.seat_of("cik-1", None) == seat()


# Fetching and writing the seats


# The city the stand-in for the SEC gives for each number
CITIES = {1: "FIRST CITY", 2: "SECOND CITY", 3: "THIRD CITY"}


class StubClient:
    """Answers in place of the SEC's client, with a status per number."""

    def __init__(self, statuses=None):
        self.statuses = statuses or {}
        self.addresses = []

    def fetch(self, address):
        self.addresses.append(address)
        number = int(address.split("CIK")[1].split(".")[0])
        status = self.statuses.get(number, 200)
        if status == "ended":
            raise RunEnded("no more requests")
        body = answer(city=CITIES[number], stateOrCountry="WA", zipCode="98052")
        return Response(status=status, body=body if status == 200 else None)


def store_with(tmp_path, seat_rows=()):
    store = FolderStore(tmp_path / "database")
    store.replace({"companies": COMPANIES, "company_seats": list(seat_rows)})
    return store


def test_fetch_asks_once_for_each_key_with_the_sec_number_that_has_no_seat(tmp_path):
    store = store_with(tmp_path, [seat("cik-2", city="KEPT")])
    client = StubClient()
    new, refused = seats.fetch(store, client, limit=20)
    assert client.addresses == [
        "https://data.sec.gov/submissions/CIK0000000001.json",
        "https://data.sec.gov/submissions/CIK0000000003.json",
    ]
    assert [row["key"] for row in new] == ["cik-1", "cik-3"]
    assert refused is False
    assert [row["city"] for row in store.rows("company_seats")] == [
        "FIRST CITY",
        "KEPT",
        "THIRD CITY",
    ]
    # Run twice, it asks for nothing
    assert seats.fetch(store, StubClient(), limit=20) == ([], False)


def test_fetch_keeps_to_its_limit(tmp_path):
    store = store_with(tmp_path)
    client = StubClient()
    seats.fetch(store, client, limit=1)
    assert len(client.addresses) == 1


def test_fetch_stops_at_a_refusal_and_keeps_what_it_has(tmp_path):
    store = store_with(tmp_path)
    _, refused = seats.fetch(store, StubClient({2: 429}), limit=20)
    assert refused is True
    assert [row["key"] for row in store.rows("company_seats")] == ["cik-1"]
    _, refused = seats.fetch(store, StubClient({3: "ended"}), limit=20)
    assert refused is True


def test_fetch_writes_an_empty_seat_for_an_unknown_number_and_nothing_for_a_failure(
    tmp_path,
):
    store = store_with(tmp_path)
    seats.fetch(store, StubClient({1: 404, 3: None}), limit=20)
    rows = {row["key"]: row for row in store.rows("company_seats")}
    assert rows["cik-1"]["city"] == ""
    assert "cik-3" not in rows


def test_claude_gives_a_seat_and_for_an_sec_seat_only_the_listed_place(tmp_path):
    store = store_with(
        tmp_path, [seat("cik-1", city="HERZELIA", region="L3", country="Israel")]
    )
    new = [
        seat(
            "name-delta",
            city="Toronto",
            country="Canada",
            by="Claude",
            why="It is a firm of Toronto.",
        ),
        seat(
            "cik-1",
            city="ignored",
            listed_as="Tel Aviv-Yafo",
            by="Claude",
            why="It is the nearest listed place.",
        ),
    ]
    rows = seats.place(store, new, LISTS)
    by_key = {row["key"]: row for row in rows}
    assert by_key["cik-1"]["city"] == "HERZELIA"
    assert by_key["cik-1"]["by"] == "SEC"
    assert by_key["cik-1"]["listed_as"] == "Tel Aviv-Yafo"
    assert by_key["name-delta"]["by"] == "Claude"
    assert store.rows("company_seats") == rows


def test_place_writes_nothing_that_breaks_the_rule(tmp_path):
    store = store_with(tmp_path)
    with pytest.raises(StoreError):
        seats.place(
            store,
            [seat("name-delta", city="Toronto", country="Canada", by="Claude")],
            LISTS,
        )
    with pytest.raises(StoreError):
        seats.place(
            store, [seat("cik-1", listed_as="London", by="Claude", why="Near.")], LISTS
        )
    assert store.rows("company_seats") == []


def test_the_problems_of_the_seats():
    def problems(rows):
        return seats.problems_of(rows, COMPANIES, LISTS)

    assert problems([seat("cik-1", city="REDMOND", region="WA", country="WA")]) == []
    assert problems([seat("cik-9")]) == ["cik-9: not a key of the table companies"]
    assert problems([seat("name-delta")]) == [
        "name-delta: a seat of the SEC without the SEC's number"
    ]
    assert problems(
        [seat("cik-1", by="Claude", city="X", country="Y", why="Why.")]
    ) == ["cik-1: Claude gave the seat of a key with the SEC's number"]
    assert problems(
        [seat("name-delta", by="Claude", city="Toronto", country="Canada")]
    ) == ["name-delta: a seat of Claude without one sentence why"]
    assert problems([seat("cik-1", listed_as="Atlantis", why="It is near.")]) == [
        "cik-1: Atlantis is no place of the lists"
    ]
    assert problems([seat("cik-1"), seat("cik-1")]) == ["cik-1: two rows"]


# The seats of the repository


def test_the_seat_of_a_company_with_the_sec_number_is_the_seat_of_the_sec():
    # A key that the daily run has not fetched yet has no row: page.check
    # counts it, and criterion 13 holds when it counts 0
    rows = {row["key"]: row for row in COPY.rows("company_seats")}
    assert any(seats.cik_of(key) for key in rows)
    for key, row in rows.items():
        assert (row["by"] == "SEC") == bool(seats.cik_of(key)), key


def test_the_seats_of_the_repository_break_no_rule_and_hold_no_street():
    rows = COPY.rows("company_seats")
    lists = places.read_lists()
    assert seats.problems_of(rows, COPY.rows("companies"), lists) == []
    assert all(set(row) == set(seats.SEAT_COLUMNS) for row in rows)
    # A street has a number; no city does
    assert not [row["city"] for row in rows if any(c.isdigit() for c in row["city"])]
    found = seats.counts(rows, COPY.rows("companies"), lists)
    assert found["on the map"] + found[seats.NO_SEAT] == len(
        shown_names(COPY.rows("companies"))
    )
