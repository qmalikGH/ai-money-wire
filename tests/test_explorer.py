"""Tests of the start screen of spec 015: page/stack.py, page/explorer.py and
the rules of its script in page/check.py.

The start screen is built from the copy of the tables in data/. What it must
show is counted here again from the tables, not with the code of the build.
"""

from decimal import Decimal
from pathlib import Path

import pytest
from test_extraction import COPY

from deals.floors import FLOORS, NOT_PLACED
from page import build, check, explorer, places, stack

SCRIPT = (Path(build.FOLDER) / "site" / "explorer.js").read_text()


@pytest.fixture(scope="module")
def page() -> check.Page:
    return check.Page(build.build_explorer(COPY))


def parts(page: check.Page, kind: str) -> list[dict]:
    """The links of the picture of one kind: floor, dot or wire."""
    return [
        attributes
        for tag, attributes in page.tags
        if tag == "a" and attributes.get("class", "").split()[:1] == [kind]
    ]


def panel_ids(page: check.Page) -> set[str]:
    return {
        attributes["id"]
        for tag, attributes in page.tags
        if tag == "section" and "panel" in attributes.get("class", "").split()
    }


def listed_deals() -> list[dict]:
    return [row for row in COPY.rows("earlier_deals") if row["status"] != "superseded"]


# The stack


def test_every_company_is_one_dot_on_its_floor(page):
    floors = {row["key"]: row["floor"] for row in COPY.rows("company_floors")}
    keys = {row["key"] for row in COPY.rows("companies")}
    dots = parts(page, "dot")
    assert sorted(dot["href"] for dot in dots) == sorted("#" + key for key in keys)
    for dot in dots:
        key = dot["href"][1:]
        assert f"of-floor-{floors[key]}" in dot["class"].split(), key


def test_the_floors_stand_from_money_at_the_top_to_outside_at_the_bottom(page):
    # Drawn from the bottom up, so each floor covers the back of the one below
    names = [attributes["href"] for attributes in parts(page, "floor")]
    assert names == [f"#floor-{floor}" for floor, _ in reversed(FLOORS)]


def test_every_deal_that_names_two_companies_and_who_pays_is_one_wire(page):
    wires = [wire["href"][1:] for wire in parts(page, "wire")]
    assert len(wires) == len(set(wires))
    from_filings = [wire for wire in wires if wire.startswith("deal-")]
    from_lists = [wire for wire in wires if wire.startswith("earlier-")]
    assert len(from_filings) + len(from_lists) == len(wires)
    # Each wire leads to a deal of the tables
    deals = {row["deal"] for row in COPY.rows("deals")}
    assert {wire.removeprefix("deal-") for wire in from_filings} <= deals
    assert {wire.removeprefix("earlier-") for wire in from_lists} <= {
        row["deal"] for row in listed_deals()
    }
    # A wire of a filing has the payer and the receiver of the deal's filing
    for wire in parts(page, "wire"):
        ends = [name for name in wire["class"].split() if name.startswith("of-")]
        companies = [
            name for name in ends if not name.startswith(("of-floor-", "of-flow-"))
        ]
        assert len(companies) == 2, wire["href"]


def test_each_wire_is_in_one_stream_and_each_stream_has_its_panel(page):
    wires_in: dict[str, set[str]] = {}
    for wire in parts(page, "wire"):
        flows = [name for name in wire["class"].split() if name.startswith("of-flow-")]
        assert len(flows) == 1, wire["href"]
        wires_in.setdefault(flows[0].removeprefix("of-"), set()).add(wire["href"][1:])
    assert set(wires_in) <= panel_ids(page)
    # The map version draws no bands: the streams are the list of the overview
    assert parts(page, "flow") == []


def dot_centres(page: check.Page) -> dict[str, tuple[float, float]]:
    """The middle of the dot of each company, by its key."""
    centres = {}
    key = None
    for tag, attributes in page.tags:
        if tag == "a" and attributes.get("class", "").split()[:1] == ["dot"]:
            key = attributes["href"][1:]
        elif tag == "circle" and attributes.get("class") == "core" and key:
            centres[key] = (float(attributes["cx"]), float(attributes["cy"]))
            key = None
    return centres


def seats_on_the_map() -> dict[str, tuple[float, float]]:
    """The latitude and longitude of each seat that the lists of page/geo/
    place, by its key."""
    lists = places.read_lists()
    points = {
        row["key"]: places.point_of(row, lists) for row in COPY.rows("company_seats")
    }
    return {key: point[:2] for key, point in points.items() if point}


