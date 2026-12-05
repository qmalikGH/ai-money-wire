"""Tests for the two programs that use the SEC client: the probe and the fetch program.

None of them sends a request to the SEC.
"""

import pytest

from source_check import fetch, probe


def refuse_to_make_a_client(*args, **kwargs):
    pytest.fail("A client was made, so a request could have been sent.")


# The fetch program


def test_fetch_stops_without_contact_string(monkeypatch, capsys, tmp_path):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    monkeypatch.setattr(fetch, "SecClient", refuse_to_make_a_client)
    assert fetch.main([str(tmp_path / "list.txt")]) == 2
    assert "SEC_USER_AGENT is not set" in capsys.readouterr().err


def test_fetch_reads_each_address_once_and_skips_comments(tmp_path):
    list_file = tmp_path / "list.txt"
    list_file.write_text(
        "# two filings\n"
        "https://www.sec.gov/a.txt\n"
        "\n"
        "https://www.sec.gov/b.txt\n"
        "https://www.sec.gov/a.txt\n"
    )
    assert fetch.read_list(list_file) == [
        "https://www.sec.gov/a.txt",
        "https://www.sec.gov/b.txt",
    ]


# The probe


def test_probe_stops_without_contact_string(monkeypatch, capsys):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    monkeypatch.setattr(probe, "SecClient", refuse_to_make_a_client)
    assert probe.main() == 2
    assert "SEC_USER_AGENT is not set" in capsys.readouterr().err


@pytest.mark.parametrize(
    "statuses, expected",
    [([200, 200, 200], True), ([200, 503, 200], False), ([None, 200, 200], False)],
)
def test_probe_is_green_only_if_all_three_hosts_answer_200(
    make_client, statuses, expected
):
    client, sec = make_client(statuses=statuses)
    assert probe.run_probe(client) == expected
    assert [address for _, address, _ in sec.requests] == probe.ADDRESSES


def test_probe_after_two_refusals_asks_no_further_host(make_client, capsys):
    client, sec = make_client(statuses=[403, 403])
    assert probe.run_probe(client) is False
    assert len(sec.requests) == 2
    assert "efts.sec.gov: not asked" in capsys.readouterr().out
