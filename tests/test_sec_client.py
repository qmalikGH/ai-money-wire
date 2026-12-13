"""Tests for the request rules in source_check/sec_client.py.

None of them sends a request to the SEC. They use the stand-ins in conftest.py.
"""

import csv
import hashlib
import http.server
import threading

import pytest
from conftest import CONTACT_STRING

from database.store import FolderStore
from source_check.sec_client import (
    ContactStringMissing,
    RunEnded,
    read_contact_string,
    request_logs,
    send_request,
)


def address(number: int) -> str:
    return f"https://www.sec.gov/Archives/edgar/data/{number}.txt"


# The contact string


@pytest.mark.parametrize(
    "environ", [{}, {"SEC_USER_AGENT": ""}, {"SEC_USER_AGENT": " "}]
)
def test_missing_contact_string_stops_the_program(environ):
    with pytest.raises(ContactStringMissing, match="SEC_USER_AGENT is not set"):
        read_contact_string(environ)


@pytest.mark.parametrize("value", ["test@example.com", "Test Project"])
def test_contact_string_needs_a_name_and_an_email_address(value):
    with pytest.raises(ContactStringMissing, match="does not look like") as problem:
        read_contact_string({"SEC_USER_AGENT": value})
    assert value not in str(problem.value)


@pytest.mark.parametrize("line_break", ["\n", "\r\n", "\r"])
def test_a_contact_string_with_a_line_break_is_refused(line_break):
    value = f"Test Project test@example.com{line_break}Another: header"
    with pytest.raises(ContactStringMissing, match="holds a line break") as problem:
        read_contact_string({"SEC_USER_AGENT": value})
    message = str(problem.value)
    assert "No request was sent" in message
    for part in ("Test Project", "test@example.com", "Another"):
        assert part not in message


def test_a_line_break_at_the_end_of_the_contact_string_is_cut_off():
    # A secret pasted with its line end is still one line
    value = "Test Project test@example.com\n"
    assert read_contact_string({"SEC_USER_AGENT": value}) == value.strip()


def test_every_request_carries_the_contact_string(make_client):
    client, sec = make_client()
    client.fetch(address(1))
    client.fetch(address(2))
    assert [contact for _, _, contact in sec.requests] == [CONTACT_STRING] * 2


# The gap between two requests


def test_at_least_one_second_between_two_requests_across_hosts(make_client):
    client, sec = make_client()
    client.fetch("https://www.sec.gov/Archives/edgar/daily-index/index.json")
    client.fetch("https://data.sec.gov/submissions/CIK0000000001.json")
    client.fetch("https://efts.sec.gov/LATEST/search-index?q=test")
    # The fake clock starts at 0 and only moves when the client waits.
    assert sec.times() == [0.0, 1.0, 2.0]


def test_a_run_started_right_after_another_waits_a_second(make_client):
    client, _ = make_client()
    client.fetch(address(1))
    # The next run starts at the same moment and shares the request log.
    next_client, next_sec = make_client()
    next_client.fetch(address(2))
    assert next_sec.times() == [1.0]


def test_a_run_started_later_than_a_second_after_another_does_not_wait(make_client):
    client, _ = make_client()
    client.fetch(address(1))
    later_client, later_sec = make_client(started_at=5.0)
    later_client.fetch(address(2))
    assert later_sec.times() == [5.0]


def test_the_first_request_waits_a_second_after_the_last_in_all_request_logs(
    make_client, tmp_path
):
    collector_log = tmp_path / "collector" / "data" / "requests.csv"
    extraction_log = tmp_path / "extraction" / "data" / "requests.csv"
    client, _ = make_client(log_path=collector_log)
    client.fetch(address(1))
    # Another program starts at the same moment, with a request log of its own
    other_client, other_sec = make_client(log_path=extraction_log)
    other_client.fetch(address(2))
    other_client.fetch(address(3))
    assert other_sec.times() == [1.0, 2.0]


