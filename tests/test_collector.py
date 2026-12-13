"""Tests for package 003: the Collector and its check program.

None of them sends a request to the SEC. A FakeSec answers in its place,
from a table of addresses, and a fake clock lets no test wait.
"""

import json
from datetime import date

import pytest
from conftest import CONTACT_STRING, FakeClock

from collector import check, collect
from collector.files import (
    FILING_COLUMNS,
    RUN_LOG_NAME,
    read_rows,
    write_rows,
)
from source_check.filings import submission_address
from source_check.sec_client import SecClient, path_in_cache
from sources.filter import MAX_CHARACTERS

DAY = "2026-12-01"
TODAY = date(2026, 12, 6)

A = "0000000001-26-000001"
B = "0000000002-26-000002"
C = "0000000003-26-000003"

REQUEST_LOG_NAME = "requests-2026-12.csv"


def index_line(form, company, cik, accession, day=DAY):
    stamp = day.replace("-", "")
    return (
        f"{company:<62}{form:<12}{cik:<12}{stamp:<12}edgar/data/{cik}/{accession}.txt"
    )


DAILY_INDEX = "\n".join(
    [
        "Description:           Daily Index of EDGAR Dissemination Feed by Company Name",
        "",
        f"{'Company Name':<62}{'Form Type':<12}{'CIK':<12}{'Date Filed':<12}File Name",
        "-" * 140,
        index_line("S-1", "Other Corp", "9", "0000000009-26-000009"),
        index_line("8-K", "Alpha Holdings, Inc.", "1", A),
        index_line("8-K", "Second Filer of Alpha", "7", A),
        index_line("8-K/A", "Beta Corp", "2", B),
        index_line("8-K", "Gamma Inc", "3", C),
        index_line("8-K12B", "Delta Corp", "4", "0000000004-26-000004"),
        index_line("8-K", "Late Corp", "5", "0000000005-26-000005", "2026-12-02"),
    ]
)


def listing(*days):
    names = [f"company.{day.replace('-', '')}.idx" for day in days] + ["index.json"]
    return json.dumps({"directory": {"item": [{"name": n} for n in names]}}).encode()


def submission(accession, main_type="8-K", main_text="Item 8.01 Other Events."):
    return (
        f"<SEC-DOCUMENT>{accession}.txt : 20261201\n"
        f"ACCESSION NUMBER:\t\t{accession}\n"
        f"CONFORMED SUBMISSION TYPE:\t{main_type}\n"
        f"<DOCUMENT>\n<TYPE>{main_type}\n<FILENAME>main.htm\n"
        f"<TEXT>\n<html><body><p>{main_text}</p></body></html>\n</TEXT>\n</DOCUMENT>\n"
        "<DOCUMENT>\n<TYPE>EX-99.1\n<FILENAME>ex991.htm\n"
        "<TEXT>\n<html><body><p>Press release.</p></body></html>\n</TEXT>\n</DOCUMENT>\n"
        "<DOCUMENT>\n<TYPE>EX-10.1\n<FILENAME>ex101.htm\n"
        "<TEXT>\n<html><body><p>An agreement.</p></body></html>\n</TEXT>\n</DOCUMENT>\n"
        "<DOCUMENT>\n<TYPE>GRAPHIC\n<FILENAME>logo.jpg\n<TEXT>\nbegin 644\n</TEXT>\n</DOCUMENT>\n"
    ).encode()


class FakeSec:
    """Answers from a table: address -> (status, body). Other addresses get 404."""

    def __init__(self, clock, answers):
        self.clock = clock
        self.answers = answers
        self.requests = []

    def __call__(self, address, contact_string):
        self.requests.append(address)
        return self.answers.get(address, (404, None))


def sec_answers(**changes):
    """The answers of a normal day. A filing's answer can be changed by its letter."""
    answers = {
        collect.listing_address(DAY): (200, listing(DAY)),
        collect.daily_index_address(DAY): (200, DAILY_INDEX.encode("latin-1")),
        submission_address("1", A): (200, submission(A)),
        submission_address("2", B): (200, submission(B, "8-K/A")),
        submission_address("3", C): (200, submission(C)),
    }
    ciks = {"A": ("1", A), "B": ("2", B), "C": ("3", C)}
    for letter, answer in changes.items():
        answers[submission_address(*ciks[letter])] = answer
    return answers


