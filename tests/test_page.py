"""Tests for package 005: the page, and for what package 007 added to it.

None of them sends a request. Two tests read the data files of this
repository, as the build and the check do: the last test of the build and
the last test of the check.
"""

from collections import Counter
from pathlib import Path

import pytest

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
        rows,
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
    assert 'href="https://www.sec.gov/x.htm&quot;&gt;&lt;script&gt;"' in page


def test_a_page_without_rows_says_so():
    assert 'No filing has been labelled "yes" or "borderline" yet.' in page_with([])


def test_the_committed_page_is_what_the_build_writes():
    """Criterion 1: the checks on every push fail when the page was not built again."""
    assert build.PAGE_PATH.read_text() == build.build_page()
    assert build.PRIVACY_PATH.read_text() == privacy.privacy_page()


# The legal notice and the privacy notice


def test_the_privacy_notice_names_no_person_and_points_to_the_legal_notice():
    page = check.Page(privacy.privacy_page())
    assert ("legal notice", "legal.html") in page.links
    assert "GitHub" in page.text and "Art. 6(1)(f) GDPR" in page.text
    assert check.nothing_fetched(page)[0]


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
        return check.Page(html).table(check.FILINGS_HEADER)[1:]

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
        return check.Page(html).table(check.FILINGS_HEADER)[1:]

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


def test_the_committed_page_passes_every_check(capsys):
    assert check.main() == 0
    lines = capsys.readouterr().out.splitlines()
    assert {line.split()[0] for line in lines} == set("23456789") | {"007-8"}
    assert all(line.endswith("... ok") for line in lines)
