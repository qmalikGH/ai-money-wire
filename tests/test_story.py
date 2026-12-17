"""Tests of the start page (spec 018): page/story.py and the rules of its script page/site/story.js.

The page gets a few made-up values here, not the tables: what it holds does not
depend on the day. The data of the page are tested in tests/test_story_data.py,
its numbers in tests/test_check_story.py. The rules below are written here
once more, as the spec says them, and not taken from page/check.py, which
checks the committed page by them.
"""

import base64
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from page import story

SITE = Path(story.__file__).parent / "site"
# A name that would end the block of data, start a script or open a comment
HOSTILE = '</script><script>alert("x")</script><!-- & \' <b>'
DATA = {"asof": "2026-12-16", "companies": [{"name": HOSTILE}], "total": 1.5}
# What a script of the site may not hold (spec 015, criterion 7), and no address
NOT_IN_SCRIPT = [
    "fetch",
    "XMLHttpRequest",
    "WebSocket",
    "EventSource",
    "sendBeacon",
    "import",
    "eval",
    "Function(",
    "innerHTML",
    "outerHTML",
    "insertAdjacentHTML",
    "document.write",
    "cookie",
    "localStorage",
    "sessionStorage",
    "indexedDB",
]
ADDRESS = re.compile(r"://|www\.|https?:", re.IGNORECASE)
# The tags of the page. One that is not here, such as <img>, <link>, <iframe>
# or <form>, could load something or send something
TAGS = {
    *("html", "head", "meta", "title", "style", "body", "main", "canvas", "script"),
    *("header", "nav", "section", "aside", "div", "dialog", "noscript", "button"),
    *("h1", "h2", "p", "a", "b", "em", "span", "ol", "ul", "li"),
}


class Tags(HTMLParser):
    """Every tag of a page with its attributes, and the links inside <noscript>."""

    def __init__(self, html: str):
        super().__init__()
        self.tags: list[tuple[str, dict]] = []
        self.without_script: list[str] = []
        self.in_noscript = False
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag == "noscript":
            self.in_noscript = True
        elif tag == "a" and self.in_noscript:
            self.without_script.append(dict(attrs)["href"])

    def handle_endtag(self, tag):
        if tag == "noscript":
            self.in_noscript = False

    def named(self, tag: str) -> list[dict]:
        return [attributes for name, attributes in self.tags if name == tag]

    def ids(self) -> list[str]:
        return [attributes["id"] for _, attributes in self.tags if "id" in attributes]


@pytest.fixture(scope="module")
def html() -> str:
    return story.story_page(DATA)


@pytest.fixture(scope="module")
def page(html) -> Tags:
    return Tags(html)


@pytest.fixture(scope="module")
def script() -> str:
    return (SITE / story.SCRIPT).read_text(encoding="utf-8")


# The policy and the style


def test_the_policy_allows_the_script_the_font_and_the_one_style_block(html, page):
    style = re.search(r"<style>(.*?)</style>", html, re.DOTALL).group(1)
    digest = base64.b64encode(hashlib.sha256(style.encode()).digest()).decode()
    expected = (
        f"default-src 'none'; script-src 'self'; style-src 'sha256-{digest}'; "
        "font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'"
    )
    policies = [
        meta["content"]
        for meta in page.named("meta")
        if meta.get("http-equiv") == "Content-Security-Policy"
    ]
    assert policies == [expected]
    assert len(page.named("style")) == 1
    # A policy counts from where it stands, so it comes before the style
    assert html.index("Content-Security-Policy") < html.index("<style>")


def test_the_style_holds_one_address_the_font_of_the_site():
    addresses = re.findall(r"url\(([^)]*)\)", story.STYLE, re.IGNORECASE)
    assert addresses == [story.FONT]
    assert (SITE / story.FONT).is_file()
    assert story.STYLE.count("@font-face") == 1
    assert "@import" not in story.STYLE
    assert not ADDRESS.search(story.STYLE)


def test_no_tag_carries_a_style_or_code(page):
    for tag, attributes in page.tags:
        assert "style" not in attributes, tag
        assert not [name for name in attributes if name.startswith("on")], tag


# What the page loads and where it leads


def test_the_page_runs_its_one_script_and_holds_one_block_of_data(page):
    assert page.named("script") == [
        {"type": "application/json", "id": story.DATA_ID},
        {"src": story.SCRIPT},
    ]


def test_the_page_has_no_tag_that_loads_or_sends_something(page):
    assert {tag for tag, _ in page.tags} <= TAGS


def test_the_page_leads_to_the_report_and_to_both_notices(page, script):
    # The notices stand under "Legal"; Explore links to the report, and the
    # script writes that link
    links = [a["href"] for a in page.named("a")]
    assert {"legal.html", "privacy.html"} <= set(links)
    assert all(re.fullmatch(r"[a-z]+\.html", href) for href in links)
    assert "legal" in page.ids()
    assert "report.html" in script


def test_without_a_script_the_page_names_the_report_and_both_notices(page):
    assert {"report.html", "legal.html", "privacy.html"} <= set(page.without_script)


# The parts that the prototype did not have: the title, "Legal" and "All deals"


def test_the_title_names_the_site_and_its_question(html):
    assert re.findall(r"<title>(.*?)</title>", html) == [
        "AI Money Wire: who pays for the AI boom?"
    ]


