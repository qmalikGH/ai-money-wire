"""Tests for package 010, earlier deals from public lists. They need no network."""

import csv
from pathlib import Path

import pytest
from test_extraction import COPY, database

from earlier import check as earlier_check
from earlier import lists, merge, quotes, report, sample, write_checks
from earlier.files import CHECKS_PATH, NUMBERS_PATH, SOURCES_PATH
from page import build
from page import check as page_check
from page.earlier import earlier_page

# The lists


def test_the_copy_says_what_was_left_out_in_plain_words():
    assert lists.left_out_words(("purpose",)) == "the column purpose is"
    assert lists.left_out_words(("notes", "conditions")) == (
        "the columns notes and conditions are"
    )


def test_the_copy_keeps_only_sources_at_sec_gov():
    rows = [
        {
            "id": "a",
            "notes": "left out",
            "sources": "https://www.sec.gov/x.htm https://news.example.com/y",
        }
    ]
    reduced = lists.reduced_rows(rows, ("notes",), "sources")
    assert reduced == [{"id": "a", "sources": "https://www.sec.gov/x.htm"}]


# The merged list


def ledger_row(deal_id: str, announced: str) -> dict:
    return {
        "id": deal_id,
        "announced": announced,
        "providers": "Provider Co",
        "buyers": "Buyer Co",
        "financiers": "",
        "deal_type": "cloud_services",
        "amount_usd": "1000000000",
        "status": "binding",
        "sources": "",
    }


def tracker_row(deal_id: str, date: str) -> dict:
    return {
        "id": deal_id,
        "date": date,
        "company": "Builder Co",
        "investors": "Fund A, Fund B",
        "type": "equity",
        "amountUSD": "500000000",
        "confirmed": "true",
        "source": "",
    }


def test_the_merged_list_holds_each_earlier_deal_once_newest_first():
    ledger = [ledger_row("l-old", "2025-03-01"), ledger_row("l-new", "2026-12-02")]
    tracker = [tracker_row("t-same", "2025-03-02"), tracker_row("t-own", "2026-01-01")]
    merges = [{"ledger_id": "l-old", "tracker_id": "t-same", "reason": "same deal"}]
    deals = merge.earlier_deals(ledger, tracker, merges)
    # l-new is announced on or after the day the page starts, t-same is merged
    assert [d["deal"] for d in deals] == ["t-own", "l-old"]
    assert deals[1]["also_in"] == "tracker"
    assert deals[0]["financiers"] == "Fund A, Fund B"
    assert deals[0]["status"] == "confirmed"


def test_the_sample_is_the_same_whatever_the_order_of_the_deals():
    ids = [f"deal-{n:02}" for n in range(40)]
    assert sample.draw(ids) == sample.draw(list(reversed(ids)))
    assert len(sample.draw(ids)) == 20


# The check of the sample


def test_the_findings_cover_exactly_the_sample_and_match_the_committed_file():
    assert sorted(write_checks.FINDINGS) == sorted(write_checks.sampled_deals())
    with CHECKS_PATH.open(newline="") as file:
        assert list(csv.DictReader(file)) == write_checks.check_rows()


def check_row(outcome: str, **changes) -> dict:
    row = {
        "order": "1",
        "deal": "d",
        "outcome": outcome,
        "address": "https://www.sec.gov/x.txt",
        "accession": "0000000001-26-000001",
        "form": "8-K",
        "filed": "2026-11-02",
        "companies_agree": "yes",
        "amount_agree": "yes",
        "date_agree": "yes",
        "quote": "a quote",
        "note": "",
    }
    if outcome == report.NO_FILING:
        for column in [
            "address",
            "accession",
            "form",
            "filed",
            "companies_agree",
            "amount_agree",
            "date_agree",
            "quote",
        ]:
            row[column] = ""
    return {**row, **changes}


def test_a_well_formed_result_has_no_problem():
    assert earlier_check.check_problems(check_row(report.AGREES)) == []
    assert earlier_check.check_problems(check_row(report.NO_FILING)) == []
    differs = check_row(report.DIFFERS, amount_agree="no")
    assert earlier_check.check_problems(differs) == []


@pytest.mark.parametrize(
    "row",
    [
        check_row(report.AGREES, date_agree="no"),
        check_row(report.DIFFERS),
        check_row(report.NO_FILING, quote="a quote"),
        check_row(report.AGREES, quote=""),
        check_row(report.DIFFERS, amount_agree="maybe"),
    ],
)
def test_a_result_that_does_not_follow_t17_is_a_problem(row):
    assert earlier_check.check_problems(row)


