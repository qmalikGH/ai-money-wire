"""Tests for reading the ledger, matching party names, and the windows of coverage."""

from datetime import date

import pytest

from source_check import coverage, ledger, parties

LEDGER_TEXT = (
    "# AI Compute Deal Ledger, Example, https://example.com/ai-deals\n"
    "# License: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/) | "
    "Updated: 2026-12-04\n"
    "id,announced,providers,buyers,financiers,amount_usd,conditions,sources,notes\n"
    'd1,2026-11-02,Hut 8,"OpenAI; SoftBank",,100,"if approved",'
    '"https://www.sec.gov/Archives/a.htm https://news.example.com/someone-said",'
    '"a note"\n'
)


def test_comment_lines_are_not_rows():
    comments, rows = ledger.split_ledger(LEDGER_TEXT)
    assert len(comments) == 2
    assert [row["id"] for row in rows] == ["d1"]


def test_licence_and_update_day_as_stated():
    comments, _ = ledger.split_ledger(LEDGER_TEXT)
    assert ledger.stated(comments, "License").startswith("CC BY 4.0")
    assert ledger.stated(comments, "Updated") == "2026-12-04"


def test_parties_of_a_deal():
    _, rows = ledger.split_ledger(LEDGER_TEXT)
    assert ledger.parties(rows[0]) == ["Hut 8", "OpenAI", "SoftBank"]


def test_the_copy_leaves_out_free_text_and_other_sources():
    copy = ledger.copy_text(LEDGER_TEXT, "2026-12-05")
    comments, rows = ledger.split_ledger(copy)
    assert len(comments) == 3 and "2026-12-05" in comments[2]
    assert "notes" not in rows[0] and "conditions" not in rows[0]
    assert rows[0]["sources"] == "https://www.sec.gov/Archives/a.htm"


@pytest.mark.parametrize(
    "party, title, expected",
    [
        ("Nvidia", "NVIDIA CORP", True),
        ("Meta", "Meta Platforms, Inc.", True),
        ("Hut 8", "Hut 8 Corp.", True),
        ("Cohere", "COHERENT CORP.", False),
        ("Google", "Alphabet Inc.", False),
    ],
)
def test_name_matches_are_only_a_hint(party, title, expected):
    assert parties.matches(party, title) == expected


ANNOUNCED = date(2026, 6, 15)


@pytest.mark.parametrize(
    "form, filed, expected",
    [
        ("8-K", "2026-05-16", True),  # 30 days before
        ("8-K", "2026-05-15", False),  # 31 days before
        ("8-K/A", "2026-07-15", True),  # 30 days after
        ("8-K", "2026-07-16", False),  # 31 days after
        ("10-Q", "2026-10-13", True),  # 120 days after
        ("10-Q", "2026-10-14", False),  # 121 days after
        ("6-K", "2026-05-16", True),  # 30 days before
        ("10-K", "2026-05-15", False),  # 31 days before
        ("S-1", "2026-06-15", True),  # a prospectus of an offering of shares
        ("424B4", "2026-10-14", False),  # 121 days after
        ("424B5", "2026-06-15", False),  # a prospectus for debt is not searched
        ("FWP", "2026-06-15", False),  # nor a free writing prospectus
    ],
)
def test_windows_of_the_candidates(form, filed, expected):
    filing = {"form": form, "filed": filed}
    assert coverage.is_candidate(filing, ANNOUNCED) == expected


def test_only_the_last_prospectus_is_a_candidate():
    filings = [
        {"form": "S-1", "filed": "2026-06-01", "accession": "s1"},
        {"form": "10-Q", "filed": "2026-06-02", "accession": "q"},
        {"form": "424B4", "filed": "2026-06-20", "accession": "final"},
        {"form": "S-1/A", "filed": "2026-06-10", "accession": "amended"},
    ]
    kept = coverage.last_prospectus_only(filings)
    assert [f["accession"] for f in kept] == ["q", "final"]


def test_filings_are_read_column_by_column():
    columns = {
        "accessionNumber": ["a1", "a2"],
        "filingDate": ["2026-06-01", "2026-06-02"],
        "form": ["8-K", "10-Q"],
        "items": ["1.01,9.01", ""],
        "primaryDocument": ["a1.htm", "a2.htm"],
    }
    rows = coverage.filings_in(columns)
    assert rows[1] == {
        "accession": "a2",
        "filed": "2026-06-02",
        "form": "10-Q",
        "items": "",
        "primary_document": "a2.htm",
    }


def test_every_party_has_a_search_step():
    deals = [
        {
            "id": "d1",
            "announced": "2026-06-15",
            "providers": "Acme",
            "buyers": "Private Lab",
            "financiers": "",
        }
    ]
    ciks = {"Acme": "123", "Private Lab": parties.NO_CIK}
    filings = {
        "123": [
            {
                "accession": "late",
                "filed": "2026-06-20",
                "form": "8-K",
                "items": "1.01",
                "primary_document": "x.htm",
            },
            {
                "accession": "early",
                "filed": "2026-06-10",
                "form": "8-K",
                "items": "8.01",
                "primary_document": "y.htm",
            },
            {
                "accession": "too old",
                "filed": "2026-01-10",
                "form": "8-K",
                "items": "8.01",
                "primary_document": "z.htm",
            },
        ]
    }
    rows = coverage.searched_rows(deals, ciks, filings)
    assert [(r["party"], r["accession"], r["days_from_announced"]) for r in rows] == [
        ("Acme", "early", -5),
        ("Acme", "late", 5),
        ("Private Lab", "", ""),
    ]