def test_legal_stands_beside_sources_and_opens_both_notices(html, script):
    header = re.search(r"<header>(.*?)</header>", html, re.DOTALL).group(1)
    buttons = re.findall(r'<button id="(\w+)"[^>]*>([^<]*)</button>', header)
    assert buttons == [("asof", ""), ("src", "Sources"), ("law", "Legal")]
    dialog = re.search(r'<dialog id="legal"[^>]*>(.*?)</dialog>', html, re.DOTALL)
    assert re.findall(r'<a href="([^"]+)">([^<]+)</a>', dialog.group(1)) == [
        ("legal.html", "Legal notice"),
        ("privacy.html", "Privacy notice"),
    ]
    assert "<p>Nothing here is investment advice.</p>" in dialog.group(1)
    # A click on "Legal" opens it, and the keys of the chapters rest while it
    # is open. Pytest runs no script (spec 018, decision 3), so this is text
    assert "q('#law'))$('legal').showModal()" in script
    assert "$('legal').open" in script


def test_the_card_of_explore_ends_with_all_deals_in_every_state(script):
    # Every state of the card is written by one call, which ends with the link
    assert script.count("fill($('card'),") == 1
    last = "el('p',{class:'all'},el('a',{href:'report.html'},'All deals')));"
    assert re.search(r"fill\(\$\('card'\),[^;]*" + re.escape(last), script)


def test_the_line_all_deals_makes_the_card_at_most_20_pixels_taller():
    # The card stands at the bottom and grows upwards by the line. 29 pixels
    # more made it cover the sentence in a window of 1280 by 720 (the
    # verification of 2026-12-17); 20 leave it clear there
    rule = re.search(
        r"aside \.all \{ margin: ([^;]+); font-size: (\d+)px; \}", story.STYLE
    )
    margins = [int(value.removesuffix("px")) for value in rule.group(1).split()]
    top, bottom = margins[0], margins[2 if len(margins) > 2 else 0]
    line = float(re.search(r"font: 15px/([\d.]+) Inter", story.STYLE).group(1))
    assert top + int(rule.group(2)) * line + bottom <= 20


# The block of data


def test_no_value_can_end_the_block_of_data_early(html):
    start = f'<script type="application/json" id="{story.DATA_ID}">'
    block = html.split(start, 1)[1].split("</script>", 1)[0]
    assert json.loads(block) == DATA
    assert "<" not in block
    # And the name stands nowhere else in the page
    assert html.count("alert(") == 1


# The script


def test_the_script_holds_no_forbidden_word_and_no_address(script):
    lowered = script.lower()
    assert [word for word in NOT_IN_SCRIPT if word.lower() in lowered] == []
    assert not ADDRESS.search(script)


def test_every_part_of_the_page_that_the_script_reads_is_there(page, script):
    read = set(re.findall(r"(?:\$|getElementById)\([\"']([\w-]+)[\"']\)", script))
    selectors = re.findall(r"[\"']#([a-z][\w-]*)[\"']\)", script)
    # A colour such as #ff5a36 is no part of the page
    read |= {name for name in selectors if not re.fullmatch(r"[0-9a-f]{6}", name)}
    # A few parts are made by the script itself, such as the list of companies
    made = set(re.findall(r"\bid: ?[\"']([\w-]+)[\"']", script))
    assert story.DATA_ID in read
    assert len(read) > 20
    assert read - made - set(page.ids()) == set()


def test_every_id_stands_once(page):
    assert len(page.ids()) == len(set(page.ids()))


def test_the_script_names_no_company(script):
    # Every name and number comes from the data of the day
    for name in ("OpenAI", "Anthropic", "Oracle", "SoftBank", "Nvidia", "SB Energy"):
        assert name not in script


def test_no_sum_that_rounds_to_nothing_is_written_as_0_or_none(script):
    # A company or a pair can pay less than half a million dollars, which the
    # data round to 0 (contract of package 018, amendment 4). Every sum of a
    # company, a layer or a country goes through amount(), which then writes
    # "less than" the step of the rounding, and no share is made of 0 by 0
    assert re.findall(r"money\(\w+\.(?:rec|pay)\)", script) == []
    assert not re.search(r"\[1\]/\w+\.(?:rec|pay)", script)
    steps = (
        "{company:'less than $1 m',group:'less than $10 m',abroad:'less than $100 m'}"
    )
    assert f"const LESS={steps};" in script
    for written in [
        # a company, a layer or a country, in the sentence and in the card
        "x[side]?money(x[side]):x[side==='rec'?'tp':'tr']?x.less:'none'",
        # a partner in the list of the card, and a country in the table of USA
        "l.usd?el('em',null,money(l.usd)):el('em',{class:'less'},LESS.company)",
        "v?money(v):LESS.abroad",
    ]:
        assert written in script


# The other corrections asked for after the first verification, on 2026-12-17,
# each as the code that makes it. Pytest runs no script (spec 018, decision 3),
# so they stand here as text: none of them can go without this list changing
CORRECTIONS = {
    # spec 018, In scope 5: a frame can carry a time from before the click
    "the camera's progress stays within 0 and 1": (
        "const q=cam?Math.max(0,Math.min(1,(now-cam.t)/cam.d)):1"
    ),
    # the names of the layers stand in a picture of their own
    "the ground is drawn again once the font has come": (
        "document.fonts?.ready.then(()=>{key='';wake()})"
    ),
    "chapter 5 writes the names of a round only in 90 pixels or more": (
        "say=beside-small*7<90?0:beside"
    ),
    "one company not shown in chapter 3 is written in the singular": (
        "${D.new.out.length===1?'its':'their'} first money here"
    ),
    "a company without a layer is new in chapter 3, not of another layer": (
        "q.f==='unplaced'?'new here, not placed on a layer yet'"
    ),
    "a round with more payers than chapter 5 names ends in others": (
        "const others=said.more?[...said.others,'others']:said.others"
    ),
}


@pytest.mark.parametrize("code", CORRECTIONS.values(), ids=CORRECTIONS.keys())
def test_the_script_holds_the_correction(script, code):
    assert code in script
