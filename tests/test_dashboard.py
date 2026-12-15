"""Tests of the start page, the report that Q asked for on 2026-12-14:
page/dashboard.py, the details of page/details.py and the rules of its script
page/site/dashboard.js in page/check.py.

The report is built from the copy of the tables in data/. What it must hold is
counted here again from the tables and from its own data block, not with the
code that builds it. The tests of the details came over from the tests of the
start screen of spec 015, which was removed on 2026-12-14.
"""

import json
import re
from decimal import Decimal
from pathlib import Path

import pytest
from test_extraction import COPY

from deals.floors import FLOORS, NOT_PLACED
from page import build, check, dashboard, details, places, stack

SCRIPT_PATH = Path(build.FOLDER) / "site" / "dashboard.js"
# The scripts of the library of the map, which run before the page's own
LIBRARIES = check.LIBRARIES["index.html"]
# The one address in the data block: the map file of the site (spec 016)
MAP_SOURCE = "pmtiles://map/world.pmtiles"
# The statuses that make a deal final, as the page "About the data" says it
FINAL_WORDS = {"definitive", "change to an earlier agreement", "binding", "confirmed"}
LIST_PAGES = {
    "https://www.regardsofwallstreet.com/data/ai-deals",
    "https://carbonneutraldatacenter.com/tracker",
}


@pytest.fixture(scope="module")
def html() -> str:
    return build.build_dashboard(COPY)


@pytest.fixture(scope="module")
def data(html) -> dict:
    block = re.search(
        r'<script type="application/json" id="dashboard-data">(.*?)</script>',
        html,
        re.DOTALL,
    )
    return json.loads(block.group(1))


def panel(html: str, panel_id: str) -> str:
    """The HTML of one hidden detail, or "" when there is none."""
    found = re.search(
        rf'<section class="panel" id="{re.escape(panel_id)}".*?</section>',
        html,
        re.DOTALL,
    )
    return found.group(0) if found else ""


def fact(
    deal="1", status="definitive", payer="a", receiver="b", amount="5", unit="USD"
):
    return {
        "deal": deal,
        "status": status,
        "payer": payer,
        "receiver": receiver,
        "amount": Decimal(amount) if amount is not None else None,
        "unit": unit,
    }


# The sums of money


def test_a_deal_counts_in_the_sums_only_when_final_with_both_sides_and_dollars():
    assert dashboard.counts_in_sums(fact())
    assert dashboard.counts_in_sums(fact(status="change to an earlier agreement"))
    assert not dashboard.counts_in_sums(fact(status="planned"))
    assert not dashboard.counts_in_sums(fact(status="not binding"))
    assert not dashboard.counts_in_sums(fact(payer=None, receiver=None))
    assert not dashboard.counts_in_sums(fact(amount=None, unit=""))
    assert not dashboard.counts_in_sums(fact(unit="EUR"))


def test_the_sums_of_a_company_add_its_final_deals_on_each_side():
    facts = [
        fact("1", payer="a", receiver="b", amount="10"),
        fact("2", payer="a", receiver="c", amount="5"),
        fact("3", payer="c", receiver="b", amount="2"),
        fact("4", status="planned", payer="a", receiver="b", amount="100"),
        fact("5", payer=None, receiver=None, amount="900"),
    ]
    sums = dashboard.company_sums(facts)
    assert sums["a"] == {"receives": Decimal(0), "pays": Decimal(15)}
    assert sums["b"] == {"receives": Decimal(12), "pays": Decimal(0)}
    assert sums["c"] == {"receives": Decimal(5), "pays": Decimal(2)}


def test_the_data_marks_the_deals_that_count_as_the_rule_says(data):
    for deal in data["deals"]:
        wanted = (
            deal["status"] in FINAL_WORDS
            and deal["payer"] is not None
            and deal["receiver"] is not None
            and deal["usd"] is not None
        )
        assert deal["sum"] == wanted, deal["id"]
        assert deal["final"] == (deal["status"] in FINAL_WORDS), deal["id"]