@pytest.fixture
def run_collector(tmp_path):
    """Runs the Collector for a day, with a FakeSec, in a temporary folder.

    Returns the run log row and the addresses the run asked for. Runs in one
    test share the folders, like runs on the same machine.
    """

    runs_so_far = []

    def run(answers, day=DAY, max_requests=1500):
        clock = FakeClock()
        # Each run an hour after the one before, so each has a name of its own
        clock.seconds = 3600 * len(runs_so_far)
        runs_so_far.append(day)
        sec = FakeSec(clock, answers)
        client = SecClient(
            "collect",
            CONTACT_STRING,
            log_path=tmp_path / "data" / REQUEST_LOG_NAME,
            cache_folder=tmp_path / "cache",
            max_requests=max_requests,
            send=sec,
            clock=clock,
            project_folder=tmp_path,
        )
        row = collect.collect_day(day, client, TODAY, data_folder=tmp_path / "data")
        return row, sec.requests

    return run


def month_file(tmp_path):
    return tmp_path / "data" / "filings-2026-12.csv"


# Which days


@pytest.mark.parametrize(
    "day", ["2026-12-06", "2026-12-07", "2026-11-30", "20261201", "1.12.2026"]
)
def test_a_day_before_december_not_over_yet_or_in_another_form_is_refused(day):
    with pytest.raises(ValueError):
        collect.check_day(day, TODAY)


def test_the_daily_index_is_in_the_folder_of_its_quarter():
    assert collect.daily_index_address("2026-12-01") == (
        "https://www.sec.gov/Archives/edgar/daily-index/2026/QTR4/company.20261201.idx"
    )
    assert collect.listing_address("2027-01-04") == (
        "https://www.sec.gov/Archives/edgar/daily-index/2027/QTR1/index.json"
    )


# Listing a day


def test_every_8k_and_8ka_of_the_day_once_with_the_first_filer():
    filings = collect.listed_filings(DAY, DAILY_INDEX)
    assert filings == [
        {
            "day": DAY,
            "accession": A,
            "form": "8-K",
            "cik": "1",
            "company": "Alpha Holdings, Inc.",
        },
        {
            "day": DAY,
            "accession": B,
            "form": "8-K/A",
            "cik": "2",
            "company": "Beta Corp",
        },
        {"day": DAY, "accession": C, "form": "8-K", "cik": "3", "company": "Gamma Inc"},
    ]


def test_a_daily_index_without_an_8k_is_refused():
    with pytest.raises(ValueError):
        collect.listed_filings(DAY, index_line("S-1", "Other Corp", "9", A))


def test_a_line_without_a_proper_file_name_is_refused():
    line = index_line("8-K", "Alpha", "1", A).replace(".txt", ".htm")
    with pytest.raises(ValueError):
        collect.listed_filings(DAY, line)


# Checking what the SEC sends


def test_a_proper_submission_gives_its_cut():
    docs, reason, _ = collect.check_submission(A, submission(A).decode())
    assert reason == ""
    assert [d.type for d in docs] == ["8-K", "EX-99.1"]


@pytest.mark.parametrize(
    "body, reason",
    [
        (submission(B), "the accession number in the file is not the one asked for"),
        (submission(A, main_type="10-Q"), "no main document of type 8-K or 8-K/A"),
        (
            b"<html>Not a submission</html>",
            "the accession number in the file is not the one asked for",
        ),
    ],
)
def test_a_wrong_submission_fails_with_its_reason(body, reason):
    _, found, _ = collect.check_submission(A, body.decode())
    assert found == reason


def test_a_cut_without_text_fails():
    empty = submission(A).decode().replace("Item 8.01 Other Events.", "")
    empty = empty.replace("Press release.", "")
    _, reason, _ = collect.check_submission(A, empty)
    assert reason == "the cut holds no text"


# A run


def test_a_run_stores_every_filing_and_keeps_only_the_cut(run_collector, tmp_path):
    row, asked = run_collector(sec_answers())

    assert row["listed"] == 3 and row["fetched"] == 3 and row["failed"] == 0
    assert row["requests"] == 5 == len(asked)
    stored = read_rows(month_file(tmp_path))
    assert [r["accession"] for r in stored] == [A, B, C]
    assert all(r["status"] == "fetched" for r in stored)
    assert stored[0]["documents"] == "8-K EX-99.1"
    assert stored[0]["company"] == "Alpha Holdings, Inc."
    assert int(stored[0]["characters"]) == len("Item 8.01 Other Events.Press release.")

    # The plain text of the cut stays in the cache. The complete submission does not.
    assert (tmp_path / "cache" / "text" / f"{A}.txt").exists()
    address = submission_address("1", A)
    assert not path_in_cache(address, tmp_path / "cache").exists()


