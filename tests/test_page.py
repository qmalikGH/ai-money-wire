"""Tests for package 005: the page, and for what package 007 added to it.

None of them sends a request. Two tests read the copy of the tables in
data/, where the build and the check read the database: the last test of the
build and the last test of the check.
"""

from collections import Counter
from pathlib import Path

import pytest
from test_extraction import COPY, database

from extraction.files import ANSWER_COLUMNS, write_rows
from fresh_sample.files import LABEL_COLUMNS, SAMPLE_COLUMNS
from page import build, check, legal, privacy

ROOT = Path(__file__).parent.parent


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


ONE_DAY = [
    {
        "day": "2026-12-01",
        "filings": 1,
        "yes": 1,
        "borderline": 0,
        "no": 0,
        "failed": 0,
    }
]


# What a person found in a sample of three filings: two rows of the page and
# one answer "no". The person changed one label to the model's.
PERSON_CHECK = {
    "labels": {"a": "yes", "b": "no"},
    "first_day": "2026-12-01",
    "last_day": "2026-12-02",
    "filings": 3,
    "rows": 2,
    "others": 1,
    "first_same": 1,
    "first_same_rows": 0,
    "differed": 2,
    "changed_to_model": 1,
    "final_same": 2,
    "final_same_rows": 1,
    "others_yes": 0,
}


def page_with(rows, counts=None, daily_runs=None):
    """The page with the given rows and counts. One filing labelled "yes" was
    measured, and its quote was found."""
    if counts is None:
        counts = ONE_DAY
    result = {
        "filings": 1,
        "counts": Counter({("yes", "yes"): 1}),
        "found": 1,
        "quoted": 1,
    }
    return build.render(
        "Claude Haiku 5.5",
        build.deal_groups(rows, {}, {}),
        counts,
        "2026-12-06 19:35 UTC",
        result,
        PERSON_CHECK,
        build.how_runs_start(daily_runs or []),
    )


# Reading the data


def test_only_the_answers_of_the_model_with_the_instructions_are_read(tmp_path):
    rows = [
        answer("a", "yes") | {"model": "haiku", "instructions": "now"},
        answer("b", "yes") | {"model": "haiku", "instructions": "before"},
        answer("c", "yes") | {"model": "sonnet", "instructions": "now"},
    ]
    store = database(tmp_path)
    store.replace({"answers": rows})

    answers = build.read_answers(store, "haiku", "now")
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
    assert {row["person"] for row in rows} == {"not checked"}


def sample_files(tmp_path):
    """The sample and the labels behind PERSON_CHECK, for the answers of small_world."""
    sample = [
        filing("a", "2026-12-01") | {"position": 1, "group": "row"},
        filing("b", "2026-12-02") | {"position": 2, "group": "row"},
        filing("c", "2026-12-02") | {"position": 3, "group": "no with AI word"},
    ]
    labels = [
        {"position": 1, "accession": "a", "label": "no", "second_look": "yes"},
        {"position": 2, "accession": "b", "label": "no", "second_look": "no"},
        {"position": 3, "accession": "c", "label": "no", "second_look": ""},
    ]
    write_rows(sample, tmp_path / "sample.csv", SAMPLE_COLUMNS)
    write_rows(labels, tmp_path / "labels.csv", LABEL_COLUMNS)
    return tmp_path / "sample.csv", tmp_path / "labels.csv"


def test_what_a_person_found_is_counted_before_and_after_the_second_look(tmp_path):
    answers, filings = small_world()
    found = build.person_check(answers, *sample_files(tmp_path))
    assert found == PERSON_CHECK | {"labels": {"a": "yes", "b": "no", "c": "no"}}

    rows = build.table_rows(answers, filings, {"a": "yes"})
    assert [(row["accession"], row["person"]) for row in rows] == [
        ("b", "not checked"),
        ("a", "yes"),
    ]
    page = page_with(rows)
    assert '<td class="label model">yes</td><td class="label person">yes</td>' in page
    assert (
        "gave the model's label to 0 of the 2 rows, and to 1 of all 3 filings" in page
    )
    assert "the two agree on 1 of the 2 rows, and on 2 of all 3 filings" in page
    assert "the person labelled none as “yes”" in page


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
        "accession": "0000000000-26-000001",
        "day": "2026-12-01",
        "company": "A&B <b>Corp</b>",
        "form": "8-K",
        "label": "yes",
        "person": "not checked",
        "quote": "<script>alert(1)</script>",
        "quote_address": 'https://www.sec.gov/x.htm"><script>',
        "filing_address": "https://www.sec.gov/y-index.htm",
    }
    page = page_with([row])
    assert "<script" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "A&amp;B &lt;b&gt;Corp&lt;/b&gt;" in page
    # The row of its deal names the company too, escaped as well
    assert "A&amp;B &lt;b&gt;Corp&lt;/b&gt; · 1 filing" in page
    assert 'href="https://www.sec.gov/x.htm&quot;&gt;&lt;script&gt;"' in page


