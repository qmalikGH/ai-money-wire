"""Tests of the floors of spec 015: the rule, the table and the placements.

No test reaches the database: the tables are a folder of CSV files, and the
placements of the repository are the copy in data/.
"""

from pathlib import Path

import pytest

from database.store import FolderStore, StoreError
from deals import floors
from page import check

REPOSITORY = Path(__file__).parent.parent
COPY = FolderStore(REPOSITORY / "data")

COMPANIES = [
    {"name": "Alpha Corp.", "key": "cik-1", "shown": "Alpha", "by": "Claude"},
    {
        "name": "Alpha Corporation",
        "key": "cik-1",
        "shown": "Alpha",
        "by": "daily index",
    },
    {
        "name": "Beta Inc.",
        "key": "name-beta",
        "shown": "Beta Inc.",
        "by": "daily index",
    },
]


def row(key, floor="chips", why="It makes chips.", by="Claude"):
    return {"key": key, "floor": floor, "why": why, "by": by}


def store_with(tmp_path, placements):
    store = FolderStore(tmp_path / "database")
    store.replace({"companies": COMPANIES, "company_floors": placements})
    return store


def test_every_key_with_one_floor_of_the_rule_and_a_sentence_has_no_problem():
    rows = [row("cik-1"), row("name-beta", "money", "It lends money.")]
    assert floors.problems_of(rows, COMPANIES) == []


@pytest.mark.parametrize(
    ("rows", "problem"),
    [
        ([row("cik-1"), row("name-beta"), row("cik-2")], "cik-2: not a key"),
        ([row("cik-1"), row("name-beta", "robots")], "name-beta: no floor of the rule"),
        ([row("cik-1"), row("name-beta", why="It makes chips")], "not one sentence"),
        ([row("cik-1"), row("name-beta", why="It makes\nchips.")], "not one sentence"),
        ([row("cik-1"), row("name-beta", why=" It makes chips.")], "not one sentence"),
        ([row("cik-1"), row("name-beta", by="model")], "not placed by Claude"),
        ([row("cik-1"), row("name-beta"), row("cik-1")], "cik-1: two rows"),
    ],
)
def test_the_rule_finds_each_kind_of_problem(rows, problem):
    assert any(problem in found for found in floors.problems_of(rows, COMPANIES))


def test_a_company_without_a_row_stands_under_not_placed_yet():
    # A new company of the daily run is no problem: it waits for Claude
    assert floors.problems_of([row("cik-1")], COMPANIES) == []
    found = floors.counts([row("cik-1")], COMPANIES)
    assert found["Chips & hardware"] == 1
    assert found[floors.NOT_PLACED] == 1
    assert sum(found.values()) == 2
    assert list(found)[:7] == [name for _, name in floors.FLOORS]


def test_a_placement_replaces_the_row_of_its_key_and_the_others_stay(tmp_path):
    store = store_with(tmp_path, [row("cik-1"), row("name-beta")])

    floors.place(store, [row("name-beta", "power", "It sells electricity.")])

    assert store.rows("company_floors") == [
        row("cik-1"),
        row("name-beta", "power", "It sells electricity."),
    ]


def test_placing_the_same_file_twice_changes_nothing(tmp_path):
    placements = tmp_path / "placements.csv"
    placements.write_text("key,floor,why\ncik-1,cloud,It rents out computing.\n")
    store = store_with(tmp_path, [])

    floors.place(store, floors.read_placements(placements))
    first = store.path("company_floors").read_bytes()
    floors.place(store, floors.read_placements(placements))

    assert store.path("company_floors").read_bytes() == first
    assert store.rows("company_floors") == [
        row("cik-1", "cloud", "It rents out computing.")
    ]


def test_a_placement_that_breaks_the_rule_writes_nothing(tmp_path):
    store = store_with(tmp_path, [row("cik-1")])

    with pytest.raises(StoreError, match="no floor of the rule"):
        floors.place(store, [row("name-beta", "robots")])

    assert store.rows("company_floors") == [row("cik-1")]


def test_the_rule_names_each_floor_with_its_key():
    rule = check.FLOORS_PATH.read_text()
    for key, name in floors.FLOORS:
        assert f"| {name} | `{key}` |" in rule


def test_the_check_finds_a_floor_the_rule_does_not_name(tmp_path):
    store = store_with(tmp_path, [row("cik-1"), row("name-beta")])
    rule = check.FLOORS_PATH.read_text()
    assert check.floors_match(store, rule) == (
        True,
        "2 companies, each on one of the 7 floors, 0 not placed yet",
    )

    ok, detail = check.floors_match(
        store, rule.replace("| Power & land |", "| Power |")
    )
    assert not ok and "Power & land (power)" in detail


def test_the_check_counts_a_company_without_a_floor(tmp_path):
    # It does not fail, so a new company does not stop the daily run; the
    # line says how many wait, and criterion 1 holds when it says 0
    store = store_with(tmp_path, [row("cik-1")])
    ok, detail = check.floors_match(store, check.FLOORS_PATH.read_text())
    assert ok and detail.endswith("1 not placed yet")


def test_every_placement_of_the_copy_keeps_the_rule():
    rows = COPY.rows("company_floors")
    assert floors.problems_of(rows, COPY.rows("companies")) == []


def test_each_company_placed_on_little_information_is_listed_in_the_rule():
    # docs/floors.md, point 4: where the data say little, the sentence says so,
    # and the company is listed under "Placed on little information"
    rule = check.FLOORS_PATH.read_text()
    listed = rule.split("## Placed on little information")[1].split("\n## ")[0]
    items = [line[2:].split(":")[0] for line in listed.splitlines() if line[:2] == "- "]
    marker = "the data show no other business of it"
    few = [p["why"] for p in COPY.rows("company_floors") if marker in p["why"]]

    assert items and len(items) == len(few)
    for item in items:
        assert [why for why in few if why.startswith(f"{item} ")], item
