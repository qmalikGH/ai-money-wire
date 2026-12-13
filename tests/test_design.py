"""Tests of package 013: the map, the new sections and their check (spec 013).

None of them sends a request. The last ones read the committed page and the
data files of this repository, as page.check does.
"""

from decimal import Decimal

from collector.files import write_rows
from deals.files import (
    COMPANY_COLUMNS,
    DEAL_COLUMNS,
    DEAL_FILING_COLUMNS,
    EARLIER_NAME_COLUMNS,
)
from page import build, check, check_design, overview
from page import map as deal_map

EARLIER_COLUMNS = [
    "deal",
    "list",
    "announced",
    "provider",
    "buyer",
    "financiers",
    "kind",
    "amount_usd",
    "status",
    "also_in",
    "sec_sources",
]
ALL_FIELDS = ("other_party", "who_pays", "kind", "amount", "status")


def earlier_deal(deal, provider="", buyer="", financiers="", **values):
    row = dict.fromkeys(EARLIER_COLUMNS, "")
    row |= {"deal": deal, "list": "ledger", "announced": "2026-01-01"}
    row |= {"provider": provider, "buyer": buyer, "financiers": financiers}
    row |= {"kind": "cloud_services", "amount_usd": "1000000000", "status": "binding"}
    return row | values


def write_names(folder, names):
    """Each name a company of its own, keyed by its name."""
    write_rows(
        [{"value": name, "names": name} for name in names],
        folder / "earlier-names.csv",
        EARLIER_NAME_COLUMNS,
    )
    write_rows(
        [{"name": n, "key": f"name-{n}", "shown": n, "by": "name"} for n in names],
        folder / "companies.csv",
        COMPANY_COLUMNS,
    )


def fact(deal, payer, receiver, amount, kind="capacity", status="definitive", **more):
    return {
        "deal": deal,
        "day": more.get("day", "2026-12-01"),
        "kind": kind,
        "status": status,
        "stated": "exact" if amount is not None else "",
        "amount": None if amount is None else Decimal(amount),
        "unit": more.get("unit", "USD") if amount is not None else "",
        "payer": payer,
        "receiver": receiver,
        "address": f"#deal-{deal}",
        "from_filing": more.get("from_filing", True),
        "companies": f"{payer} and {receiver}",
    }


# Who pays whom


def test_in_an_earlier_deal_the_buyer_pays_the_provider(tmp_path):
    write_names(tmp_path, ["Cloud", "Lab", "Bank"])
    path = tmp_path / "deals.csv"
    write_rows(
        [
            earlier_deal("a", provider="Cloud", buyer="Lab", financiers="Bank"),
            # No buyer: the first financier pays the provider
            earlier_deal("b", provider="Lab", financiers="Bank"),
            # No provider: the first financier pays the buyer
            earlier_deal("c", buyer="Lab", financiers="Bank"),
            # A side that names no company: no payer
            earlier_deal("d", provider="Cloud", buyer="Various buyers"),
            # Superseded deals are not drawn at all
            earlier_deal("e", provider="Cloud", buyer="Lab", status="superseded"),
        ],
        path,
        EARLIER_COLUMNS,
    )

    facts = {f["deal"]: f for f in deal_map.earlier_facts(path, tmp_path)}

    assert (facts["a"]["payer"], facts["a"]["receiver"]) == ("name-Lab", "name-Cloud")
    assert (facts["b"]["payer"], facts["b"]["receiver"]) == ("name-Bank", "name-Lab")
    assert (facts["c"]["payer"], facts["c"]["receiver"]) == ("name-Bank", "name-Lab")
    assert facts["d"]["payer"] is None
    assert "e" not in facts
    assert facts["a"]["address"] == "earlier.html#deal-a"
    assert facts["a"]["kind"] == "cloud services"


def write_deal(folder, filings):
    """One deal with these filings: (accession, day, filer, other_party)."""
    write_rows(
        [
            {"deal": "d1", "companies": "Alpha and Beta", "filings": len(filings)}
            | {"first_day": filings[0][1], "last_day": filings[-1][1]}
        ],
        folder / "deals.csv",
        DEAL_COLUMNS,
    )
    write_rows(
        [
            {"deal": "d1", "accession": a, "day": d, "filer": f, "other_party": o}
            for a, d, f, o in filings
        ],
        folder / "deal-filings.csv",
        DEAL_FILING_COLUMNS,
    )


def stored(who_pays="the filer", amount="5000000", unit="USD", kind="equity"):
    return {
        "other_party": "Beta",
        "who_pays": who_pays,
        "kind": kind,
        "amount_stated": "exact",
        "amount": amount,
        "amount_unit": unit,
        "status": "definitive",
    }