def test_request_logs_of_the_project_are_the_requests_file_of_each_package(tmp_path):
    for name in ("collector/data/requests.csv", "extraction/data/requests.csv"):
        (tmp_path / name).parent.mkdir(parents=True)
        (tmp_path / name).write_text("")
    (tmp_path / "collector" / "data" / "runs.csv").write_text("")
    (tmp_path / "requests.csv").write_text("")
    # A log per month was the Collector's until spec 014: its rows are in
    # the table sec_requests now, and a file of that kind is not read
    (tmp_path / "collector" / "data" / "requests-2027-01.csv").write_text("")
    assert request_logs(tmp_path) == [
        tmp_path / "collector" / "data" / "requests.csv",
        tmp_path / "extraction" / "data" / "requests.csv",
    ]
    # In this repository: the request log of every closed measurement that
    # talks to the SEC. A new one is found without a change here. The daily
    # run logs into the database since spec 014
    packages = {path.parent.parent.name for path in request_logs()}
    assert {"labelled_set", "source_check"} <= packages


# Only the three SEC hosts


@pytest.mark.parametrize(
    "other",
    [
        "https://example.com/a.txt",
        "http://www.sec.gov/a.txt",
        "https://www.sec.gov.example.com/a.txt",
    ],
)
def test_only_the_three_sec_hosts_and_only_https(make_client, other):
    client, sec = make_client()
    with pytest.raises(ValueError, match="Not an SEC address"):
        client.fetch(other)
    assert sec.requests == []


# The cache, and nothing fetched twice


def test_what_was_fetched_comes_from_the_cache(make_client):
    client, sec = make_client()
    first = client.fetch(address(1))
    second = client.fetch(address(1))
    assert len(sec.requests) == 1
    assert second.from_cache
    assert second.body == first.body

    # A later run on the same machine finds it in the cache as well.
    later_client, later_sec = make_client()
    assert later_client.fetch(address(1)).from_cache
    assert later_sec.requests == []


def test_a_failed_address_is_not_asked_for_again_in_the_same_run(make_client):
    client, sec = make_client(statuses=[404])
    assert client.fetch(address(1)).status == 404
    with pytest.raises(ValueError, match="Already requested"):
        client.fetch(address(1))
    assert len(sec.requests) == 1


# The limit per run


def test_no_more_requests_than_the_limit(make_client):
    client, sec = make_client(max_requests=2)
    client.fetch(address(1))
    client.fetch(address(2))
    with pytest.raises(RunEnded, match="has sent its 2 requests"):
        client.fetch(address(3))
    assert len(sec.requests) == 2


# Refusals


@pytest.mark.parametrize("refusal", [403, 429])
def test_after_a_refusal_ten_minutes_pause_then_half_speed(make_client, refusal):
    client, sec = make_client(statuses=[refusal])
    for number in range(3):
        client.fetch(address(number))
    # Ten minutes (600 seconds) after the refusal, then two seconds apart
    assert sec.times() == [0.0, 600.0, 602.0]


def test_a_run_started_after_a_refusal_keeps_the_rest_of_the_pause(
    make_client, tmp_path
):
    refused, _ = make_client(
        statuses=[403], log_path=tmp_path / "collector" / "data" / "requests.csv"
    )
    refused.fetch(address(1))
    # Another program starts a minute later, with a request log of its own
    client, sec = make_client(
        statuses=[200, 200, 429],
        log_path=tmp_path / "extraction" / "data" / "requests.csv",
        started_at=60.0,
    )
    for number in range(2, 5):
        client.fetch(address(number))
    # Ten minutes after the refusal, then two seconds apart
    assert sec.times() == [600.0, 602.0, 604.0]
    # The refusal of the earlier run counts: this run ends at its first one
    with pytest.raises(RunEnded, match="refused two requests"):
        client.fetch(address(99))


def test_a_refusal_is_remembered_for_24_hours_and_no_longer(make_client):
    day = 24 * 60 * 60
    refused, _ = make_client(statuses=[429])
    refused.fetch(address(1))

    client, sec = make_client(statuses=[200, 200, 403], started_at=day - 1.0)
    for number in range(2, 5):
        client.fetch(address(number))
    # The pause is over long ago. Half speed, and the run ends at its first refusal
    assert sec.times() == [day - 1.0, day + 1.0, day + 3.0]
    with pytest.raises(RunEnded):
        client.fetch(address(98))


