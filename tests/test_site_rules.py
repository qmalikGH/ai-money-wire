"""Tests of the rules that page/check.py holds a page with a script to, and of
the list of the files that are not ours, page/vendor.csv.

They came over from the tests of the report of 2026-12-14 and of its map, which
were removed (spec 024, part B), and run on the committed story page now.
"""

import hashlib

import pytest

from page import build, check, frame, moved

SITE = check.SITE_FOLDER
SCRIPT, DATA = check.SCRIPTS["index.html"]
FONT, ICON = check.FONTS["index.html"], check.ICONS["index.html"]


@pytest.fixture(scope="module")
def html() -> str:
    return build.STORY_PATH.read_text()


@pytest.fixture(scope="module")
def script() -> str:
    return (SITE / SCRIPT).read_text()


def fetched(html: str) -> tuple[bool, str]:
    return check.nothing_fetched(check.Page(html), SCRIPT, DATA, FONT, ICON)


def test_the_page_runs_its_own_script_and_loads_nothing_else(html, script):
    assert fetched(html)[0]
    assert check.script_rules(check.Page(html), script, SCRIPT, DATA)[0]
    # Without the allowance, the script, the policy and the data are refused
    ok, detail = check.nothing_fetched(check.Page(html))
    assert not ok and "<script>" in detail


def test_the_check_refuses_a_second_script_or_block_of_data(html, script):
    own = f'<script src="{SCRIPT}"></script>'
    assert own in html
    for changed in (
        html.replace(own, own + own),
        html.replace(own, '<script src="other.js"></script>' + own),
        html.replace(
            own, f'<script type="application/json" id="{DATA}"></script>{own}'
        ),
        html.replace('type="application/json" ', ""),
    ):
        assert changed != html
        ok, detail = check.script_rules(check.Page(changed), script, SCRIPT, DATA)
        assert not ok and "the scripts are" in detail
        ok, detail = fetched(changed)
        assert not ok and "<script>" in detail


def test_the_check_finds_a_style_that_the_policy_does_not_allow(html, script):
    changed = check.Page(html.replace("<style>", "<style>b { color: red; }", 1))
    ok, detail = check.script_rules(changed, script, SCRIPT, DATA)
    assert not ok and "the policy is" in detail


def test_the_check_finds_a_word_or_an_address_in_the_script(html, script):
    page = check.Page(html)
    for text, problem in [
        ("fetch(location.href);", "'fetch'"),
        ("var x = document.cookie;", "'cookie'"),
        ("el.innerHTML = x;", "'innerHTML'"),
        ("import('./x.js');", "'import'"),
        ("new Function('a');", "'Function('"),
        ('var a = "https://example.com";', "an address"),
    ]:
        ok, detail = check.script_rules(page, script + text, SCRIPT, DATA)
        assert not ok and problem in detail, text


def test_the_check_allows_one_script_of_the_site_and_parts_of_the_page_only():
    policy = '<meta http-equiv="Content-Security-Policy" content="x">'
    own = '<script src="story.js"></script>'
    for html, problem in [
        (policy + own + own, "<script>"),
        (policy + '<script src="other.js"></script>', "<script>"),
        (policy + '<script src="story.js" async></script>', "<script>"),
        ('<meta http-equiv="refresh" content="0">', "http-equiv in <meta>"),
        ('<svg><path fill="url(other.svg#p)"/></svg>', "url( in fill of <path>"),
    ]:
        ok, detail = check.nothing_fetched(check.Page(html), "story.js")
        assert not ok and problem in detail, html
    picture = '<svg><path fill="url(#plate)"/></svg>'
    assert check.nothing_fetched(check.Page(policy + own + picture), "story.js")[0]


# The small page at the address of the report (spec 024, decision 6)


def test_the_old_address_of_the_report_leads_to_the_pages_that_are_left():
    page = check.Page(moved.moved_page())
    links = dict(page.links)
    assert links["The start page"] == frame.HOME_PAGE
    assert links["All filings"] == frame.FILINGS_PAGE
    assert "This page is gone" in page.text
    assert not [tag for tag, _ in page.tags if tag == "script"]
    assert check.nothing_fetched(page)[0]


def test_every_page_that_a_page_of_the_site_links_to_is_there():
    there = {path.name for path in SITE.glob("*.html")} | {check.LEGAL_PAGE}
    for path in SITE.glob("*.html"):
        for _, href in check.Page(path.read_text()).links:
            if not href.startswith("https://"):
                assert href.partition("#")[0] in there | {""}, (path.name, href)


# The files that are not ours


def row(site, path: str) -> dict:
    return {
        "path": path,
        "source": "https://example.com/",
        "version": "1",
        "licence": "MIT",
        "sha256": hashlib.sha256((site / path).read_bytes()).hexdigest(),
    }


@pytest.fixture
def small_site(tmp_path) -> list[dict]:
    (tmp_path / "fonts").mkdir()
    (tmp_path / "fonts" / "a.woff2").write_bytes(b"\x00\x01")
    (tmp_path / "fonts" / "b.txt").write_text("one")
    return [row(tmp_path, "fonts/a.woff2"), row(tmp_path, "fonts/b.txt")]


def test_the_committed_files_are_those_of_the_list():
    rows = check.read_csv(check.VENDOR_PATH)
    assert list(rows[0]) == check.VENDOR_HEADER
    ok, detail = check.vendor_files(rows)
    assert ok, detail


def test_the_check_finds_a_file_that_is_not_as_listed(tmp_path, small_site):
    assert check.vendor_files(small_site, tmp_path)[0]
    (tmp_path / "fonts" / "b.txt").write_text("two")
    (tmp_path / "fonts" / "extra.txt").write_text("three")
    rows = [
        *small_site,
        row(tmp_path, "fonts/extra.txt") | {"path": "fonts/gone.txt"},
        {**small_site[0], "licence": ""},
    ]
    ok, detail = check.vendor_files(rows, tmp_path)
    assert not ok
    assert "fonts/b.txt has another checksum" in detail
    assert "fonts/extra.txt is not in the list" in detail
    assert "fonts/gone.txt is missing" in detail
    assert "fonts/a.woff2 is listed twice" in detail
    assert "fonts/a.woff2 lacks its source, version or licence" in detail


def test_the_check_finds_a_listed_file_outside_the_folder(tmp_path, small_site):
    (tmp_path / "index.html").write_text("page")
    rows = [*small_site, row(tmp_path, "index.html")]
    ok, detail = check.vendor_files(rows, tmp_path)
    assert not ok and "index.html is in no folder of the list" in detail