def test_a_page_without_rows_says_so():
    assert 'No filing has been labelled "yes" or "borderline" yet.' in page_with([])


def test_the_committed_page_is_what_the_build_writes():
    """Criterion 1: the checks on every push fail when the page was not built again.

    Spec 014: the build reads the copy of the tables in data/ alone, without a
    key, and writes the committed pages.
    """
    pages = build.built_pages(COPY)
    assert [path.name for path, _ in pages] == [
        "index.html",
        "report.html",
        "filings.html",
        "privacy.html",
        "earlier.html",
    ]
    for path, page in pages:
        assert path.read_text() == page, path.name
    assert build.PRIVACY_PATH.read_text() == privacy.privacy_page()


# The legal notice and the privacy notice


def test_the_privacy_notice_names_no_person_and_points_to_the_legal_notice():
    page = check.Page(privacy.privacy_page())
    assert ("legal notice", "legal.html") in page.links
    assert "GitHub" in page.text and "Art. 6(1)(f) GDPR" in page.text
    assert check.nothing_fetched(page)[0]
    # Spec 016, criterion 10: the map loads its parts from the same address
    assert (
        "while you move or zoom it, your browser loads the parts of the map it "
        "needs and the letters of the place names from the same address, and "
        "GitHub sees these requests like any other request"
    ) in page.text


@pytest.mark.parametrize("notice", [None, "", "  \n \n"])
def test_the_legal_page_is_not_written_when_the_secret_is_empty(
    notice, tmp_path, monkeypatch, capsys
):
    """Criterion 13: the workflow stops before it publishes."""
    monkeypatch.setattr(legal, "LEGAL_PATH", tmp_path / "legal.html")
    if notice is None:
        monkeypatch.delenv("LEGAL_NOTICE", raising=False)
    else:
        monkeypatch.setenv("LEGAL_NOTICE", notice)
    assert legal.main() == 1
    assert not (tmp_path / "legal.html").exists()
    assert "LEGAL_NOTICE" in capsys.readouterr().out


