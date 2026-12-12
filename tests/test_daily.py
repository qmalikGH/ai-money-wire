"""Tests for the daily run of package 008.

None of them sends a request. A table answers in place of the SEC, stand-ins
answer in place of the model, and a fake clock lets no test wait.
"""

from datetime import UTC, date, datetime

import pytest
from conftest import CONTACT_STRING, FakeClock
from test_collector import index_line, listing
from test_extraction import (
    INSTRUCTIONS,
    QUOTE_A,
    TEXT_A,
    TEXT_B,
    YES_A,
    A,
    B,
    C,
    FakeService,
    TableSec,
    submission,
)
from test_names import FakeNames

from collector import collect
from collector.files import RUN_LOG_NAME as COLLECTOR_RUN_LOG_NAME
from daily import run
from daily.files import RUN_COLUMNS
from extraction.files import (
    NAME_CHECK_LOG_NAME,
    RUN_LOG_NAME,
    append_row,
    read_rows,
)
from extraction.files import (
    RUN_COLUMNS as ANSWER_RUN_COLUMNS,
)
from extraction.service import BatchService, ServiceFailed
from source_check.filings import submission_address
from source_check.sec_client import SecClient

# A Saturday. The seven days before it are 2026-12-05 to 2026-12-11.
NOW = datetime(2026, 12, 12, 7, 23, tzinfo=UTC)
THURSDAY = "2026-12-10"
FRIDAY = "2026-12-11"
REQUEST_LOG_NAME = "requests-2026-12.csv"


def sec_table():
    """The SEC has an index for Thursday, with A and B, and for Friday, with C."""
    thursday = [index_line("8-K", "Alpha", "1", A, THURSDAY)]
    thursday.append(index_line("8-K", "Beta", "2", B, THURSDAY))
    friday = [index_line("8-K", "Gamma", "3", C, FRIDAY)]
    return {
        collect.listing_address(THURSDAY): (200, listing(THURSDAY, FRIDAY)),
        collect.daily_index_address(THURSDAY): (200, "\n".join(thursday).encode()),
        collect.daily_index_address(FRIDAY): (200, "\n".join(friday).encode()),
        submission_address("1", A): (200, submission(A, TEXT_A)),
        submission_address("2", B): (200, submission(B, TEXT_B)),
        submission_address("3", C): (200, submission(C, TEXT_B)),
    }


class World:
    """The folders of a run in a temporary folder, with stand-ins for every service."""

    def __init__(self, folder):
        self.folder = folder
        self.clock = FakeClock()
        self.sec = TableSec(sec_table())
        self.batches = FakeService({A: YES_A})
        self.names = FakeNames()
        # What the stand-in for the tests and the check programs reports as failed
        self.failed_checks = []
        self.rebuilds = 0
        (folder / "instructions.md").write_text(INSTRUCTIONS)
        self.parts = run.Parts(
            collect_client=lambda: self.client("collect", "collector"),
            answer_client=lambda: self.client("answer", "extraction"),
            batches=self.batches,
            names=self.names,
            rebuild=self.rebuild,
            checks=lambda: list(self.failed_checks),
            collector_data=folder / "collector",
            collector_cache=folder / "collector-cache",
            extraction_data=folder / "extraction",
            instructions=folder / "instructions.md",
            run_log=folder / "daily" / "runs.csv",
            built=(folder / "page.txt",),
            pause=self.clock.sleep,
        )

    def client(self, program, package):
        return SecClient(
            program,
            CONTACT_STRING,
            log_path=self.folder / package / REQUEST_LOG_NAME,
            cache_folder=self.folder / f"{package}-cache",
            send=self.sec,
            clock=self.clock,
            project_folder=self.folder,
        )

    def rebuild(self):
        """Stands in for the numbers file and the page: a file made from the answers."""
        self.rebuilds += 1
        answers = self.answers()
        labels = sorted(f"{row['accession']} {row['label']}" for row in answers)
        (self.folder / "page.txt").write_text("\n".join(labels))

    def run(self, started_by="hand"):
        # Each run an hour after the one before
        self.clock.seconds += 3600
        return run.daily_run(started_by, NOW, self.parts)

    def answers(self):
        return read_rows(self.folder / "extraction" / "answers-2026-12.csv")

    def filings(self):
        return read_rows(self.folder / "collector" / "filings-2026-12.csv")

    def data(self):
        """Every file that is not a log and not in a cache, with its content."""
        return {
            path: path.read_bytes()
            for path in sorted(self.folder.rglob("*"))
            if path.is_file()
            and not any(part.endswith("-cache") for part in path.parts)
            and path.name not in ("runs.csv", REQUEST_LOG_NAME, NAME_CHECK_LOG_NAME)
        }


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