def test_the_sums_from_the_data_are_the_sums_of_the_build(data):
    """The script adds up the deals of the data block; the same sums come out
    of company_sums over the facts of the build."""
    added: dict[str, dict[str, Decimal]] = {}
    for deal in data["deals"]:
        if not deal["sum"]:
            continue
        for key, side in ((deal["receiver"], "receives"), (deal["payer"], "pays")):
            entry = added.setdefault(key, {"receives": Decimal(0), "pays": Decimal(0)})
            entry[side] += Decimal(str(deal["usd"]))
    facts = build.page_data(COPY)["facts"] + build.earlier_facts(COPY)
    assert added == dashboard.company_sums(facts)


def test_every_deal_of_the_tables_is_in_the_data_once(data):
    ids = [deal["id"] for deal in data["deals"]]
    assert len(ids) == len(set(ids))
    filings = {"deal-" + row["deal"] for row in COPY.rows("deals")}
    listed = {
        "earlier-" + row["deal"]: row
        for row in COPY.rows("earlier_deals")
        if row["status"] != "superseded"
    }
    assert set(ids) == filings | set(listed)
    for deal in data["deals"]:
        if deal["id"] in listed:
            amount = listed[deal["id"]]["amount_usd"]
            assert deal["usd"] == (float(amount) if amount else None), deal["id"]


def test_every_company_of_the_tables_is_in_the_data_with_its_floor(data):
    floors = {row["key"]: row["floor"] for row in COPY.rows("company_floors")}
    keys = {row["key"] for row in COPY.rows("companies")}
    companies = {company["key"]: company for company in data["companies"]}
    assert set(companies) == keys
    for key, company in companies.items():
        assert company["floor"] == floors.get(key, "unplaced"), key


# The details and their sources


def test_every_deal_has_a_detail_that_links_to_its_source(html, data):
    for deal in data["deals"]:
        text = panel(html, deal["id"])
        assert text, deal["id"]
        if deal["filing"]:
            assert "https://www.sec.gov/Archives/edgar/data/" in text, deal["id"]
        else:
            assert any(address in text for address in LIST_PAGES), deal["id"]


def test_the_detail_of_a_deal_of_a_filing_links_each_filing_to_the_sec(html):
    rows = COPY.rows("deal_filings")
    deal = rows[0]["deal"]
    text = panel(html, f"deal-{deal}")
    for row in rows:
        if row["deal"] == deal:
            assert f"/{row['accession'].replace('-', '')}/" in text


def test_the_detail_of_a_deal_of_a_list_links_the_list_and_its_row(html):
    deal = [row for row in COPY.rows("earlier_deals") if row["status"] != "superseded"]
    assert ("Its row on Earlier deals", f"earlier.html#deal-{deal[0]['deal']}") in (
        check.Page(html).links
    )


def test_every_link_to_a_detail_or_a_part_of_the_page_finds_it(html):
    page = check.Page(html)
    targets = [href[1:] for _, href in page.links if href and href.startswith("#")]
    assert targets
    assert [target for target in targets if target not in page.ids] == []


def test_the_amount_reads_as_people_say_it():
    fact = {"amount": Decimal(51300000000), "unit": "USD", "stated": "up to"}
    assert details.big_amount(fact) == "Up to $51.3 billion"
    fact = {"amount": Decimal(450800000), "unit": "EUR", "stated": "exact"}
    assert details.big_amount(fact) == "450,800,000 EUR"
    assert details.big_amount({"amount": None}) == "No amount stated"


def test_a_company_without_a_floor_stands_on_not_placed_yet():
    floors = stack.floor_list(["cik-1", "cik-2"], {"cik-1": "money"})
    assert floors[-1] == (stack.UNPLACED, NOT_PLACED)
    assert stack.floor_list(["cik-1"], {"cik-1": "money"}) == list(FLOORS)


def test_every_company_and_floor_has_a_detail(html, data):
    for company in data["companies"]:
        assert panel(html, company["key"]), company["key"]
    for floor in data["floors"]:
        assert panel(html, "floor-" + floor["id"]), floor["id"]