def test_a_deal_in_filings_takes_the_facts_of_its_newest_filing_with_fields(tmp_path):
    write_deal(
        tmp_path,
        [
            ("f1", "2026-12-01", "key-alpha", "key-beta"),
            ("f2", "2026-12-03", "key-beta", "key-alpha"),
            ("f3", "2026-12-05", "key-alpha", "key-beta"),
        ],
    )
    # The newest filing f3 has no fields yet, so f2 counts. Its filer is Beta,
    # and the other party pays: Alpha pays Beta
    fields = {"f1": stored(amount="1"), "f2": stored("the other party", "7000000")}

    (deal,) = deal_map.deal_facts(fields, ALL_FIELDS, tmp_path)

    assert (deal["payer"], deal["receiver"]) == ("key-alpha", "key-beta")
    assert deal["amount"] == Decimal(7000000) and deal["unit"] == "USD"
    assert deal["day"] == "2026-12-01"
    assert deal["address"] == "#deal-d1"


def test_a_field_the_page_does_not_show_counts_as_not_given(tmp_path):
    write_deal(tmp_path, [("f1", "2026-12-01", "key-alpha", "key-beta")])
    fields = {"f1": stored()}

    (deal,) = deal_map.deal_facts(fields, ("other_party", "kind"), tmp_path)

    assert deal["payer"] is None and deal["amount"] is None
    assert deal["kind"] == "equity" and deal["status"] == ""


# The map


def test_the_map_shows_the_companies_with_the_most_dollars_and_joins_arrows():
    facts = [
        fact("1", "A", "B", "500", day="2026-01-01"),
        fact("2", "A", "B", "300", kind="equity", status="not binding"),
        fact("3", "B", "A", "100", from_filing=False),
        fact("4", "C", "D", "50"),
        fact("5", "E", "F", "10"),
        # No dollars: E and F still count, after the others
        fact("6", "G", "H", None),
    ]

    companies = deal_map.largest_companies(facts, count=4)
    arrows = deal_map.arrows(facts, companies)

    assert companies == ["A", "B", "C", "D"]
    assert [(a["payer"], a["receiver"]) for a in arrows] == [
        ("A", "B"),
        ("B", "A"),
        ("C", "D"),
    ]
    first = arrows[0]
    assert first["usd"] == 800 and len(first["deals"]) == 2
    # Colour and line of the largest deal, deal 1
    assert first["largest"]["deal"] == "1"
    assert first["group"] == "capacity" and first["final"]
    assert not first["from_lists"] and arrows[1]["from_lists"]


def test_the_kinds_and_statuses_of_both_sources_have_their_colours_and_lines():
    assert deal_map.kind_group("capacity") == "capacity"
    assert deal_map.kind_group("cloud services") == "capacity"
    assert deal_map.kind_group("chip purchase") == "hardware"
    assert deal_map.kind_group("compute equity") == "money"
    assert deal_map.kind_group("project finance") == "money"
    assert deal_map.kind_group("M&A") == "other"
    assert deal_map.kind_group("") == "other"
    assert deal_map.is_final("change to an earlier agreement")
    assert deal_map.is_final("confirmed")
    assert not deal_map.is_final("framework")
    assert not deal_map.is_final("not binding")


def test_amounts_are_written_short_on_the_map():
    assert deal_map.short_dollars(Decimal(300000000000)) == "$300B"
    assert deal_map.short_dollars(Decimal(14200000000)) == "$14.2B"
    assert deal_map.short_dollars(Decimal(7000000000)) == "$7B"
    assert deal_map.short_dollars(Decimal(450000000)) == "$450M"
    assert deal_map.short_dollars(Decimal(25000)) == "$25K"
    assert deal_map.short_dollars(Decimal(900)) == "$900"


def drawn_map(facts):
    return deal_map.build_map(facts)


def test_the_picture_has_a_link_and_a_title_for_each_arrow_and_fetches_nothing():
    facts = [
        fact("1", "A", "B", "500000000"),
        fact("2", "B", "A", "20000000", status="not binding"),
        fact("3", "A", "C", "40", unit="MW"),
    ]
    names = {"A": "Alpha <Corp>", "B": "Beta", "C": "Gamma"}
    html = "\n".join(deal_map.map_svg(drawn_map(facts), names))
    page = check.Page(html)

    assert check.nothing_fetched(page)[0]
    assert sorted(page.boxes) == ["Alpha <Corp>", "Beta", "Gamma"]
    arrows = {arrow["href"]: arrow for arrow in page.arrows}
    assert arrows["#deal-1"]["title"].startswith(
        "Alpha <Corp> pays Beta: 500,000,000 USD"
    )
    assert arrows["#deal-1"]["text"].strip() == "$500M"
    assert not arrows["#deal-1"]["dashed"] and arrows["#deal-2"]["dashed"]
    # An amount in another unit stands as it is
    assert arrows["#deal-3"]["text"].strip() == "40 MW"
    assert "<polygon" in html and "marker" not in html and "url(" not in html