def test_a_refusal_older_than_24_hours_is_forgotten(make_client):
    day = 24 * 60 * 60
    refused, _ = make_client(statuses=[429])
    refused.fetch(address(1))

    client, sec = make_client(statuses=[200, 403], started_at=day)
    for number in range(2, 5):
        client.fetch(address(number))
    # Full speed, and after its own first refusal the run pauses and goes on
    assert sec.times() == [day, day + 1.0, day + 601.0]


# The request log in the database (spec 014)


def test_with_a_store_each_request_goes_into_its_table(make_client, tmp_path):
    store = FolderStore(tmp_path / "database")
    client, _ = make_client(statuses=[200, None], store=store)
    client.fetch(address(1))
    client.fetch(address(2))
    rows = store.rows("sec_requests")
    assert [(row["run"], row["address"], row["status"]) for row in rows] == [
        (client.run, address(1), "200"),
        (client.run, address(2), "no answer"),
    ]
    assert not (tmp_path / "requests.csv").exists()


def test_with_a_store_a_run_waits_a_second_after_the_last_request_in_the_table(
    make_client, tmp_path
):
    store = FolderStore(tmp_path / "database")
    client, _ = make_client(store=store)
    client.fetch(address(1))
    other_client, other_sec = make_client(store=store)
    other_client.fetch(address(2))
    assert other_sec.times() == [1.0]


def test_with_a_store_a_refusal_in_the_table_counts_for_24_hours(make_client, tmp_path):
    day = 24 * 60 * 60
    store = FolderStore(tmp_path / "database")
    refused, _ = make_client(statuses=[403], store=store)
    refused.fetch(address(1))
    # A minute later: the rest of the pause, then half speed
    client, sec = make_client(store=store, started_at=60.0)
    client.fetch(address(2))
    client.fetch(address(3))
    assert sec.times() == [600.0, 602.0]
    # A day later the table's refusal is older than 24 hours and not read
    later, later_sec = make_client(statuses=[200, 403], store=store, started_at=day)
    for number in range(4, 7):
        later.fetch(address(number))
    assert later_sec.times() == [day, day + 1.0, day + 601.0]


def test_a_client_with_a_store_reads_the_request_logs_in_files_too(
    make_client, tmp_path
):
    closed, _ = make_client(
        log_path=tmp_path / "labelled_set" / "data" / "requests.csv"
    )
    closed.fetch(address(1))
    client, sec = make_client(store=FolderStore(tmp_path / "database"))
    client.fetch(address(2))
    assert sec.times() == [1.0]


@pytest.mark.parametrize("statuses", [[403, 200, 429], [429, 403]])
def test_the_run_ends_after_a_second_refusal(make_client, statuses):
    client, sec = make_client(statuses=statuses)
    for number in range(len(statuses)):
        client.fetch(address(number))
    with pytest.raises(RunEnded, match="refused two requests"):
        client.fetch(address(99))
    assert len(sec.requests) == len(statuses)


# The request log


def test_one_log_row_per_request_without_the_contact_string(make_client, tmp_path):
    client, _ = make_client(statuses=[200, 404, None])
    client.fetch(address(1))
    client.fetch(address(2))
    client.fetch(address(3))
    client.fetch(address(1))  # from the cache: no request, no row

    log = (tmp_path / "requests.csv").read_text()
    rows = list(csv.DictReader(log.splitlines()))
    assert [row["status"] for row in rows] == ["200", "404", "no answer"]
    assert {row["run"] for row in rows} == {client.run}
    assert {row["host"] for row in rows} == {"www.sec.gov"}
    assert (
        rows[0]["sha256"]
        == hashlib.sha256(f"text of {address(1)}".encode()).hexdigest()
    )
    assert rows[1]["sha256"] == ""
    assert "test@example.com" not in log


# Redirects, with a real request to a small server on this machine


class RedirectingServer(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(301)
        self.send_header("Location", "http://127.0.0.1:1/somewhere-else")
        self.end_headers()

    def log_message(self, *args):
        pass


def test_a_redirect_is_reported_and_not_followed():
    server = http.server.HTTPServer(("127.0.0.1", 0), RedirectingServer)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        port = server.server_address[1]
        status, body = send_request(f"http://127.0.0.1:{port}/", CONTACT_STRING)
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
    assert (status, body) == (301, None)