# Which days


def test_the_window_is_the_last_seven_days_that_are_over_the_oldest_first():
    days = run.window(NOW.date())
    assert days == [f"2026-12-{day:02}" for day in range(5, 12)]


def test_the_window_holds_no_day_before_the_fifth_of_december():
    assert run.window(date(2026, 12, 7)) == ["2026-12-05", "2026-12-06"]
    assert run.window(date(2026, 12, 5)) == []


# A run that goes through


def test_a_run_collects_and_answers_every_day_and_logs_one_row(world):
    row = world.run()

    assert [f["accession"] for f in world.filings()] == [A, B, C]
    assert [a["label"] for a in world.answers()] == ["yes", "no", "no"]
    assert row["outcome"] == "published"
    assert (row["first_day"], row["last_day"]) == ("2026-12-05", FRIDAY)
    assert (row["fetched"], row["answered"], row["new_rows"]) == (3, 3, 1)
    assert (row["failed"], row["sec_requests"]) == (0, 6)
    assert row["cost"] > 0
    assert read_rows(world.parts.run_log) == [
        {column: str(value) for column, value in row.items()}
    ]
    assert list(row) == RUN_COLUMNS


def test_no_filing_is_requested_twice_and_the_listing_once(world):
    world.run()

    assert sorted(world.sec.requests) == sorted(sec_table())
    # The answer program read every cut from the Collector's cache
    answer_runs = read_rows(world.folder / "extraction" / RUN_LOG_NAME)
    assert [r["sec_requests"] for r in answer_runs] == ["0", "0"]


def test_every_run_of_the_collector_and_the_answer_program_has_its_own_name(world):
    world.run()

    collected = read_rows(world.folder / "collector" / COLLECTOR_RUN_LOG_NAME)
    answered = read_rows(world.folder / "extraction" / RUN_LOG_NAME)
    # Five days without an index, two with one. Only those two have filings to answer
    assert len({r["run"] for r in collected}) == len(collected) == 7
    assert [r["filings"] for r in answered] == [THURSDAY, FRIDAY]


def test_the_quote_is_checked_for_names_and_never_printed(world, capsys):
    row = world.run()

    assert world.names.asked == [QUOTE_A]
    printed = capsys.readouterr().out + run.summary(row)
    assert QUOTE_A not in printed
    assert "Outcome: published" in run.summary(row)


def test_a_quote_that_names_a_person_is_not_stored_and_is_no_new_row(world):
    world.names.names_a_person = True
    row = world.run()

    assert [a["quote_check"] for a in world.answers()] == ["names a person", "", ""]
    assert all(a["quote"] == "" for a in world.answers())
    assert (row["answered"], row["new_rows"]) == (3, 0)


# Criterion 3


def test_a_second_run_fetches_nothing_asks_nothing_and_changes_only_the_logs(world):
    world.run()
    before, sent, asked = world.data(), len(world.batches.sent), len(world.names.asked)
    world.sec.requests.clear()

    row = world.run("schedule")

    assert world.data() == before
    # One request: the listing, to learn whether a day without filings has an index now
    assert world.sec.requests == [collect.listing_address(THURSDAY)]
    assert (len(world.batches.sent), len(world.names.asked)) == (sent, asked)
    assert row["outcome"] == "nothing new"
    assert (row["fetched"], row["answered"], row["cost"]) == (0, 0, 0)


