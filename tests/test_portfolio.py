"""Tests of the published start page, portfolio/build.py (spec 024).

They build the page from the committed files, as the workflow "Page" does, and
count its numbers again from the tables in data/ and from the story page, whose
own numbers page/check_story.py counts. No test expects a number of one day, so
a new filing day changes nothing here. Pytest runs no script: what the page
does in a browser is tried by hand with portfolio/smoke.py.
"""

import base64
import csv
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

import pytest

from portfolio import build, explorer

ROOT = Path(__file__).parent.parent
SITE = ROOT / "page/site"
ADDRESS = "https://qmalikgh.github.io/ai-money-wire/"
# The kinds of deal the start page ranks: orders and financing
ORDER, FINANCING = "ord", "inv"


def table(name: str) -> dict[str, dict]:
    with (ROOT / "data" / f"{name}.csv").open(encoding="utf-8") as file:
        return {row["accession"]: row for row in csv.DictReader(file)}


def data_in(html: str, name: str) -> dict:
    """The block of data of a page with this id."""
    found = re.findall(rf'id="{name}">(.*?)</script>', html, re.DOTALL)
    assert len(found) == 1
    return json.loads(found[0])


def number_of(address: str) -> str:
    """The number of a filing at the SEC, from the address of its index page."""
    return address.split("/")[-1].removesuffix("-index.htm")


@pytest.fixture(scope="module")
def page() -> str:
    return build.build()


@pytest.fixture(scope="module")
def data(page) -> dict:
    return data_in(page, "data")


@pytest.fixture(scope="module")
def story() -> dict:
    return data_in((SITE / "index.html").read_text(), "story-data")


@pytest.fixture(scope="module")
def frame(page) -> str:
    """The 3D explorer, which the script of the page puts into a frame."""
    coded = re.search(r'<template id="atlas">([^<]+)</template>', page)
    return base64.b64decode(coded[1]).decode()


# The numbers


@pytest.mark.parametrize("group", [ORDER, FINANCING])
def test_every_order_and_financing_of_the_story_is_ranked_once(data, story, group):
    def rows(source):
        return sorted(
            (deal["by"], deal["to"], deal["usd"], deal["day"], deal["src"])
            for deal in source
            if deal["g"] == group
        )

    assert rows(data["deals"]) == rows(story["list"])
    assert rows(data["deals"])


def test_the_ranked_deals_add_up_to_the_total_of_the_story(data, story):
    assert {deal["g"] for deal in data["deals"]} == {ORDER, FINANCING}
    assert len(data["deals"]) == story["deals"]
    added = sum(Decimal(str(deal["usd"])) for deal in data["deals"])
    # The data round each deal, so the sum may differ by the last digit of each
    assert abs(added - Decimal(str(story["total"]))) < Decimal("0.05")


def test_a_deal_from_a_filing_has_the_label_and_the_quote_of_its_filing(data):
    answers, fields = table("answers"), table("fields")
    filed = [deal for deal in data["deals"] if deal["from"] == "filing"]
    assert filed
    for deal in filed:
        number = number_of(deal["src"])
        assert deal["label"] == answers[number]["label"]
        assert deal["quote"] == fields[number]["amount_quote"]


def test_the_matched_filings_are_those_with_a_quote_that_was_found(data):
    filings = table("filings")
    found = {
        number
        for number, answer in table("answers").items()
        if answer["label"] in ("yes", "borderline") and answer["quote_check"] == "found"
    }
    shown = [number_of(filing["src"]) for filing in data["filings"]]
    assert sorted(shown) == sorted(found)
    assert data["matched"] == len(found)
    for number, filing in zip(shown, data["filings"]):
        assert filing["day"] == filings[number]["day"]
        assert filing["company"] == filings[number]["company"]
    days = [filing["day"] for filing in data["filings"]]
    assert days == sorted(days, reverse=True)