def test_a_failed_filing_is_stored_with_its_reason(run_collector, tmp_path):
    row, _ = run_collector(sec_answers(B=(503, None), C=(200, submission(A))))
    assert row["fetched"] == 1 and row["failed"] == 2
    stored = {r["accession"]: r for r in read_rows(month_file(tmp_path))}
    assert stored[B]["status"] == "failed" and stored[B]["reason"] == "status 503"
    assert (
        stored[C]["reason"]
        == "the accession number in the file is not the one asked for"
    )


def test_the_next_run_fetches_only_the_failed_filings(run_collector):
    run_collector(sec_answers(B=(503, None)))
    row, asked = run_collector(sec_answers())
    # The listing anew, the daily index from the cache, and filing B
    assert asked == [collect.listing_address(DAY), submission_address("2", B)]
    assert row["listed"] == 3 and row["fetched"] == 1 and row["failed"] == 0


def test_a_second_run_of_a_complete_day_changes_only_the_run_log(
    run_collector, tmp_path
):
    run_collector(sec_answers())
    data = tmp_path / "data"
    before = {p.name: p.read_bytes() for p in data.iterdir()}

    row, asked = run_collector(sec_answers())

    assert asked == []
    assert row["requests"] == 0 and row["fetched"] == 0 and row["listed"] == 3
    after = {p.name: p.read_bytes() for p in data.iterdir()}
    assert {name for name in after if after[name] != before.get(name)} == {RUN_LOG_NAME}
    assert len(read_rows(data / RUN_LOG_NAME)) == 2


def test_a_day_without_a_daily_index_is_logged_and_nothing_else_is_asked(
    run_collector, tmp_path
):
    answers = sec_answers()
    answers[collect.listing_address(DAY)] = (200, listing("2026-11-30"))
    row, asked = run_collector(answers)
    assert asked == [collect.listing_address(DAY)]
    assert row["listed"] == 0
    assert "no daily index" in row["note"]
    assert not month_file(tmp_path).exists()


def test_when_the_run_ends_early_the_rest_is_failed_and_fetched_next_time(
    run_collector, tmp_path
):
    # Listing, daily index and filing A; then the run may send no more
    row, _ = run_collector(sec_answers(), max_requests=3)
    assert row["fetched"] == 1 and row["failed"] == 2
    stored = {r["accession"]: r for r in read_rows(month_file(tmp_path))}
    assert stored[B]["reason"].startswith("not fetched")

    row, _ = run_collector(sec_answers())
    assert row["fetched"] == 2 and row["failed"] == 0


def test_other_days_of_the_month_stay_as_they_were(run_collector, tmp_path):
    other = {
        "day": "2026-12-02",
        "accession": "0000000005-26-000005",
        "form": "8-K",
        "cik": "5",
        "company": "Late Corp",
        "status": "fetched",
        "reason": "",
        "documents": "8-K",
        "characters": "10",
        "main_characters": "",
    }
    write_rows([other], month_file(tmp_path), FILING_COLUMNS)
    run_collector(sec_answers())
    stored = read_rows(month_file(tmp_path))
    assert [r["day"] for r in stored] == [DAY, DAY, DAY, "2026-12-02"]
    assert stored[-1] == other


def test_the_collector_stops_without_contact_string(monkeypatch, capsys):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)

    def refuse(*args, **kwargs):
        pytest.fail("A client was made, so a request could have been sent.")

    monkeypatch.setattr(collect, "sec_client", refuse)
    assert collect.main(["2026-12-01"]) == 2
    assert "SEC_USER_AGENT is not set" in capsys.readouterr().err


# The check program


def test_a_day_matches_its_index_only_with_every_filing_once():
    assert check.day_matches_index(DAY, [A, B, C], DAILY_INDEX)[0]
    assert not check.day_matches_index(DAY, [A, B], DAILY_INDEX)[0]
    assert not check.day_matches_index(DAY, [A, B, C, C], DAILY_INDEX)[0]
    assert not check.day_matches_index(
        DAY, [A, B, C, "0000000005-26-000005"], DAILY_INDEX
    )[0]


def test_the_check_reads_the_index_on_its_own_like_the_collector():
    listed = [f["accession"] for f in collect.listed_filings(DAY, DAILY_INDEX)]
    assert check.index_accessions(DAY, DAILY_INDEX) == set(listed)