# Criterion 5


def test_a_batch_that_has_not_ended_is_noted_and_read_by_the_next_run(world):
    world.batches.fail_results = "not ended after 120 minutes of waiting"
    row = world.run()

    assert row["outcome"] == "waiting"
    notes = sorted(p.name for p in run.pending_notes(world.parts))
    assert notes == [
        f"pending-haiku-{THURSDAY}.json",
        f"pending-haiku-{FRIDAY}.json",
    ]
    assert world.answers() == []

    world.batches.fail_results = ""
    row = world.run("schedule")

    assert row["outcome"] == "published"
    assert (row["fetched"], row["answered"]) == (0, 3)
    # Two batches in all, one per day: none was sent a second time
    assert len(world.batches.sent) == 2
    assert run.pending_notes(world.parts) == []


def test_the_wait_limit_counts_for_all_batches_of_a_run_together():
    class NeverEnds:
        def retrieve(self, batch_id):
            counts = type("Counts", (), {"processing": 1, "succeeded": 0})
            return type(
                "Batch",
                (),
                {"processing_status": "in_progress", "request_counts": counts},
            )

    client = type("Client", (), {"messages": type("M", (), {"batches": NeverEnds()})})
    waits = []
    service = BatchService(client, sleep=waits.append, max_wait_seconds=120)

    with pytest.raises(ServiceFailed, match="not ended after 2 minutes"):
        service.results("batch-1")
    looks_at_the_first = len(waits)
    with pytest.raises(ServiceFailed):
        service.results("batch-2")

    # The second batch gets one look and no more waiting
    assert looks_at_the_first == 4
    assert len(waits) == looks_at_the_first


# Criterion 8


def test_at_the_budget_nothing_is_sent_to_the_model_or_to_the_sec(world):
    spent = dict.fromkeys(ANSWER_RUN_COLUMNS, 0)
    spent.update(run="answer-20261203T101500Z", filings="2026-12-02", cost=15)
    append_row(spent, world.folder / "extraction" / RUN_LOG_NAME, ANSWER_RUN_COLUMNS)

    row = world.run("schedule")

    assert row["outcome"] == "stopped: budget"
    assert "15.00 dollars" in row["note"]
    assert world.sec.requests == []
    assert (world.batches.sent, world.names.asked) == ([], [])


def test_money_spent_in_another_month_does_not_count(world):
    spent = dict.fromkeys(ANSWER_RUN_COLUMNS, 0)
    spent.update(run="answer-20261130T101500Z", filings="2026-11-30", cost=15)
    append_row(spent, world.folder / "extraction" / RUN_LOG_NAME, ANSWER_RUN_COLUMNS)

    assert world.run()["outcome"] == "published"


# Criterion 9


def test_after_a_failed_check_only_the_logs_of_the_run_are_kept(world):
    world.failed_checks = ["page.check"]
    row = world.run()

    assert row["outcome"] == "failed check"
    assert row["note"] == "failed: page.check"
    # What the run did is in its row, and nothing of it is in the data
    assert (row["fetched"], row["answered"]) == (3, 3)
    assert world.data() == {world.folder / "instructions.md": INSTRUCTIONS.encode()}
    assert len(read_rows(world.folder / "collector" / COLLECTOR_RUN_LOG_NAME)) == 7
    assert len(read_rows(world.folder / "extraction" / RUN_LOG_NAME)) == 2
    assert [r["outcome"] for r in read_rows(world.parts.run_log)] == ["failed check"]


def test_a_failed_check_puts_the_data_back_as_it_was_before_the_run(world):
    # Thursday is stored by a first run. Friday's index comes out later.
    friday_index = world.sec.answers.pop(collect.daily_index_address(FRIDAY))
    world.sec.answers[collect.listing_address(THURSDAY)] = (200, listing(THURSDAY))
    world.run()
    before = world.data()

    world.sec.answers[collect.daily_index_address(FRIDAY)] = friday_index
    world.sec.answers[collect.listing_address(THURSDAY)] = (
        200,
        listing(THURSDAY, FRIDAY),
    )
    world.failed_checks = ["the tests"]
    row = world.run()

    assert (row["outcome"], row["fetched"]) == ("failed check", 1)
    assert world.data() == before