def test_every_deal_from_filings_is_listed_once_the_newest_day_first(data):
    filings = table("filings")
    with (ROOT / "data/deal_filings.csv").open(encoding="utf-8") as file:
        deal_of = {row["accession"]: row["deal"] for row in csv.DictReader(file)}
    in_deals = set(deal_of)
    listed = [deal_of[number_of(deal["src"])] for deal in data["news"]]
    assert sorted(listed) == sorted(set(deal_of.values()))
    days = [deal["day"] for deal in data["news"]]
    assert days == sorted(days, reverse=True)
    assert days[0] == max(filings[number]["day"] for number in in_deals)


def test_the_filings_read_are_those_that_the_model_answered(data):
    filings = table("filings")
    days = [filings[number]["day"] for number in table("answers")]
    read = {day: count for day, count, _ in data["proof"]["days"]}
    assert read == {day: days.count(day) for day in set(days)}
    assert data["proof"]["read"] == len(days)


def test_the_page_names_the_source_of_its_exchange_rates(page):
    """Spec 025, item 9: the ECB may be reused if it is named."""
    link = '<a href="https://www.ecb.europa.eu/'
    assert "reference rate of the European Central Bank</a>" in page and link in page


# The build stops where its source changed


def test_the_build_stops_when_the_story_no_longer_fits():
    source = (SITE / "index.html").read_text()
    script = (SITE / "story.js").read_text()
    changed = script.replace("setView(calm ? 'world' : 'city');", "setView('city');")
    assert changed != script
    with pytest.raises(ValueError, match="Explorer source changed"):
        explorer.adapt(source, changed)


def test_nothing_of_the_template_is_left_open(page):
    assert not re.search(r"\{\{[A-Z]+\}\}|FONT_URL", page)


# What the page may run, load and link to (docs/design.md, "Rules that stay")


def blocks(html: str, tag: str) -> list[str]:
    found = re.findall(rf"<{tag}([^>]*)>(.*?)</{tag}>", html, re.DOTALL)
    return [text for kind, text in found if "application/json" not in kind]


def checksum(text: str) -> str:
    digest = hashlib.sha256(text.encode()).digest()
    return f"'sha256-{base64.b64encode(digest).decode()}'"


def test_the_policy_names_every_script_and_style_and_no_address(page, frame):
    found = re.findall(
        r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', page
    )
    assert len(found) == 1
    # It stands before everything it must hold back
    assert page.index("Content-Security-Policy") < page.index("<style")
    rules = dict(rule.strip().split(" ", 1) for rule in found[0].split(";"))
    for name, tag in (("script-src", "script"), ("style-src", "style")):
        wanted = [checksum(text) for text in blocks(page, tag) + blocks(frame, tag)]
        assert rules.pop(name).split() == wanted
    # Without a rule of its own, the default holds: no connection, no picture
    assert rules == {
        "default-src": "'none'",
        "style-src-attr": "'unsafe-inline'",
        "font-src": "data:",
        "base-uri": "https://qmalikgh.github.io",
        "form-action": "'none'",
    }


def test_the_page_and_its_frame_load_nothing(page, frame):
    for html in (page, frame):
        assert not re.search(r"<(?:link|img|object|embed|audio|video)\b", html)
        assert not re.search(r"<(?:script|iframe)[^>]*\ssrc=", html)
        styles = "".join(blocks(html, "style"))
        assert set(re.findall(r"url\(\"?([^\",)]{5})", styles)) == {"data:"}


def test_the_foot_links_to_the_other_pages_of_the_site(page):
    foot = re.search(r"<footer.*?</footer>", page, re.DOTALL)[0]
    linked = re.findall(re.escape(ADDRESS) + r'([^"]+)"', foot)
    assert linked == ["filings.html", "earlier.html", "legal.html", "privacy.html"]
    # The legal notice is written when the page is published
    assert all((SITE / name).is_file() for name in linked if name != "legal.html")