def test_a_map_without_deals_is_an_empty_picture():
    html = "\n".join(deal_map.map_svg(drawn_map([]), {}))
    assert html.startswith("<svg") and html.endswith("</svg>")


# The sections


def test_the_line_under_the_map_says_whether_a_deal_comes_from_a_filing():
    lists_only = drawn_map([fact("1", "A", "B", "5", from_filing=False)])
    with_filing = drawn_map([fact("1", "A", "B", "5"), fact("2", "B", "A", "1")])

    assert "None of them comes from a filing yet" in overview.map_note(lists_only)
    assert "1 deals in 1 arrows" in overview.map_note(lists_only)
    assert "2 of the 2 deals come from filings." in overview.map_note(with_filing)


def test_the_newest_and_the_largest_deals_are_chosen_and_ordered():
    facts = [
        fact(str(n), "A", "B", str(n * 10), day=f"2026-12-{n:02d}")
        for n in range(1, 11)
    ]
    facts.append(fact("x", "A", "B", "7", unit="EUR", day="2026-12-11"))

    assert [f["deal"] for f in overview.newest_deals(facts)] == [
        "x",
        "10",
        "9",
        "8",
        "7",
        "6",
        "5",
    ]
    # An amount in euros is not counted with the dollars
    assert [f["deal"] for f in overview.largest_deals(facts)] == [
        "10",
        "9",
        "8",
        "7",
        "6",
        "5",
        "4",
        "3",
    ]
    assert overview.bar_width(Decimal(50), Decimal(100)) == "50.0"
    assert overview.bar_width(Decimal(0), Decimal(100)) == "1.0"


def test_a_filled_bar_for_a_final_deal_and_an_outlined_one_otherwise():
    facts = [fact("1", "A", "B", "9"), fact("2", "A", "B", "5", status="not binding")]
    html = "\n".join(overview.largest_part(facts))

    assert 'class="bar capacity final"' in html
    assert 'class="bar capacity"' in html


# The check


def test_the_check_finds_parts_of_a_picture_that_fetch():
    for html, problem in [
        ('<svg><use href="https://example.com/a.svg#x"/></svg>', "<use>"),
        ('<svg><image href="https://example.com/a.png"/></svg>', "<image>"),
        ('<svg><g href="x"></g></svg>', "href in <g>"),
        ('<svg><a xlink:href="x">a</a></svg>', "xlink:href in <a>"),
        ('<a href="other.html#x">a</a>', "the link 'other.html#x'"),
    ]:
        ok, detail = check.nothing_fetched(check.Page(html))
        assert not ok and problem in detail, html


def test_the_check_finds_a_link_to_a_part_that_is_not_there():
    one = check.Page('<p id="here">a</p><a href="#here">a</a><a href="#gone">b</a>')
    two = check.Page('<a href="index.html#here">c</a><a href="index.html#away">d</a>')

    ok, detail = check.links_to_parts({"index.html": one, "earlier.html": two})

    assert not ok
    assert "'#gone' on index.html" in detail
    assert "'index.html#away' on earlier.html" in detail
    assert "'#here'" not in detail


def committed():
    html = build.PAGE_PATH.read_text()
    deals = check_design.filing_deals(check.stored_fields(), check.shown_fields())
    return html, deals


def test_the_check_finds_an_arrow_with_the_wrong_colour_or_line():
    html, deals = committed()
    all_deals = deals + check_design.listed_deals()
    assert check_design.map_matches(check.Page(html), all_deals)[0]

    recoloured = html.replace('stroke="#1D4ED8"', 'stroke="#B4480E"', 1)
    assert not check_design.map_matches(check.Page(recoloured), all_deals)[0]
    # The first arrow is dashed already, so the second one becomes dashed
    first = html.index('stroke-width="')
    second = html.index('stroke-width="', first + 1)
    dashed = html[:second] + 'stroke-dasharray="1 1" ' + html[second:]
    assert not check_design.map_matches(check.Page(dashed), all_deals)[0]


def test_the_check_finds_a_wrong_tile_or_bar():
    html, deals = committed()
    rows = sum(1 for _ in deals)
    assert check_design.largest_match(html, deals)[0]

    outlined = html.replace(' final" style=', '" style=', 1)
    assert not check_design.largest_match(outlined, deals)[0]
    ok, detail = check_design.tiles_match(check.Page(html), deals[1:], 1, rows)
    assert not ok and "Deals in filings since" in detail


def test_the_page_leaves_out_what_the_spec_leaves_out():
    assert check_design.left_out(check.Page(build.PAGE_PATH.read_text()))[0]
    page = check.Page("<p>One loop on this map: a pays b.</p>")
    assert not check_design.left_out(page)[0]
