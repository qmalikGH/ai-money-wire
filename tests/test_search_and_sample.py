"""Tests for reading the search results, the groups and the random samples."""

import pytest

from source_check import sample, search
from source_check.crosscheck import eight_k_filings, items_on_index_page


def hit(accession="0000000001-26-000001", form="8-K", items=("1.01", "9.01")):
    return {
        "_id": f"{accession}:document1.htm",
        "_source": {
            "root_forms": ["8-K"],
            "form": form,
            "file_date": "2026-11-03",
            "file_type": "8-K",
            "ciks": ["0000000123"],
            "display_names": ["Example Corp  (EXMP)  (CIK 0000000123)"],
            "items": list(items),
        },
    }


# Reading the search


def test_a_hit_becomes_one_row():
    assert search.hit_to_row(hit()) == {
        "accession": "0000000001-26-000001",
        "document": "document1.htm",
        "document_type": "8-K",
        "form": "8-K",
        "filed": "2026-11-03",
        "cik": "123",
        "company": "Example Corp",
        "items": "1.01 9.01",
    }


def test_a_hit_outside_november_is_refused():
    outside = hit()
    outside["_source"]["file_date"] = "2026-12-01"
    with pytest.raises(ValueError, match="outside November"):
        search.hit_to_row(outside)


def test_the_page_address_puts_the_phrase_in_quotes():
    address = search.page_address('"artificial intelligence"', 200)
    assert "q=%22artificial%20intelligence%22" in address
    assert address.endswith("&from=200")


# Groups


@pytest.mark.parametrize(
    "items, group",
    [
        ("1.01 2.02 9.01", "A"),
        ("2.02 7.01 9.01", "C"),
        ("7.01 9.01", "B"),
        ("8.01", "B"),
        ("5.02 9.01", "D"),
        ("", "D"),
    ],
)
def test_each_filing_belongs_to_one_group(items, group):
    assert sample.group_of(items) == group


# Samples


def made_up_filings():
    filings = {}
    for number in range(60):
        items = "1.01" if number < 20 else "8.01"
        accession = f"0000000001-26-{number:06d}"
        filings[accession] = {
            "accession": accession,
            "items": items,
            "form": "8-K",
            "filed": f"2026-11-{1 + number % 5:02d}",
            "cik": "1",
            "company": "Example Corp",
        }
    return filings


def test_the_sample_is_the_same_when_drawn_again_in_any_order():
    filings = made_up_filings()
    reversed_filings = dict(reversed(list(filings.items())))
    assert sample.draw(filings) == sample.draw(reversed_filings)


def test_the_labelling_set_holds_group_a_and_40_of_group_b():
    rows = sample.labelling_set(made_up_filings())
    groups = [row["group"] for row in rows]
    assert groups.count("A") == 20
    assert groups.count("B") == 40
    for_q = [row for row in rows if row["for_q"] == "yes"]
    assert [row["group"] for row in for_q].count("A") == 10
    assert [row["group"] for row in for_q].count("B") == 5


# Cross-check


def test_the_daily_index_gives_each_8k_of_the_day_once():
    index = (
        "8-K   Example Corp    123   20261106   edgar/data/123/0000000001-26-000001.txt\n"
        "8-K   Partner Corp    456   20261106   edgar/data/456/0000000001-26-000001.txt\n"
        "8-K/A Other Corp      789   20261106   edgar/data/789/0000000002-26-000002.txt\n"
        "10-Q  Example Corp    123   20261106   edgar/data/123/0000000003-26-000003.txt\n"
        "8-K   Late Corp       111   20261105   edgar/data/111/0000000004-26-000004.txt\n"
    )
    assert eight_k_filings(index, "2026-11-06") == {
        "0000000001-26-000001": ("8-K", "123"),
        "0000000002-26-000002": ("8-K/A", "789"),
    }


def test_the_items_are_read_from_the_index_page():
    page = (
        '<div class="infoHead">Items</div>\n'
        '   <div class="info">Item 1.01: Entry into a Material Definitive Agreement'
        "<br />Item 9.01: Financial Statements and Exhibits<br /></div>"
    )
    assert items_on_index_page(page) == ["1.01", "9.01"]