def test_a_company_name_that_holds_a_form_is_no_filing_of_that_form():
    # The name of a company may hold "8-K". Only the form before the CIK counts
    line = index_line("S-1", "Form 8-K Services Corp", "9", A)
    assert check.index_accessions(DAY, line) == set()
    with pytest.raises(ValueError):
        collect.listed_filings(DAY, line)
    both = line + "\n" + index_line("8-K", "8-K Filing Agents 8-K Inc", "2", B)
    assert check.index_accessions(DAY, both) == {B}
    assert collect.listed_filings(DAY, both) == [
        {
            "day": DAY,
            "accession": B,
            "form": "8-K",
            "cik": "2",
            "company": "8-K Filing Agents 8-K Inc",
        }
    ]


def test_a_filing_stored_on_two_days_is_found():
    rows = [{"accession": A}, {"accession": B}, {"accession": A}]
    assert not check.each_once(rows)[0]


def test_filings_complete_finds_a_failure_without_reason_and_a_cut_without_text():
    good = {
        "accession": A,
        "status": "fetched",
        "reason": "",
        "documents": "8-K EX-99.1",
        "characters": "12",
    }
    failed = {
        "accession": B,
        "status": "failed",
        "reason": "status 503",
        "documents": "",
        "characters": "",
    }
    assert check.filings_complete([good, failed])[0]
    assert not check.filings_complete([{**failed, "reason": ""}])[0]
    assert not check.filings_complete([{**good, "characters": "0"}])[0]
    assert not check.filings_complete([{**good, "documents": "EX-99.1"}])[0]


def test_the_run_log_must_match_the_request_log(run_collector, tmp_path):
    run_collector(sec_answers(B=(503, None)))
    run_collector(sec_answers())
    run_collector(sec_answers())
    runs = read_rows(tmp_path / "data" / RUN_LOG_NAME)
    requests = read_rows(tmp_path / "data" / REQUEST_LOG_NAME)
    assert check.run_log_complete(runs, requests)[0]

    wrong = [{**runs[0], "requests": "9"}] + runs[1:]
    assert not check.run_log_complete(wrong, requests)[0]
    assert not check.run_log_complete(runs[1:], requests)[0]


def request(run, sent_at):
    return {"run": run, "sent_at": f"2026-12-06T16:00:{sent_at}+00:00"}


def test_the_seconds_between_requests_count_within_each_run():
    log = [
        request("collect-1", "00.000"),
        request("collect-1", "01.200"),
        # The next run starts 0.4 seconds after the last request of the first
        request("collect-2", "01.600"),
        request("collect-2", "02.700"),
    ]
    ok, detail = check.seconds_within_runs(log)
    assert ok
    assert "shortest within a run 1.100 seconds" in detail
    assert "under a second: 0.400" in detail

    too_fast = log + [request("collect-2", "03.200")]
    assert not check.seconds_within_runs(too_fast)[0]


# The 6-K and the 10-Q (spec 011)

D = "0000000006-26-000006"
Q = "0000000008-26-000008"
TEN_Q_TEXT = (
    "</p><p>Part I. Financial Information"
    "</p><p>We entered into an agreement for AI compute of $9 billion."
    "</p><p>Revenue was $4.2 billion."
)


def answers_with_new_forms():
    index = "\n".join(
        [
            DAILY_INDEX,
            index_line("6-K", "Foreign Co", "6", D),
            index_line("10-Q", "Quarterly Corp", "8", Q),
        ]
    )
    answers = sec_answers()
    answers[collect.daily_index_address(DAY)] = (200, index.encode("latin-1"))
    answers[submission_address("6", D)] = (200, submission(D, "6-K"))
    answers[submission_address("8", Q)] = (
        200,
        submission(Q, "10-Q", main_text=TEN_Q_TEXT),
    )
    return answers


def test_the_6k_and_the_10q_are_listed_with_their_amendments():
    lines = [
        index_line("6-K", "Foreign Co", "6", D),
        index_line("10-Q/A", "Quarterly Corp", "8", Q),
    ]
    filings = collect.listed_filings(DAY, "\n".join(lines))
    assert [(f["accession"], f["form"]) for f in filings] == [
        (D, "6-K"),
        (Q, "10-Q/A"),
    ]


def test_a_6k_is_cut_like_an_8k():
    docs, reason, _ = collect.check_submission(D, submission(D, "6-K").decode(), "6-K")
    assert reason == ""
    assert [d.type for d in docs] == ["6-K", "EX-99.1"]


