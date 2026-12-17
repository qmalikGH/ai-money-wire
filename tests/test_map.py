"""Tests of the map of the report (spec 016): the reader of the map file
page/maptiles.py, the style page/mapstyle.py, the files of page/vendor.csv,
and the lines of page/check.py for the map.

The map file is read once for the tests here, in about two seconds.
"""

import hashlib
import json
import re

import pytest
from test_extraction import COPY

from extraction import check as extraction_check
from page import build, check, dashboard, mapstyle, maptiles

SITE = check.SITE_FOLDER
MAP_PATH = SITE / check.MAP_FILE
# The layers of the map file whose names the style shows
NAMED_LAYERS = {"places", "water"}


@pytest.fixture(scope="module")
def features() -> list[tuple[str, str, dict]]:
    return list(maptiles.features(MAP_PATH))


@pytest.fixture(scope="module")
def html() -> str:
    return build.build_dashboard(COPY)


def number(value: int) -> bytes:
    """A number in 7-bit groups, as Protocol Buffers write it."""
    out = b""
    while value >= 0x80:
        out += bytes([value & 0x7F | 0x80])
        value >>= 7
    return out + bytes([value])


def message(*parts: tuple[int, int | bytes]) -> bytes:
    """A message of Protocol Buffers from its fields: number and value."""
    out = b""
    for field, value in parts:
        if isinstance(value, int):
            out += number(field << 3) + number(value)
        else:
            out += number(field << 3 | 2) + number(len(value)) + value
    return out


# The reader of the map file


def test_a_number_is_read_with_the_place_where_the_next_one_starts():
    data = bytes([0x96, 0x01, 0x05])
    assert maptiles.varint(data, 0) == (150, 2)
    assert maptiles.varint(data, 2) == (5, 3)


def test_the_fields_of_a_message_are_read_by_number():
    assert list(maptiles.fields(message((1, 150), (2, b"ab")))) == [
        (1, 150),
        (2, b"ab"),
    ]


def test_a_value_is_text_a_whole_number_or_a_truth():
    assert maptiles.value_of(message((1, b"Lyon"))) == "Lyon"
    # A whole number with a sign is written in zigzag: 3 stands for -2
    assert maptiles.value_of(message((6, 3))) == -2
    assert maptiles.value_of(message((7, 1))) is True


def test_a_layer_of_a_tile_gives_its_features_with_their_properties():
    point = message((2, bytes([0, 0])), (3, 1))
    layer = message(
        (1, b"places"), (2, point), (3, b"name"), (4, message((1, b"Lyon")))
    )
    assert list(maptiles.layer_features(layer)) == [
        ("places", "Point", {"name": "Lyon"})
    ]


def test_the_reader_opens_only_an_archive_of_pmtiles_3():
    with pytest.raises(ValueError, match="PMTiles"):
        maptiles.header(b"not a map" + bytes(200))


def test_the_map_file_is_cut_to_zoom_6_and_names_its_source(features):
    head = maptiles.header(MAP_PATH.read_bytes()[: maptiles.HEADER_SIZE])
    assert (head["min_zoom"], head["max_zoom"]) == (0, 6)
    assert "OpenStreetMap" in json.loads(maptiles.metadata(MAP_PATH))["attribution"]
    assert mapstyle.BASEMAP_LAYERS <= {layer for layer, _, _ in features}


# The style


def test_every_layer_of_the_style_draws_a_layer_of_the_map_file(features):
    style = mapstyle.map_style()
    drawn = {
        layer["source-layer"] for layer in style["layers"] if "source-layer" in layer
    }
    assert drawn == mapstyle.BASEMAP_LAYERS
    assert drawn <= {layer for layer, _, _ in features}
    assert {layer.get("source", mapstyle.SOURCE) for layer in style["layers"]} == {
        mapstyle.SOURCE
    }


def test_every_address_of_the_style_is_a_file_of_the_site():
    style = mapstyle.map_style()
    source = style["sources"][mapstyle.SOURCE]["url"]
    protocol, _, path = source.partition("://")
    assert protocol == "pmtiles" and (SITE / path).is_file()
    # No other address: the letters are read from a folder of the site
    assert not check.ADDRESS.search(json.dumps(style).replace(source, ""))
    fonts = {
        font
        for layer in style["layers"]
        for font in layer.get("layout", {}).get("text-font", [])
    }
    # The names of the companies, which the script adds
    fonts.add(mapstyle.MEDIUM)
    for font in fonts:
        for letters in mapstyle.GLYPH_RANGES:
            path = style["glyphs"].format(fontstack=font, range=letters)
            assert (SITE / path).is_file(), path


def test_the_files_the_page_runs_are_the_files_the_check_allows():
    assert dashboard.VENDOR_SCRIPTS == check.LIBRARIES["report.html"]
    listed = {row["path"] for row in check.read_csv(check.VENDOR_PATH)}
    assert {*dashboard.VENDOR_SCRIPTS, dashboard.WORKER} <= listed