def test_a_company_without_a_point_is_not_on_the_map_and_its_detail_says_so(html, data):
    assert "No seat yet" not in html
    for company in data["companies"]:
        if company["x"] is None:
            assert "so it is not on the map" in panel(html, company["key"])


def test_the_detail_of_a_company_names_its_seat_and_where_it_comes_from(html):
    rows = {row["key"]: row for row in COPY.rows("company_seats")}
    lists = places.read_lists()
    for key in {row["key"] for row in COPY.rows("companies")}:
        text = check.panel_text(html, key)
        row = rows.get(key)
        if row and row["by"] == "SEC":
            assert "from the SEC's record of its business address" in text, key
        elif row:
            assert "placed by Claude." in text and row["why"] in text, key
        on_map = bool(row and places.point_of(row, lists))
        assert ("so it is not on the map." in text) == (not on_map), key


def test_the_check_finds_a_detail_that_does_not_name_its_seat(html):
    rule = check.SEATS_PATH.read_text()
    assert check.seats_match(COPY, rule, html)[0]
    wrong = html.replace("from the SEC's record of its business address", "", 1)
    ok, detail = check.seats_match(COPY, rule, wrong)
    assert not ok and "the panel does not say" in detail


# The map


def test_every_point_of_the_map_lies_on_the_map(data):
    width, height = data["map"]["width"], data["map"]["height"]
    for company in data["companies"]:
        if company["x"] is not None:
            assert 0 <= company["x"] <= width and 0 <= company["y"] <= height
    dots = re.findall(r"M([\d.]+) ([\d.]+)h0", dashboard.land_dots())
    assert len(dots) > 3000
    assert all(0 <= float(x) <= width and 0 <= float(y) <= height for x, y in dots)


def test_the_projection_puts_known_places_where_they_belong():
    new_york = dashboard.map_point(40.7, -74.0)
    london = dashboard.map_point(51.5, -0.1)
    sydney = dashboard.map_point(-33.9, 151.2)
    assert new_york[0] < london[0] < sydney[0]
    assert london[1] < new_york[1] < sydney[1]
    # The middle of the map is the meridian of Greenwich at the equator
    assert dashboard.map_point(0, 0)[0] == dashboard.MAP_WIDTH / 2


# The rules of the page and its script


def test_the_report_runs_its_own_script_and_loads_nothing_else(html):
    page = check.Page(html)
    assert check.nothing_fetched(page, "dashboard.js", "dashboard-data", LIBRARIES)[0]
    assert check.script_rules(
        page, SCRIPT_PATH.read_text(), "dashboard.js", "dashboard-data", LIBRARIES
    )[0]
    # Without the allowance, the script, the policy and the data are refused
    ok, detail = check.nothing_fetched(page)
    assert not ok and "<script>" in detail
    # Without the library, its scripts are refused
    ok, detail = check.nothing_fetched(page, "dashboard.js", "dashboard-data")
    assert not ok and "<script>" in detail


def test_the_policy_allows_the_map_from_the_site_and_nothing_else(html):
    """Spec 016: the helper of the map and the connections for its parts and
    letters, each from the site's own address; no other server, nothing
    inline, no eval."""
    page = check.Page(html)
    policies = [
        attributes["content"]
        for tag, attributes in page.tags
        if tag == "meta" and attributes.get("http-equiv") == "Content-Security-Policy"
    ]
    assert policies == [check.POLICY.format(style=check.style_hash(page.style))]
    parts = dict(part.split(" ", 1) for part in policies[0].split("; "))
    assert (
        parts["worker-src"] == parts["connect-src"] == parts["script-src"] == "'self'"
    )
    assert "unsafe" not in policies[0] and "*" not in policies[0]