def test_the_legal_page_shows_the_notice_as_written(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(legal, "LEGAL_PATH", tmp_path / "legal.html")
    monkeypatch.setenv("LEGAL_NOTICE", "A & B <i>\r\nLine two\n\n  \nSecond part\n")
    assert legal.main() == 0
    written = (tmp_path / "legal.html").read_text()
    assert "<p>A &amp; B &lt;i&gt;<br>\nLine two</p>\n<p>Second part</p>" in written
    assert check.nothing_fetched(check.Page(written))[0]
    # The program never prints the notice
    assert "Line two" not in capsys.readouterr().out


def test_the_legal_page_is_never_committed():
    assert "page/site/legal.html" in (ROOT / ".gitignore").read_text().splitlines()


def test_the_page_workflow_starts_only_on_a_push_to_main_and_by_hand():
    """Criterion 14: never from a pull request, which could reach the secret."""
    workflow = (ROOT / ".github" / "workflows" / "page.yml").read_text()
    triggers = workflow.split("\non:\n", 1)[1].split("\n\n", 1)[0]
    assert triggers.splitlines() == [
        "  push:",
        "    branches: [main]",
        "  workflow_dispatch:",
    ]
    assert "if: github.event.repository.private == false" in workflow


# The check


def small_world():
    """Three filings of two days, and the answers of one model."""
    filings = {
        "a": filing("a", "2026-12-01", "Alpha Corp", cik="1"),
        "b": filing("b", "2026-12-02", "Beta Corp", cik="2"),
        "c": filing("c", "2026-12-02", "Gamma Corp", cik="3"),
    }
    answers = [answer("a", "yes"), answer("b", "borderline"), answer("c", "no")]
    return answers, filings


# The parts of a numbers file that the check reads, for the page of page_with
NUMBERS = """# The numbers

## Claude Haiku 5.5 on the measurement set

| Reference | Answer yes | Answer borderline | Answer no | Answer failed | All |
|---|---|---|---|---|---|
| yes | 1 | 0 | 0 | 0 | 1 |
| borderline | 0 | 0 | 0 | 0 | 0 |
| no | 0 | 0 | 0 | 0 | 0 |

### Thresholds

| | Measured number | Band | Result |
|---|---|---|---|
| T8 | 1 of 1 quotes of a "yes" or "borderline" found word for word (100.0 %) | x |

## The filings per filing day

Answered by Claude Haiku 5.5.

| Filing day | Filings | yes | borderline | no | Failed | Quotes found |
|---|---|---|---|---|---|---|
| 2026-12-01 | 1 | 1 | 0 | 0 | 0 | 1 of 1 |
| 2026-12-02 | 2 | 0 | 1 | 1 | 0 | 1 of 1 |

## Cost of the package
"""


def test_the_check_finds_a_row_or_a_link_that_differs_from_the_data():
    answers, filings = small_world()
    expected = check.expected_rows(answers, filings)
    html = page_with(build.table_rows(answers, filings))

    def rows_of(html):
        return check.filing_rows(check.Page(html).table(check.FILINGS_HEADER)[1:])

    rows = rows_of(html)
    assert check.rows_match(rows, expected) == (
        True,
        "2 rows on the page, 2 in the data",
    )
    assert check.links_match(rows, expected)[0]

    ok, detail = check.rows_match(
        rows_of(html.replace("Beta Corp", "Beta Ltd")), expected
    )
    assert not ok and "row 1 is ['2026-12-02', 'Beta Ltd'," in detail
    ok, detail = check.rows_match(rows[:1], expected)
    assert not ok and "the numbers of rows differ" in detail

    moved = html.replace("/2/b/ex991.htm", "/2/b/ex992.htm")
    ok, detail = check.links_match(rows_of(moved), expected)
    assert not ok and "row 1 links to" in detail


def test_the_check_finds_a_label_or_a_number_of_the_person_that_differs(tmp_path):
    answers, filings = small_world()
    sample_path, labels_path = sample_files(tmp_path)
    labelled = check.person_labels(
        check.read_rows(sample_path), check.read_rows(labels_path)
    )
    person = {name: entry["final"] for name, entry in labelled.items()}
    assert person == {"a": "yes", "b": "no", "c": "no"}
    expected = check.expected_rows(answers, filings, person)
    html = page_with(build.table_rows(answers, filings, person))

    def rows_of(html):
        return check.filing_rows(check.Page(html).table(check.FILINGS_HEADER)[1:])

    assert check.person_column(rows_of(html), expected) == (
        True,
        "2 rows with the person's label, 0 not checked",
    )
    sentences = check.person_sentences(labelled, answers)
    assert check.person_matches(check.Page(html), sentences)[0]

    wrong = html.replace('person">no<', 'person">borderline<')
    ok, detail = check.person_column(rows_of(wrong), expected)
    assert not ok and "the page shows ['borderline', 'yes']" in detail
    wrong = html.replace("agree on 1 of the 2 rows", "agree on 2 of the 2 rows")
    ok, detail = check.person_matches(check.Page(wrong), sentences)
    assert not ok and "After this second look the two agree on 1 of the 2" in detail


def test_the_check_compares_the_counts_with_the_data_and_the_numbers_file():
    answers, filings = small_world()
    page = check.Page(page_with([], build.counts_per_day(answers, filings)))
    table = page.table(check.COUNTS_HEADER)
    from_data = check.counts_from_data(answers, filings)
    from_numbers = check.day_counts(NUMBERS, "Claude Haiku 5.5")
    assert from_numbers == {
        "2026-12-01": ["1", "1", "0", "0", "0"],
        "2026-12-02": ["2", "0", "1", "1", "0"],
    }
    assert check.counts_match(table, from_data, from_numbers)[0]

    wrong = from_numbers | {"2026-12-02": ["2", "0", "2", "0", "0"]}
    ok, detail = check.counts_match(table, from_data, wrong)
    assert not ok and "2026-12-02 is ['2', '0', '1', '1', '0'] on the page" in detail
    ok, detail = check.counts_match(table, from_data | {"2026-12-03": ["1"]}, {})
    assert not ok and "the data give" in detail and "has no table" in detail


def test_the_check_compares_the_accuracy_with_the_numbers_file():
    page = check.Page(page_with([]))
    assert check.accuracy_matches(page, NUMBERS, "Claude Haiku 5.5")[0]

    other_t8 = NUMBERS.replace("1 of 1 quotes", "1 of 2 quotes")
    ok, detail = check.accuracy_matches(page, other_t8, "Claude Haiku 5.5")
    assert not ok and "T8 is ('1', '1', '100.0 %') on the page" in detail
    other_table = NUMBERS.replace(
        "| no | 0 | 0 | 0 | 0 | 0 |", "| no | 0 | 1 | 0 | 0 | 1 |"
    )
    ok, detail = check.accuracy_matches(page, other_table, "Claude Haiku 5.5")
    assert not ok and "the table is" in detail


def test_the_last_run_of_the_check_is_the_newest_run_for_a_filing_day():
    answers, filings = small_world()
    runs = [
        {"run": "answer-20261206T190554Z", "filings": "2026-12-01"},
        {"run": "answer-20261206T193548Z", "filings": "2026-12-02"},
        {"run": "answer-20261207T080000Z", "filings": "measurement-set"},
    ]
    sentence = check.run_sentence(runs, answers, filings, [])
    assert sentence == (
        "Last run: 2026-12-06 19:35 UTC. Filing days read: 2, 2026-12-01 to "
        "2026-12-02. For now each run is started by hand. A daily run is planned."
    )
    page = check.Page(page_with([], build.counts_per_day(answers, filings)))
    assert check.run_matches(page, sentence)[0]
    assert not check.run_matches(check.Page(page_with([])), sentence)[0]


def test_the_page_says_that_runs_start_by_themselves_once_the_schedule_started_one():
    answers, filings = small_world()
    runs = [{"run": "answer-20261206T193548Z", "filings": "2026-12-02"}]
    by_hand = [{"started_by": "hand", "outcome": "published"}]
    failed = [*by_hand, {"started_by": "schedule", "outcome": "failed check"}]
    by_schedule = [*failed, {"started_by": "schedule", "outcome": "nothing new"}]
    counts = build.counts_per_day(answers, filings)

    before = check.run_sentence(runs, answers, filings, by_hand)
    after = check.run_sentence(runs, answers, filings, by_schedule)
    assert before.endswith("A daily run is planned.")
    assert after.endswith("A run starts by itself every day, without a person.")
    # A run of the schedule that failed its check leaves the sentence alone
    assert check.run_sentence(runs, answers, filings, failed) == before
    assert build.how_runs_start(failed) == build.how_runs_start(by_hand)

    page = check.Page(page_with([], counts, daily_runs=by_schedule))
    assert check.run_matches(page, after)[0]
    assert not check.run_matches(page, before)[0]


@pytest.mark.parametrize(
    ("html", "problem"),
    [
        ("<script>alert(1)</script>", "<script>"),
        ('<form action="https://example.com/"></form>', "<form>"),
        ('<iframe src="https://example.com/"></iframe>', "<iframe>"),
        ('<img src="https://example.com/a.png">', "<img>"),
        ('<link rel="stylesheet" href="https://example.com/a.css">', "<link>"),
        ("<style>body { background: url(a.png); }</style>", "an address in the style"),
        ("<style>@import 'a.css';</style>", "an address in the style"),
        ('<p style="background: url( a.png )">x</p>', "an address in the style"),
        ('<meta http-equiv="refresh" content="0">', "http-equiv in <meta>"),
        ('<a href="javascript:alert(1)">x</a>', "the link 'javascript:alert(1)'"),
        ('<a href="http://example.com/">x</a>', "the link 'http://example.com/'"),
    ],
)
def test_the_check_finds_what_the_browser_runs_or_fetches_by_itself(html, problem):
    ok, detail = check.nothing_fetched(check.Page(html))
    assert not ok and problem in detail


def test_the_check_finds_a_missing_part_of_the_text_or_a_link():
    html = page_with([])
    assert check.nothing_fetched(check.Page(html))[0]
    assert check.text_parts(check.Page(html), "Claude Haiku 5.5")[0]

    page = check.Page(html.replace("investment advice", "advice"))
    ok, detail = check.text_parts(page, "Claude Haiku 5.5")
    assert not ok and "'Nothing on this page is investment advice.'" in detail
    ok, detail = check.text_parts(check.Page(html), "Claude Sonnet 5.5")
    assert not ok and "'read by a language model, Claude Sonnet 5.5.'" in detail
    ok, detail = check.text_parts(check.Page(html.replace(">Privacy<", ">Data<")), "x")
    assert not ok and "the link 'Privacy' to privacy.html" in detail


def test_the_committed_page_passes_every_check(capsys, monkeypatch):
    # The check reads the database. Here it reads the copy of its tables
    monkeypatch.setattr(check, "open_store", lambda: COPY)
    assert check.main() == 0
    lines = capsys.readouterr().out.splitlines()
    numbers = set("23456789") | {"007-8", "009-8", "009-11", "010-6", "011-8", "012-6"}
    numbers |= {"013-1", "013-2", "013-3", "015-1", "015-7", "015-13"}
    numbers |= {"016-4", "016-8", "018-6", "018-8", "019-9"}
    assert {line.split()[0] for line in lines} <= numbers
    assert {line.split()[0] for line in lines} >= numbers - {"009-11"}
    assert all(line.endswith("... ok") for line in lines)


def test_a_row_that_waits_for_its_deal_stands_as_a_deal_of_its_own():
    cells = ["2026-12-10", "Alpha Corp", "yes", "not checked", "“q”", "8-K"]
    expected = [{"accession": "a1", "deal": "a1", "cells": cells}]
    table = [[{"text": "Alpha Corp · 1 filing"}], [{"text": c} for c in cells]]

    ok, detail = check.deals_match(table, expected, {}, {})
    assert ok and "1 waiting for their deal" in detail

    table[0] = [{"text": "Beta Inc. · 1 filing"}]
    ok, detail = check.deals_match(table, expected, {}, {})
    assert not ok and "line 1 of the table differs from the deals" in detail


# The fields of a row (spec 009)

FIELD_NUMBERS = {
    "model": "haiku",
    "rows": 71,
    "need": 57,
    "fields": {
        "other_party": {"agree": 60, "second": 66, "shown": True},
        "who_pays": {"agree": 64, "second": 68, "shown": True},
        "kind": {"agree": 62, "second": 65, "shown": True},
        "amount": {"agree": 50, "second": 61, "shown": False},
        "status": {"agree": 58, "second": 60, "shown": True},
    },
    "quotes_found": 340,
    "quotes_given": 350,
}
SHOWN = ("other_party", "who_pays", "kind", "status")

# The parts of docs/fields-numbers.md that the check reads, for FIELD_NUMBERS
FIELDS_NUMBERS_FILE = """# The fields: the numbers

## Claude Haiku 5.5 on the test set

| Field | Rows that agree | Share | 95 % interval | Band of T13 | What follows |
|---|---|---|---|---|---|
| The other party | 60 of 71 | x | x | 57 or more | The field is shown on the page |
| Who pays | 64 of 71 | x | x | 57 or more | The field is shown on the page |
| The kind of deal | 62 of 71 | x | x | 57 or more | The field is shown on the page |
| The amount | 50 of 71 | x | x | 56 or fewer | The field is not shown. Q decides |
| The status | 58 of 71 | x | x | 57 or more | The field is shown on the page |

## The cross-check of the reference

| Field | Claude Opus 5.5 gives the reference's value | Share | x | Share |
|---|---|---|---|---|
| The other party | 66 of 71 | x | x | x |
| Who pays | 68 of 71 | x | x | x |
| The kind of deal | 65 of 71 | x | x | x |
| The amount | 61 of 71 | x | x | x |
| The status | 60 of 71 | x | x | x |

## T16: no person in a field

| | Band | What follows |
|---|---|---|
| T16 | All of set C, at most 3 of set D | x |
"""


def stored_fields(accession, **changes):
    """The stored fields of a filing, each with a quote that was found."""
    stored = {
        "accession": accession,
        "state": "answered",
        "reason": "",
        "other_party": "Beta Cloud Inc.",
        "who_pays": "the other party",
        "kind": "capacity",
        "amount_stated": "up to",
        "amount": "220000000",
        "amount_unit": "USD",
        "status": "definitive",
    }
    for field in ("other_party", "who_pays", "kind", "amount", "status"):
        stored[f"{field}_quote"] = f"{field} quote of {accession}"
        stored[f"{field}_document"] = "main.htm"
        stored[f"{field}_check"] = "found"
    return stored | changes


def test_a_row_shows_who_pays_and_who_receives_by_name():
    lines = build.field_lines(
        stored_fields("a"), filing("a", "2026-12-01"), build.FIELDS
    )

    assert [(line["name"], line["value"]) for line in lines] == [
        ("Other party", "Beta Cloud Inc."),
        ("Who pays", "Beta Cloud Inc. pays, Alpha Corp receives"),
        ("Kind", "capacity"),
        ("Amount", "up to 220,000,000 USD"),
        ("Status", "definitive"),
    ]
    assert lines[2]["quote"] == "kind quote of a"
    assert lines[2]["quote_address"].endswith("/1/a/main.htm")


def test_the_amount_is_shown_with_its_unit_or_as_none_stated():
    megawatts = stored_fields(
        "a", amount_stated="exact", amount="100", amount_unit="MW"
    )
    part = stored_fields("a", amount_stated="exact", amount="0.85", amount_unit="USD")
    none = stored_fields("a", amount_stated="none", amount="", amount_unit="")

    assert build.amount_text(megawatts) == "100 MW"
    assert build.amount_text(part) == "0.85 USD"
    assert build.amount_text(none) == "none stated"


def test_a_field_that_failed_its_threshold_is_not_shown():
    lines = build.field_lines(stored_fields("a"), filing("a", "2026-12-01"), SHOWN)

    assert [line["name"] for line in lines] == [
        "Other party",
        "Who pays",
        "Kind",
        "Status",
    ]


def test_a_value_that_was_not_stored_says_not_confirmed_and_has_no_quote():
    stored = stored_fields(
        "a", other_party="", other_party_quote="", other_party_check="not found"
    )
    lines = build.field_lines(stored, filing("a", "2026-12-01"), build.FIELDS)

    assert (lines[0]["value"], lines[0]["quote"]) == ("not confirmed", "")
    # Without a name, the other party is called just that
    assert lines[1]["value"] == "the other party pays, Alpha Corp receives"


def test_a_name_that_is_not_shown_does_not_appear_under_who_pays():
    without_name = tuple(field for field in build.FIELDS if field != "other_party")
    lines = build.field_lines(
        stored_fields("a", who_pays="the filer"),
        filing("a", "2026-12-01"),
        without_name,
    )

    assert lines[0]["value"] == "Alpha Corp pays, the other party receives"


def rows_with_fields(fields, shown=SHOWN):
    answers, filings = small_world()
    return build.table_rows(answers, filings, None, fields, shown), answers, filings


def page_with_fields(rows, missed=None, in_part=0):
    return page_with_more(rows, FIELD_NUMBERS, in_part, missed)


def page_with_more(rows, field_numbers, in_part, missed):
    result = {
        "filings": 1,
        "counts": Counter({("yes", "yes"): 1}),
        "found": 1,
        "quoted": 1,
    }
    return build.render(
        "Claude Haiku 5.5",
        build.deal_groups(rows, {}, {}),
        ONE_DAY,
        "2026-12-06 19:35 UTC",
        result,
        PERSON_CHECK,
        build.how_runs_start([]),
        field_numbers,
        in_part,
        missed,
    )


def test_before_the_fields_are_measured_the_page_shows_none():
    rows, _, _ = rows_with_fields({"a": stored_fields("a")})
    html = page_with_more(rows, None, 0, None)

    assert "<th>Deal</th>" not in html
    assert "Beta Cloud" not in html
    assert "how often they are right" not in html


def test_each_row_shows_its_fields_each_with_its_quote():
    rows, _, _ = rows_with_fields({"a": stored_fields("a")})
    page = check.Page(page_with_fields(rows))

    table = page.table(check.FILINGS_HEADER)
    assert [cell["text"] for cell in table[0]][6] == "Deal"
    table = check.filing_rows(table)
    # Newest day first: filing b has no stored fields, filing a has them
    assert table[1][6]["text"] == "not recorded yet"
    deal = table[2][6]
    assert deal["text"].startswith("Other party: Beta Cloud Inc.Who pays: Beta Cloud")
    assert "Amount" not in deal["text"]
    assert "Quotes" in deal["text"] and "“kind quote of a”" in deal["text"]
    assert len(deal["links"]) == 4
    assert check.nothing_fetched(page)[0]


def test_a_value_of_a_field_cannot_add_markup_to_the_page():
    stored = stored_fields("a", other_party="<b>Beta</b>", kind_quote="<i>x</i>")
    rows, _, _ = rows_with_fields({"a": stored})
    html = page_with_fields(rows)

    assert "<b>Beta</b>" not in html and "&lt;b&gt;Beta&lt;/b&gt;" in html
    assert "<i>x</i>" not in html


def test_the_page_gives_the_accuracy_of_each_field_and_the_cross_check():
    rows, _, _ = rows_with_fields({})
    page = check.Page(page_with_fields(rows, in_part=1))

    assert check.texts(page.table(check.FIELDS_HEADER)) == [
        ["Field", "Claude Haiku 5.5", "Claude Opus 5.5", "On the page"],
        ["Other party", "60 of 71", "66 of 71", "shown"],
        ["Who pays", "64 of 71", "68 of 71", "shown"],
        ["Kind", "62 of 71", "65 of 71", "shown"],
        ["Amount", "50 of 71", "61 of 71", "not shown"],
        ["Status", "58 of 71", "60 of 71", "shown"],
    ]
    assert "No person checked the reference." in page.text
    assert "for 57 or more of the 71 filings" in page.text
    assert "found word for word: 340 of 350 (97.1 %)" in page.text
    assert "of which it read the first part: 1." in page.text
    assert check.fields_text_parts(page)[1].startswith("6 parts of the text")


def test_without_the_cross_check_the_table_has_one_column_of_counts():
    numbers = FIELD_NUMBERS | {
        "fields": {
            name: field | {"second": None}
            for name, field in FIELD_NUMBERS["fields"].items()
        }
    }
    rows, _, _ = rows_with_fields({})
    page = check.Page(page_with_more(rows, numbers, 0, None))

    assert check.texts(page.table(check.FIELDS_HEADER))[0] == [
        "Field",
        "Claude Haiku 5.5",
        "On the page",
    ]
    assert "a second model" not in page.text
    assert "No filing was too long for the model." in page.text


MISSED = {
    "reader": "opus",
    "read": 240,
    "said_yes": 2,
    "missed": 0,
    "rows_yes": 8,
    "first_day": "2026-12-01",
    "last_day": "2026-12-11",
}


def test_the_page_says_when_no_missed_deal_was_found():
    rows, _, _ = rows_with_fields({})
    page = check.Page(page_with_fields(rows, MISSED))

    assert "A stronger model, Claude Opus 5.5, read a second time the 240" in page.text
    assert "It answered “yes” for 2 of them." in page.text
    assert "labelled none of them “yes”." in page.text
    assert "No missed deal was found." in page.text


def test_the_page_gives_the_share_of_deals_missed():
    rows, _, _ = rows_with_fields({})
    page = check.Page(page_with_fields(rows, MISSED | {"missed": 2}))

    assert "Deals the model missed: 2, out of 10 (20.0 %)." in page.text


def test_the_filings_read_in_part_are_counted_once_each():
    answers = [answer("a", "yes") | {"reason": "read in part"}, answer("b", "no")]
    fields = {
        "a": stored_fields("a", reason="read in part"),
        "c": stored_fields("c", reason="read in part"),
    }

    assert build.read_in_part(answers, fields) == 2


# The check of the fields


def test_the_check_reads_the_fields_of_the_model_in_the_numbers_file():
    in_numbers = check.fields_in_numbers(FIELDS_NUMBERS_FILE, "Claude Haiku 5.5")

    assert [field["agree"] for field in in_numbers][:2] == ["60 of 71", "64 of 71"]
    assert [field["second"] for field in in_numbers][4] == "60 of 71"
    assert [field["shown"] for field in in_numbers] == [True, True, True, False, True]
    assert check.fields_in_numbers(FIELDS_NUMBERS_FILE, "Claude Sonnet 5.5") is None

    # A check for names that missed a person keeps the name off the page
    unsafe = FIELDS_NUMBERS_FILE.replace("All of set C, at most 3", "It misses")
    assert not check.fields_in_numbers(unsafe, "Claude Haiku 5.5")[0]["shown"]


def test_the_check_compares_the_accuracy_of_the_fields_with_the_numbers_file():
    in_numbers = check.fields_in_numbers(FIELDS_NUMBERS_FILE, "Claude Haiku 5.5")
    rows, _, _ = rows_with_fields({})
    html = page_with_fields(rows)

    assert check.field_accuracy_matches(
        check.Page(html), in_numbers, "Claude Haiku 5.5"
    ) == (True, "4 of 5 fields are shown")
    changed = html.replace("60 of 71", "61 of 71")
    ok, detail = check.field_accuracy_matches(
        check.Page(changed), in_numbers, "Claude Haiku 5.5"
    )
    assert not ok and "61 of 71" in detail


def test_the_check_finds_a_field_of_a_row_that_differs_from_the_data():
    stored = {"a": stored_fields("a")}
    rows, answers, filings = rows_with_fields(stored)
    for accession, a_filing in filings.items():
        a_filing["accession"] = accession
    html = page_with_fields(rows)
    expected = check.expected_rows(answers, filings)
    shown = [True, True, True, False, True]

    def compared(html, stored=stored):
        page_rows = check.filing_rows(check.Page(html).table(check.FILINGS_HEADER)[1:])
        return check.fields_match(page_rows, expected, stored, filings, shown)

    assert compared(html) == (True, "1 of 2 rows have stored fields")
    # The six cells of spec 005 still match with the seventh cell there
    page_rows = check.filing_rows(check.Page(html).table(check.FILINGS_HEADER)[1:])
    assert check.rows_match(page_rows, expected)[0]

    ok, detail = compared(html.replace("Kind: capacity", "Kind: hardware"))
    assert not ok and "row 2 shows" in detail
    ok, detail = compared(html.replace("/1/a/main.htm", "/1/a/other.htm"))
    assert not ok and "the quotes of row 2 link to" in detail
    # A field that failed its threshold must not be on the page
    ok, _ = compared(page_with_fields(rows_with_fields(stored, build.FIELDS)[0]))
    assert not ok
    # A row whose fields are stored must show them
    ok, detail = compared(html, {"a": stored["a"], "b": stored_fields("b")})
    assert not ok and "row 1 shows 'not recorded yet'" in detail


def test_the_check_writes_the_amount_as_the_page_does():
    a_filing = filing("a", "2026-12-01")
    for stored in (
        stored_fields("a"),
        stored_fields("a", amount_stated="exact", amount="0.85"),
        stored_fields("a", amount_stated="exact", amount="100", amount_unit="MW"),
        stored_fields("a", amount_stated="none", amount="", amount_unit=""),
        stored_fields("a", who_pays="both"),
        stored_fields("a", who_pays="the filer", other_party="not stated"),
        stored_fields("a", kind="", kind_quote="", kind_check="names a person"),
    ):
        lines = build.field_lines(stored, a_filing, build.FIELDS)
        text, links = check.expected_deal(stored, a_filing, [True] * 5)
        values = "".join(f"{line['name']}: {line['value']}" for line in lines)
        assert text.startswith(values + "Quotes")
        assert len(links) == sum(bool(line["quote"]) for line in lines)


def second_reading_world(tmp_path, labels_of_q):
    """A second reading of three answers "no": it calls two of them "yes"."""
    second = [
        {"accession": "x", "model": "opus", "status": "answered", "label": "yes"},
        {"accession": "y", "model": "opus", "status": "answered", "label": "yes"},
        {"accession": "z", "model": "opus", "status": "answered", "label": "no"},
    ]
    write_rows(
        [dict.fromkeys(ANSWER_COLUMNS, "") | row for row in second],
        tmp_path / "second-reading.csv",
        ANSWER_COLUMNS,
    )
    if labels_of_q:
        write_rows(
            [{"accession": a, "label": label} for a, label in labels_of_q.items()],
            tmp_path / "second-reading-labels.csv",
            ["accession", "label"],
        )


def test_the_check_compares_the_missed_deals_with_the_files(tmp_path):
    answers, filings = small_world()

    second_reading_world(tmp_path, {})
    assert check.missed_sentences(answers, filings, tmp_path) is None
    assert build.missed_deals(answers, filings, tmp_path) is None

    second_reading_world(tmp_path, {"x": "yes", "y": "borderline"})
    sentences = check.missed_sentences(answers, filings, tmp_path)
    missed = build.missed_deals(answers, filings, tmp_path)
    rows, _, _ = rows_with_fields({})
    page = check.Page(page_with_fields(rows, missed))

    # One missed deal, and one row "yes" on these days
    assert "Deals the model missed: 1, out of 2 " in sentences
    assert check.sentences_match(page, sentences) == (
        True,
        "4 sentences compared with the data",
    )
    other = check.Page(page_with_fields(rows, missed | {"missed": 0}))
    assert not check.sentences_match(other, sentences)[0]


def test_the_check_reads_the_model_of_the_fields_from_the_numbers_file():
    rule = "with all five fields answers the fields. If none does, the one with the most fields that pass."
    chosen = (
        f"{rule} That is Claude Sonnet 5.5. The programs ask Claude Sonnet 5.5 (`x`)."
    )
    assert check.fields_model(chosen) == (
        "Claude Sonnet 5.5",
        (True, "the rule of T13 chose Claude Sonnet 5.5"),
    )
    other = chosen.replace("ask Claude Sonnet", "ask Claude Haiku")
    name, (ok, detail) = check.fields_model(other)
    assert name == "Claude Haiku 5.5" and not ok
    assert detail.endswith("the programs ask Claude Haiku 5.5")
    waiting = (
        f"{rule} It cannot decide yet: Claude Sonnet 5.5 is not measured. "
        "Until then the programs ask Claude Haiku 5.5 (`x`)."
    )
    assert check.fields_model(waiting) == (
        "Claude Haiku 5.5",
        (None, "the rule of T13 has not decided yet"),
    )
    assert check.fields_model("Not measured yet.")[0] == ""


def test_a_button_is_allowed_only_without_a_form_on_a_page_with_a_script():
    """Spec 018: the buttons of the start page belong to no form. A page
    without a script, or a button that could send a form, still fails."""
    policy = '<meta http-equiv="Content-Security-Policy" content="x">'
    script = f'<script src="{"story.js"}"></script>'
    button = '<button id="src">Sources</button><button type="button">x</button>'
    page = check.Page(policy + button + script)
    assert check.nothing_fetched(page, "story.js")[0]
    assert not check.nothing_fetched(check.Page(button))[0]
    for sends in (
        '<button type="submit">x</button>',
        '<button formaction="x">x</button>',
        '<button form="f">x</button>',
    ):
        ok, detail = check.nothing_fetched(
            check.Page(policy + sends + script), "story.js"
        )
        assert not ok and "<button>" in detail, sends