def test_the_letters_of_every_name_that_the_map_shows_are_on_the_site(features):
    """A name shows in English, or as written where it is in the Latin script;
    countries and states in capitals. A letter outside these ranges MapLibre
    would draw in the device's own font."""
    ranges = [
        tuple(int(end) for end in letters.split("-"))
        for letters in mapstyle.GLYPH_RANGES
    ]
    names = set()
    for layer, kind, properties in features:
        if layer in NAMED_LAYERS and kind == "Point":
            latin = properties.get("script") == "Latin"
            names.add(
                properties.get("name:en")
                or (properties.get("name", "") if latin else "")
            )
    assert len(names) > 1000
    letters = {letter for name in names for letter in name + name.upper()}
    missing = sorted(
        letter
        for letter in letters
        if not any(a <= ord(letter) <= b for a, b in ranges)
    )
    assert missing == []


def test_the_map_is_the_first_page_and_shows_the_companies_at_their_seats(
    html,
):
    assert dashboard.PAGES[0][0] == "map"
    assert '<a class="brand" href="index.html">' in html
    block = re.search(r'id="dashboard-data">(.*?)</script>', html, re.DOTALL)
    companies = json.loads(block.group(1))["companies"]
    on_map = [company for company in companies if company["lon"] is not None]
    assert on_map
    for company in companies:
        # A company has a point on the flat map exactly when it has one here
        assert (company["lon"] is None) == (company["x"] is None), company["key"]
    for company in on_map:
        x, y = dashboard.map_point(company["lat"], company["lon"])
        assert abs(x - company["x"]) < 0.5 and abs(y - company["y"]) < 0.5


# The files of page/vendor.csv


def row(site, path: str) -> dict:
    digest = hashlib.sha256((site / path).read_bytes()).hexdigest()
    return {
        "path": path,
        "source": "s",
        "version": "1",
        "licence": "MIT",
        "sha256": digest,
    }


@pytest.fixture
def small_site(tmp_path) -> list[dict]:
    (tmp_path / "vendor").mkdir()
    (tmp_path / "map").mkdir()
    (tmp_path / "vendor" / "lib.js").write_text("one")
    (tmp_path / "map" / "a.pbf").write_bytes(b"\x00\x01")
    return [row(tmp_path, "vendor/lib.js"), row(tmp_path, "map/a.pbf")]


def test_the_committed_files_are_those_of_the_list():
    rows = check.read_csv(check.VENDOR_PATH)
    assert list(rows[0]) == check.VENDOR_HEADER
    ok, detail = check.vendor_files(rows)
    assert ok, detail


def test_the_check_finds_a_file_that_is_not_as_listed(tmp_path, small_site):
    assert check.vendor_files(small_site, tmp_path)[0]
    (tmp_path / "vendor" / "lib.js").write_text("two")
    (tmp_path / "map" / "extra.txt").write_text("three")
    rows = [
        *small_site,
        row(tmp_path, "map/extra.txt") | {"path": "map/gone.txt"},
        {**small_site[1], "licence": ""},
    ]
    ok, detail = check.vendor_files(rows, tmp_path)
    assert not ok
    assert "vendor/lib.js has another checksum" in detail
    assert "map/extra.txt is not in the list" in detail
    assert "map/gone.txt is missing" in detail
    assert "map/a.pbf is listed twice" in detail
    assert "map/a.pbf lacks its source, version or licence" in detail


def test_the_check_finds_a_listed_file_outside_the_two_folders(tmp_path, small_site):
    (tmp_path / "index.html").write_text("page")
    rows = [*small_site, row(tmp_path, "index.html")]
    ok, detail = check.vendor_files(rows, tmp_path)
    assert not ok and "index.html is in no folder of the list" in detail


# The other lines of the check for the map


def test_the_check_finds_a_map_file_that_is_too_large():
    assert check.map_size()[0]
    ok, detail = check.map_size(MAP_PATH, limit=1000)
    assert not ok and "the map file is larger" in detail


def test_the_check_finds_a_page_or_notice_without_the_source(html):
    notice = (SITE / check.NOTICE).read_text()
    licence = (SITE / check.LICENCE_TEXT).read_text()
    assert check.map_sources_named(check.Page(html), notice, licence)[0]
    unlinked = html.replace(check.OPENSTREETMAP[1], "https://example.com/")
    ok, detail = check.map_sources_named(check.Page(unlinked), notice, licence)
    assert not ok and "the page has no link" in detail
    ok, detail = check.map_sources_named(check.Page(html), "a notice", licence)
    assert not ok and "does not name the licence and its text" in detail
    ok, detail = check.map_sources_named(check.Page(html), notice, "a text")
    assert not ok and "is not the text of the licence" in detail


def test_the_check_finds_a_contact_detail_or_key_in_the_map_texts_and_does_not_say_it():
    address = "ir" + "@company.com"
    key = "sk-" + "ant-api03-" + "x" * 30
    assert check.map_texts_clean({"Lyon", "Rue de la Paix"})[0]
    ok, detail = check.map_texts_clean({"Lyon", "Write to " + address, key})
    assert not ok
    assert "1 with a contact detail" in detail and "1 with a key" in detail
    assert address not in detail and key not in detail


def test_the_search_of_the_repository_leaves_the_map_file_to_page_check():
    path = extraction_check.SEARCHED_IN_ITS_TILES
    assert path == MAP_PATH
    ok, detail = extraction_check.no_contact_details([path])
    assert ok and detail.startswith(
        "1 files (the map file in its tiles, by page.check)"
    )