def test_a_10q_keeps_only_the_paragraphs_of_the_filter():
    body = submission(Q, "10-Q", main_text=TEN_Q_TEXT).decode()
    docs, reason, whole = collect.check_submission(Q, body, "10-Q")
    assert reason == ""
    assert [d.type for d in docs] == ["10-Q"]
    assert docs[0].text == "We entered into an agreement for AI compute of $9 billion."
    assert whole > len(docs[0].text)


def test_a_10q_with_no_paragraph_kept_fails_with_its_reason():
    body = submission(Q, "10-Q", main_text="Revenue was $4.2 billion.").decode()
    _, reason, _ = collect.check_submission(Q, body, "10-Q")
    assert reason == "the filter kept no paragraph"


def test_a_main_document_of_another_form_is_refused():
    _, reason, _ = collect.check_submission(D, submission(D, "8-K").decode(), "6-K")
    assert reason == "no main document of type 6-K or 6-K/A"


def test_the_stored_row_of_a_10q_holds_the_characters_before_the_filter(
    run_collector, tmp_path
):
    row, _ = run_collector(answers_with_new_forms())
    assert row["listed"] == 5 and row["failed"] == 0
    stored = {r["accession"]: r for r in read_rows(month_file(tmp_path))}
    assert stored[Q]["form"] == "10-Q"
    assert int(stored[Q]["main_characters"]) > int(stored[Q]["characters"])
    assert stored[D]["main_characters"] == stored[A]["main_characters"] == ""


def test_a_day_listed_before_spec_011_is_listed_again(run_collector, tmp_path):
    run_collector(answers_with_new_forms())
    # As if the day had been listed with the forms of before
    (tmp_path / "data" / "listed-days.csv").write_text(
        "day,forms\n2026-12-01,8-K 8-K/A\n"
    )
    row, asked = run_collector(answers_with_new_forms())
    # The listing is fetched anew. The daily index comes from the cache
    assert asked == [collect.listing_address(DAY)]
    assert row["fetched"] == 0 and row["listed"] == 5
    assert read_rows(tmp_path / "data" / "listed-days.csv") == [
        {"day": DAY, "forms": "8-K 8-K/A 6-K 6-K/A 10-Q 10-Q/A"}
    ]


def test_the_check_counts_the_forms_the_day_was_listed_with():
    index = "\n".join(
        [
            index_line("8-K", "Alpha", "1", A),
            index_line("6-K", "Foreign Co", "6", D),
        ]
    )
    assert check.index_accessions(DAY, index) == {A}
    assert check.index_accessions(DAY, index, collect.FORMS) == {A, D}
    ok, detail = check.day_matches_index(DAY, [A], index, collect.FORMS)
    assert not ok and "1 missing" in detail


def test_a_notice_that_a_10q_comes_late_is_not_a_10q():
    lines = [
        index_line("NT 10-Q", "Late Corp", "7", A),
        index_line("10-Q", "Quarterly Corp", "8", Q),
    ]
    filings = collect.listed_filings(DAY, "\n".join(lines))
    assert [(f["accession"], f["form"], f["company"]) for f in filings] == [
        (Q, "10-Q", "Quarterly Corp")
    ]
    assert check.index_accessions(DAY, "\n".join(lines), collect.FORMS) == {Q}


# A 6-K longer than the filter's limit: a half year of statements and one deal
LONG_6K_TEXT = "</p><p>Revenue was $4.2 billion." * 3_000 + (
    "</p><p>We entered into an agreement for AI compute of $9 billion."
)


def test_a_long_6k_keeps_only_the_paragraphs_of_the_filter():
    body = submission(D, "6-K", main_text=LONG_6K_TEXT).decode()
    docs, reason, whole = collect.check_submission(D, body, "6-K")
    assert reason == ""
    assert [d.type for d in docs] == ["6-K", "EX-99.1"]
    assert "We entered into an agreement for AI compute of $9 billion." in docs[0].text
    assert sum(len(d.text) for d in docs) <= MAX_CHARACTERS
    assert whole > MAX_CHARACTERS


def test_a_short_6k_is_read_whole_and_holds_no_characters_before_a_filter():
    docs, reason, whole = collect.check_submission(
        D, submission(D, "6-K").decode(), "6-K"
    )
    assert reason == "" and whole == 0
    assert "Item 8.01 Other Events." in docs[0].text


def test_a_long_6k_with_no_paragraph_kept_fails_with_its_reason():
    text = "</p><p>Revenue was $4.2 billion." * 3_000
    body = submission(D, "6-K", main_text=text).decode()
    _, reason, whole = collect.check_submission(D, body, "6-K")
    assert reason == "the filter kept no paragraph" and whole > MAX_CHARACTERS