def test_after_a_failed_run_the_schedule_rests_until_a_run_by_hand(world):
    world.failed_checks = ["extraction.check"]
    world.run("schedule")
    world.failed_checks = []
    world.sec.requests.clear()
    rebuilds = world.rebuilds

    first = world.run("schedule")
    second = world.run("schedule")

    assert (first["outcome"], second["outcome"]) == ("resting", "resting")
    assert world.sec.requests == []
    assert world.rebuilds == rebuilds
    assert world.filings() == []

    by_hand = world.run("hand")
    again = world.run("schedule")

    assert (by_hand["outcome"], by_hand["answered"]) == ("published", 3)
    assert again["outcome"] == "nothing new"
    outcomes = [r["outcome"] for r in read_rows(world.parts.run_log)]
    assert outcomes == [
        "failed check",
        "resting",
        "resting",
        "published",
        "nothing new",
    ]


def test_a_run_that_breaks_off_keeps_only_its_logs_and_the_kind_of_error(world):
    def broken():
        raise RuntimeError(f"cannot build with {QUOTE_A}")

    world.parts.rebuild = broken
    row = world.run()

    assert (row["outcome"], row["note"]) == ("broke off", "error: RuntimeError")
    assert row["fetched"] == 3
    assert world.filings() == []
    assert [r["outcome"] for r in read_rows(world.parts.run_log)] == ["broke off"]
    assert world.run("schedule")["outcome"] == "resting"


def test_a_note_of_a_batch_comes_back_when_the_run_that_read_it_fails(world):
    world.batches.fail_results = "not ended after 120 minutes of waiting"
    world.run()
    notes = run.remember(run.pending_notes(world.parts))

    world.batches.fail_results = ""
    world.failed_checks = ["the tests"]
    assert world.run()["outcome"] == "failed check"

    assert run.remember(run.pending_notes(world.parts)) == notes
    assert world.answers() == []

    world.failed_checks = []
    row = world.run()

    assert (row["outcome"], row["answered"]) == ("published", 3)
    # The answers were read a second time. No batch was sent a second time
    assert len(world.batches.sent) == 2


# The SEC says no


def test_after_a_refusal_the_run_goes_to_no_further_day(world):
    world.sec.answers[submission_address("1", A)] = (403, None)
    world.sec.answers[submission_address("2", B)] = (403, None)

    row = world.run()

    assert collect.daily_index_address(FRIDAY) not in world.sec.requests
    assert "the SEC refused a request on 2026-12-10" in row["note"]
    assert (row["outcome"], row["fetched"], row["failed"]) == ("nothing new", 0, 2)
    assert [f["status"] for f in world.filings()] == ["failed", "failed"]


# The words of the command


@pytest.mark.parametrize("words", [[], ["tomorrow"], ["hand", "schedule"]])
def test_the_program_wants_one_word_schedule_or_hand(words, capsys):
    assert run.main(words) == 2
    assert "Usage" in capsys.readouterr().err


def test_without_a_key_the_program_sends_nothing(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert run.main(["hand"]) == 2
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().err


def test_the_checks_get_no_secret(monkeypatch):
    seen = []

    def fake_run(command, env, **kwargs):
        seen.append(env)
        return type("Result", (), {"returncode": 1 if "pytest" in command else 0})

    monkeypatch.setenv("ANTHROPIC_API_KEY", "a-key")
    monkeypatch.setenv("SEC_USER_AGENT", CONTACT_STRING)
    monkeypatch.setattr(run.subprocess, "run", fake_run)

    assert run.run_checks() == ["the tests"]
    assert len(seen) == len(run.CHECKS)
    assert all("ANTHROPIC_API_KEY" not in env for env in seen)
    assert all("SEC_USER_AGENT" not in env for env in seen)