def test_a_company_with_a_seat_stands_near_it_on_the_map_of_its_floor(page):
    seats = seats_on_the_map()
    keys = {row["key"] for row in COPY.rows("companies")}
    assert set(seats) <= keys
    floors = {row["key"]: row["floor"] for row in COPY.rows("company_floors")}
    index = {floor: number for number, (floor, _) in enumerate(FLOORS)}
    centres = dot_centres(page)
    east_edge = stack.LEFT + stack.SHIFT + stack.MAP_WIDTH
    for key in keys:
        x, y = centres[key]
        floor_top = stack.sheet_top(index[floors[key]])
        if key in seats:
            seat = stack.lay(index[floors[key]], *stack.map_point(*seats[key]))
            # A crowd of one city spreads around it, never by more than this
            assert abs(x - seat[0]) < 40 and abs(y - seat[1]) < 25, key
        else:
            # Under "No seat yet", right of the map of its floor
            assert x > east_edge and floor_top < y < floor_top + stack.GAP, key


def test_every_floor_shows_the_map_of_the_world_on_its_sheet(page):
    lands = [
        attributes
        for tag, attributes in page.tags
        if tag == "path" and attributes.get("class") == "land"
    ]
    assert [land["clip-path"] for land in lands] == [
        f"url(#edge-{floor})" for floor, _ in reversed(FLOORS)
    ]
    # The same coast lines on every floor, one sheet lower each time
    assert len({land["d"].count("M") for land in lands}) == 1
    assert not [tag for tag, _ in page.tags if tag == "use"]


def test_a_wire_shows_where_it_comes_from_and_whether_the_deal_is_final(page):
    for wire in parts(page, "wire"):
        names = wire["class"].split()
        assert ("filing" in names) == wire["href"].startswith("#deal-")
        assert ("listed" in names) == wire["href"].startswith("#earlier-")


def test_dots_of_one_city_stand_apart_around_it():
    # Three companies at one seat: the first takes the seat, the others the
    # first free places around it
    one = stack.spread([("a", 100, 50), ("b", 100, 50), ("c", 100, 50)])
    assert one["a"] == (100, 50)
    assert one == stack.spread([("a", 100, 50), ("b", 100, 50), ("c", 100, 50)])
    for first, second in [("a", "b"), ("a", "c"), ("b", "c")]:
        (x1, y1), (x2, y2) = one[first], one[second]
        assert ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5 >= stack.ROOM


def test_a_company_without_a_floor_stands_under_not_placed_yet():
    floors = stack.floor_list(["cik-1", "cik-2"], {"cik-1": "money"})
    assert floors[-1] == (stack.UNPLACED, NOT_PLACED)
    svg = "\n".join(
        stack.world_svg(
            ["cik-1", "cik-2"],
            {"cik-1": "money"},
            {"cik-1": "One", "cik-2": "Two"},
            [],
            {"cik-1": [], "cik-2": []},
            {"cik-1": {"lat": 47.6, "lon": -122.1, "place": "Redmond, WA"}},
        )
    )
    assert 'href="#cik-2" class="dot is-cik-2 of-floor-unplaced"' in svg
    assert 'href="#floor-unplaced"' in svg
    assert stack.floor_list(["cik-1"], {"cik-1": "money"}) == list(FLOORS)


def test_every_class_of_a_selection_names_a_panel(page):
    """The script lights the parts whose classes name the selected panel."""
    ids = panel_ids(page)
    named = {
        name.split("-", 1)[1]
        for _, attributes in page.tags
        for name in attributes.get("class", "").split()
        if name.startswith(("is-", "of-")) and name != "is-shown"
    }
    assert named <= ids


# The panels


def test_every_floor_company_and_deal_has_a_panel(page):
    ids = panel_ids(page)
    keys = {row["key"] for row in COPY.rows("companies")}
    deals = {"deal-" + row["deal"] for row in COPY.rows("deals")}
    listed = {"earlier-" + row["deal"] for row in listed_deals()}
    floors = {f"floor-{floor}" for floor, _ in FLOORS}
    flows = {
        name.removeprefix("of-")
        for wire in parts(page, "wire")
        for name in wire["class"].split()
        if name.startswith("of-flow-")
    }
    assert flows
    assert ids == {"overview"} | floors | flows | keys | deals | listed


def test_every_link_to_a_panel_finds_it(page):
    ids = panel_ids(page) | page.ids
    targets = [href[1:] for _, href in page.links if href and href.startswith("#")]
    assert targets
    assert [target for target in targets if target not in ids] == []


def test_the_panel_of_a_deal_of_a_filing_links_each_filing_to_the_sec(page):
    html = build.build_explorer(COPY)
    rows = COPY.rows("deal_filings")
    deal = rows[0]["deal"]
    start = html.index(f'<section class="panel" id="deal-{deal}"')
    panel = html[start : html.index("</section>", start)]
    for row in rows:
        if row["deal"] == deal:
            assert f"/{row['accession'].replace('-', '')}/" in panel


