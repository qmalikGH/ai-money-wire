"""Tests for package 005: the page.

None of them sends a request. The last test reads the data files of this
repository, as the build does.
"""

from collections import Counter

from extraction.files import ANSWER_COLUMNS, write_rows
from page import build


def filing(accession, day, company="Alpha Corp", cik="1"):
    return {
        "day": day,
        "accession": accession,
        "form": "8-K",
        "cik": cik,
        "company": company,
    }


def answer(accession, label, quote_check="found"):
    quote = f"quote of {accession}" if quote_check == "found" else ""
    return {
        "accession": accession,
        "status": "answered",
        "label": label,
        "quote": quote if label != "no" else "",
        "document": "ex991.htm" if label != "no" else "",
        "quote_check": quote_check if label != "no" else "",
    }


def failed(accession):
    return {
        "accession": accession,
        "status": "failed",
        "label": "",
        "quote": "",
        "document": "",
        "quote_check": "",
    }


def page_with(rows):
    """The page with the given rows of the table and one filing day."""
    counts = [
        {
            "day": "2026-12-01",
            "filings": 1,
            "yes": 1,
            "borderline": 0,
            "no": 0,
            "failed": 0,
        }
    ]
    result = {
        "filings": 1,
        "counts": Counter({("yes", "yes"): 1}),
        "found": 1,
        "quoted": 1,
    }
    return build.render(
        "Claude Haiku 5.5", rows, counts, "2026-12-06 19:35 UTC", result
    )


# Reading the data


def test_only_the_answers_of_the_model_with_the_instructions_are_read(tmp_path):
    rows = [
        answer("a", "yes") | {"model": "haiku", "instructions": "now"},
        answer("b", "yes") | {"model": "haiku", "instructions": "before"},
        answer("c", "yes") | {"model": "sonnet", "instructions": "now"},
    ]
    write_rows(rows, tmp_path / "answers-2026-12.csv", ANSWER_COLUMNS)
    measured = [answer("d", "yes") | {"model": "haiku", "instructions": "now"}]
    write_rows(measured, tmp_path / "answers-measurement-set.csv", ANSWER_COLUMNS)

    answers = build.read_answers("haiku", "now", tmp_path)
    assert [row["accession"] for row in answers] == ["a"]


# What the page shows


def test_the_table_shows_yes_and_borderline_with_a_quote_found_newest_day_first():
    filings = {
        "a": filing("a", "2026-12-01", "Alpha Corp"),
        "b": filing("b", "2026-12-02", "beta Inc"),
        "c": filing("c", "2026-12-02", "Gamma Corp"),
        "d": filing("d", "2026-12-02", "Delta Corp"),
        "e": filing("e", "2026-12-02"),
        "f": filing("f", "2026-12-02"),
        "g": filing("g", "2026-12-02"),
        "h": filing("h", "2026-12-02"),
    }
    answers = [
        answer("a", "yes"),
        answer("b", "borderline"),
        answer("c", "yes"),
        answer("d", "borderline"),
        answer("e", "no"),
        answer("f", "yes", quote_check="not found"),
        answer("g", "borderline", quote_check="names a person"),
        failed("h"),
    ]
    rows = build.table_rows(answers, filings)
    # 2026-12-02 first, "yes" before "borderline", then the company in any case
    assert [row["accession"] for row in rows] == ["c", "b", "d", "a"]
    assert [row["label"] for row in rows] == ["yes", "borderline", "borderline", "yes"]


def test_the_quote_links_to_its_document_and_the_form_to_the_index_page():
    accession = "0001964789-26-133026"
    filings = {accession: filing(accession, "2026-12-01", cik="1964789")}
    [row] = build.table_rows([answer(accession, "yes")], filings)
    folder = "https://www.sec.gov/Archives/edgar/data/1964789/000196478926133026"
    assert row["quote_address"] == f"{folder}/ex991.htm"
    assert row["filing_address"] == f"{folder}/{accession}-index.htm"
    assert (row["day"], row["company"], row["form"]) == (
        "2026-12-01",
        "Alpha Corp",
        "8-K",
    )
    assert row["quote"] == f"quote of {accession}"


def test_the_counts_per_day_count_every_answer_newest_day_first():
    filings = {
        "a": filing("a", "2026-12-01"),
        "b": filing("b", "2026-12-01"),
        "c": filing("c", "2026-12-02"),
        "d": filing("d", "2026-12-02"),
    }
    answers = [
        answer("a", "yes"),
        answer("b", "no"),
        failed("c"),
        answer("d", "borderline", quote_check="not found"),
    ]
    assert build.counts_per_day(answers, filings) == [
        {
            "day": "2026-12-02",
            "filings": 2,
            "yes": 0,
            "borderline": 1,
            "no": 0,
            "failed": 1,
        },
        {
            "day": "2026-12-01",
            "filings": 2,
            "yes": 1,
            "borderline": 0,
            "no": 1,
            "failed": 0,
        },
    ]


def test_the_last_run_is_the_newest_run_for_a_filing_day():
    runs = [
        {"run": "answer-20261206T190554Z", "filings": "2026-12-01"},
        {"run": "answer-20261206T193548Z", "filings": "2026-12-02"},
        {"run": "answer-20261207T080000Z", "filings": "trial"},
        {"run": "answer-20261207T090000Z", "filings": "measurement-set"},
    ]
    assert build.last_run(runs) == "2026-12-06 19:35 UTC"


def test_the_accuracy_counts_reference_against_answer_and_the_quotes_found():
    measurement = {
        "accessions": ["a", "b", "c", "d"],
        "reference": {"a": "yes", "b": "yes", "c": "no", "d": "borderline"},
        "answers": {
            "haiku": [
                answer("a", "yes"),
                answer("b", "borderline", quote_check="not found"),
                answer("c", "no"),
            ]
        },
    }
    result = build.accuracy(measurement, "haiku")
    assert result["filings"] == 4
    assert result["counts"] == Counter(
        {
            ("yes", "yes"): 1,
            ("yes", "borderline"): 1,
            ("no", "no"): 1,
            ("borderline", "missing"): 1,
        }
    )
    assert (result["found"], result["quoted"]) == (1, 2)
    # A filing without an answer gets a column of its own on the page
    assert '<th class="number">Answer missing</th>' in "".join(
        build.accuracy_part(result, "Claude Haiku 5.5")
    )


# The HTML


def test_a_quote_or_a_company_cannot_add_markup_to_the_page():
    row = {
        "day": "2026-12-01",
        "company": "A&B <b>Corp</b>",
        "form": "8-K",
        "label": "yes",
        "quote": "<script>alert(1)</script>",
        "quote_address": 'https://www.sec.gov/x.htm"><script>',
        "filing_address": "https://www.sec.gov/y-index.htm",
    }
    page = page_with([row])
    assert "<script" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "A&amp;B &lt;b&gt;Corp&lt;/b&gt;" in page
    assert 'href="https://www.sec.gov/x.htm&quot;&gt;&lt;script&gt;"' in page


def test_a_page_without_rows_says_so():
    assert 'No filing has been labelled "yes" or "borderline" yet.' in page_with([])


def test_the_committed_page_is_what_the_build_writes():
    """Criterion 1: the checks on every push fail when the page was not built again."""
    assert build.PAGE_PATH.read_text() == build.build_page()