def test_the_check_refuses_a_script_of_the_library_out_of_place(html):
    first, second = LIBRARIES
    moved = html.replace(f'<script src="{first}"></script>\n', "", 1).replace(
        '<script src="dashboard.js"></script>',
        f'<script src="dashboard.js"></script>\n<script src="{first}"></script>',
    )
    twice = html.replace(
        f'<script src="{second}"></script>',
        f'<script src="{second}"></script><script src="{second}"></script>',
    )
    other = html.replace(f'src="{second}"', 'src="vendor/other.js"')
    script = SCRIPT_PATH.read_text()
    for changed in (moved, twice, other):
        assert changed != html
        ok, detail = check.script_rules(
            check.Page(changed), script, "dashboard.js", "dashboard-data", LIBRARIES
        )
        assert not ok and "the scripts are" in detail
    for changed in (twice, other):
        page = check.Page(changed)
        ok, detail = check.nothing_fetched(
            page, "dashboard.js", "dashboard-data", LIBRARIES
        )
        assert not ok and "<script>" in detail


def test_the_check_refuses_a_second_block_of_data_or_a_data_block_that_runs(html):
    for changed in [
        html.replace(
            "<script src=",
            '<script type="application/json" id="dashboard-data">{}</script><script src=',
        ),
        html.replace('type="application/json" ', ""),
    ]:
        assert not check.nothing_fetched(
            check.Page(changed), "dashboard.js", "dashboard-data", LIBRARIES
        )[0]


def test_the_check_finds_a_style_that_the_policy_does_not_allow(html):
    changed = check.Page(html.replace("--ground: #151412;", "--ground: #000;", 1))
    script = SCRIPT_PATH.read_text()
    ok, detail = check.script_rules(
        changed, script, "dashboard.js", "dashboard-data", LIBRARIES
    )
    assert not ok and "the policy is" in detail


def test_the_check_finds_a_word_or_an_address_in_the_script(html):
    page = check.Page(html)
    script = SCRIPT_PATH.read_text()
    for text, problem in [
        ("fetch(location.href);", "'fetch'"),
        ("var x = document.cookie;", "'cookie'"),
        ("el.innerHTML = x;", "'innerHTML'"),
        ("import('./x.js');", "'import'"),
        ("new Function('a');", "'Function('"),
        ('var a = "https://example.com";', "an address"),
    ]:
        ok, detail = check.script_rules(
            page, script + text, "dashboard.js", "dashboard-data", LIBRARIES
        )
        assert not ok and problem in detail, text


def test_the_check_allows_one_script_of_the_site_and_parts_of_the_page_only():
    policy = '<meta http-equiv="Content-Security-Policy" content="x">'
    script = '<script src="dashboard.js"></script>'
    for html, problem in [
        (policy + script + script, "<script>"),
        (policy + '<script src="other.js"></script>', "<script>"),
        (policy + '<script src="dashboard.js" async></script>', "<script>"),
        ('<meta http-equiv="refresh" content="0">', "http-equiv in <meta>"),
        ('<svg><path fill="url(other.svg#p)"/></svg>', "url( in fill of <path>"),
    ]:
        ok, detail = check.nothing_fetched(check.Page(html), "dashboard.js")
        assert not ok and problem in detail, html
    picture = '<svg><path fill="url(#plate)"/></svg>'
    assert check.nothing_fetched(check.Page(policy + script + picture), "dashboard.js")[
        0
    ]


def test_the_data_block_holds_no_address_and_cannot_end_early(html, data):
    """One address only: the map file of the site, in the style of the map,
    which the library reads through its own protocol (spec 016)."""
    block = html.split('id="dashboard-data">')[1].split("</script>")[0]
    assert "<" not in block
    assert block.count(MAP_SOURCE) == 1
    assert data["map"]["style"]["sources"]["osm"]["url"] == MAP_SOURCE
    assert not check.ADDRESS.search(block.replace(MAP_SOURCE, ""))
    assert data["read"]["filings"] == sum(data["read"]["forms"].values())


def test_every_part_that_the_script_fills_is_in_the_page(html):
    """The ids that the script reads with $("...") are in the page."""
    page = check.Page(html)
    wanted = set(re.findall(r'\$\("([\w-]+)"\)', SCRIPT_PATH.read_text()))
    assert wanted
    assert wanted <= page.ids, sorted(wanted - page.ids)


def test_the_page_has_no_style_attribute_and_no_button_of_its_own(html):
    page = check.Page(html)
    assert not [tag for tag, attributes in page.tags if "style" in attributes]
    assert not [tag for tag, _ in page.tags if tag == "button"]