def test_the_panel_of_a_company_names_its_seat_and_where_it_comes_from():
    html = build.build_explorer(COPY)
    rows = {row["key"]: row for row in COPY.rows("company_seats")}
    on_map = seats_on_the_map()
    for key in {row["key"] for row in COPY.rows("companies")}:
        text = check.panel_text(html, key)
        row = rows.get(key)
        if row and row["by"] == "SEC":
            assert "from the SEC's record of its business address" in text, key
        elif row:
            assert "placed by Claude." in text and row["why"] in text, key
        assert ("No seat yet" in text) == (key not in on_map), key


def test_the_check_finds_a_panel_that_does_not_name_its_seat():
    html = build.build_explorer(COPY)
    rule = check.SEATS_PATH.read_text()
    assert check.seats_match(COPY, rule, html)[0]
    wrong = html.replace("from the SEC's record of its business address", "", 1)
    ok, detail = check.seats_match(COPY, rule, wrong)
    assert not ok and "the panel does not say" in detail


def test_the_panel_of_a_deal_of_a_list_links_the_list_and_its_row(page):
    deal = listed_deals()[0]["deal"]
    assert ("Its row on Earlier deals", f"earlier.html#deal-{deal}") in page.links


def test_the_amount_reads_as_people_say_it():
    fact = {"amount": Decimal(51300000000), "unit": "USD", "stated": "up to"}
    assert explorer.big_amount(fact) == "Up to $51.3 billion"
    fact = {"amount": Decimal(450800000), "unit": "EUR", "stated": "exact"}
    assert explorer.big_amount(fact) == "450,800,000 EUR"
    assert explorer.big_amount({"amount": None}) == "No amount stated"


# The tiles


def test_the_tiles_show_the_twelve_newest_deals_of_filings(page):
    """Newest first by the day of their first filing, and by deal within a day."""
    deals = sorted(COPY.rows("deals"), key=lambda row: row["deal"])
    deals.sort(key=lambda row: row["first_day"], reverse=True)
    tiles = [
        attributes["class"].split()[1]
        for tag, attributes in page.tags
        if tag == "li" and attributes.get("class", "").startswith("tile ")
    ]
    assert tiles == ["is-deal-" + row["deal"] for row in deals[:12]]
    for row in deals[:12]:
        assert f"#deal-{row['deal']}" in [href for _, href in page.links]


# The rules of the script (spec 015, criterion 7)


def test_the_start_screen_runs_its_own_script_and_carries_its_policy(page):
    assert check.nothing_fetched(page, with_script="explorer.js")[0]
    assert check.script_rules(page, SCRIPT, "explorer.js")[0]
    # Without the allowance of spec 015, the script and the policy are refused
    ok, detail = check.nothing_fetched(page)
    assert not ok and "<script>" in detail


def test_the_check_finds_a_style_that_the_policy_does_not_allow(page):
    html = build.build_explorer(COPY).replace("--ground: #151412;", "--ground: #000;")
    ok, detail = check.script_rules(check.Page(html), SCRIPT, "explorer.js")
    assert not ok and "the policy is" in detail


def test_the_check_finds_a_word_or_an_address_in_the_script(page):
    for text, problem in [
        ("fetch(location.href);", "'fetch'"),
        ("var x = document.cookie;", "'cookie'"),
        ("el.innerHTML = x;", "'innerHTML'"),
        ("import('./x.js');", "'import'"),
        ("new Function('a');", "'Function('"),
        ('var a = "https://example.com";', "an address"),
    ]:
        ok, detail = check.script_rules(page, SCRIPT + text, "explorer.js")
        assert not ok and problem in detail, text


def test_the_check_allows_one_script_of_the_site_and_parts_of_the_page_only():
    policy = '<meta http-equiv="Content-Security-Policy" content="x">'
    script = '<script src="explorer.js"></script>'
    for html, problem in [
        (policy + script + script, "<script>"),
        (policy + '<script src="other.js"></script>', "<script>"),
        (policy + '<script src="explorer.js" async></script>', "<script>"),
        ('<meta http-equiv="refresh" content="0">', "http-equiv in <meta>"),
        ('<svg><path fill="url(other.svg#p)"/></svg>', "url( in fill of <path>"),
    ]:
        ok, detail = check.nothing_fetched(check.Page(html), with_script="explorer.js")
        assert not ok and problem in detail, html
    picture = '<svg><path fill="url(#plate)"/></svg>'
    assert check.nothing_fetched(check.Page(policy + script + picture), "explorer.js")[
        0
    ]