def test_a_quote_is_looked_for_in_every_document_of_a_submission():
    submission = (
        "<SEC-DOCUMENT>\n<DOCUMENT>\n<TYPE>8-K\n<FILENAME>a.htm\n<TEXT>\n"
        "<html><p>Nothing here.</p></html>\n</TEXT>\n</DOCUMENT>\n"
        "<DOCUMENT>\n<TYPE>EX-99.1\n<FILENAME>b.htm\n<TEXT>\n"
        "<html><p>We signed a   $5\nbillion contract.</p></html>\n</TEXT>\n"
        "</DOCUMENT>\n</SEC-DOCUMENT>\n"
    )
    documents = quotes.documents_of("https://www.sec.gov/x.txt", submission.encode())
    assert len(documents) == 2
    found = quotes.quote_is_in("a $5 billion contract", documents)
    assert found
    page = quotes.documents_of("https://www.sec.gov/x/y.htm", b"<p>One  page.</p>")
    assert quotes.quote_is_in("One page.", page)


def test_the_quote_check_writes_nothing_without_the_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(quotes, "CACHE_FOLDER", tmp_path)
    assert quotes.quote_rows([check_row(report.AGREES)]) is None


# T17 and the numbers file


def outcomes(agrees: int, differs: int, no_filing: int = 0) -> list[dict]:
    return (
        [{"outcome": report.AGREES}] * agrees
        + [{"outcome": report.DIFFERS}] * differs
        + [{"outcome": report.NO_FILING}] * no_filing
    )


@pytest.mark.parametrize(
    "agrees, differs, band, shown",
    [
        (18, 2, "90 % or more", True),
        (11, 4, "70 % to 89 %", True),
        # 43 of 48 is 89.6 %: below 90 % before rounding
        (43, 5, "70 % to 89 %", True),
        (7, 3, "70 % to 89 %", True),
        (6, 4, "less than 70 %", False),
        (0, 0, "less than 70 %", False),
    ],
)
def test_the_band_of_t17(agrees, differs, band, shown):
    result = report.t17(outcomes(agrees, differs, no_filing=5))
    assert result["band"] == band
    assert result["shown"] is shown
    assert result["no_filing"] == 5


@pytest.mark.parametrize(
    "amount, text",
    [
        ("", "not stated"),
        ("240000000", "$240 million"),
        ("1000000000", "$1 billion"),
        ("3360000000", "$3.36 billion"),
        ("14200000000", "$14.2 billion"),
        ("664000000000", "$664 billion"),
    ],
)
def test_amounts_read_as_people_read_them(amount, text):
    assert report.amount_text(amount) == text


def test_the_part_t17_is_read_from_its_heading_to_the_next():
    spec = "## A\n\n### T17: a test\n\nThe rule.\n\n### Other\n\nMore.\n"
    assert earlier_check.t17_part(spec) == "### T17: a test\n\nThe rule.\n\n"
    assert earlier_check.t17_part("No such part.") == ""


def test_the_committed_numbers_file_is_what_the_program_writes():
    assert Path(NUMBERS_PATH).read_text() == report.numbers_text(COPY)


# The page


def test_the_committed_page_is_what_the_build_writes():
    """Criterion 6: the checks on every push fail when the page was not built again."""
    assert build.EARLIER_PATH.read_text() == earlier_page(COPY)


def test_the_page_passes_its_check_and_the_main_page_links_to_it():
    page = page_check.Page(earlier_page(COPY))
    main_page = page_check.Page(build.FILINGS_PATH.read_text())
    for name, (ok, detail) in page_check.earlier_results(main_page, COPY):
        assert ok, (name, detail)
    assert page_check.nothing_fetched(page)[0]


def write_csv(path: Path, rows: list[dict]) -> Path:
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def test_the_check_of_the_page_finds_a_missing_deal():
    deals = COPY.rows("earlier_deals")
    checks = read_csv(CHECKS_PATH)
    page = page_check.Page(earlier_page(COPY))
    ok, detail = page_check.earlier_deals_match(page, deals + [deals[0]], checks, COPY)
    assert not ok and "rows on the page" in detail


def test_the_page_escapes_every_value(tmp_path):
    deals = COPY.rows("earlier_deals")
    deals[0]["provider"] = "<b>A&B</b>"
    store = database(tmp_path)
    for name in ("earlier_names", "companies"):
        store.write(name, COPY.rows(name))
    store.replace({"earlier_deals": deals})
    page = earlier_page(store)
    assert "<b>A&B</b>" not in page
    assert "&lt;b&gt;A&amp;B&lt;/b&gt;" in page


def test_the_deals_are_not_shown_when_too_few_agree(tmp_path):
    checks = read_csv(CHECKS_PATH)
    for row in checks:
        if row["outcome"] == report.AGREES:
            row["outcome"], row["amount_agree"] = report.DIFFERS, "no"
    path = write_csv(tmp_path / "checks.csv", checks)
    page = earlier_page(COPY, checks_path=path)
    assert "The deals are not shown" in page
    assert page_check.Page(page).table(page_check.EARLIER_HEADER) == []


def test_the_page_names_each_list_and_its_licence():
    page = page_check.Page(earlier_page(COPY))
    for source in read_csv(SOURCES_PATH):
        assert source["licence"] == "CC BY 4.0"
    assert page_check.LICENCE in page.links
