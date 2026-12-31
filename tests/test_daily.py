"""Tests for the daily run of package 008.

None of them sends a request. A table answers in place of the SEC, stand-ins
answer in place of the model, a folder of tables stands in for the database,
and a fake clock lets no test wait.
"""

import json
import subprocess
from datetime import UTC, date, datetime, timedelta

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
from test_fields_answer import fields as fields_answer
from test_names import FakeNames
from test_rates import ecb

from collector import collect
from daily import check, commit, run
from daily.files import RUN_COLUMNS
from database.store import FolderStore, StoreError
from database.tables import TABLES, table, text_row
from deals import rates
from deals.files import SEC_LIST_ADDRESS
from deals.seats import SUBMISSIONS_ADDRESS
from extraction.files import MONTHLY_BUDGET, paid_runs
from extraction.files import RUN_COLUMNS as ANSWER_RUN_COLUMNS
from extraction.service import BatchService, Reply, ServiceFailed
from fields.files import PAGE_RUN
from page import story_data
from source_check.filings import submission_address
from source_check.sec_client import PROJECT_FOLDER, SecClient

# A Saturday. The seven days before it are 2026-12-05 to 2026-12-11.
NOW = datetime(2026, 12, 12, 7, 23, tzinfo=UTC)
THURSDAY = "2026-12-10"
FRIDAY = "2026-12-11"


# The business address of Alpha in the SEC's JSON service
SEAT_1 = SUBMISSIONS_ADDRESS.format(1)
SEAT_ANSWER = json.dumps(
    {
        "addresses": {
            "business": {"city": "REDMOND", "stateOrCountry": "WA", "zipCode": "98052"}
        }
    }
).encode()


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
        # The seat of Alpha, whose filing becomes a row of the page (spec 015)
        SEAT_1: (200, SEAT_ANSWER),
    }


# The fields of filing A, each quote from TEXT_A
FIELDS_A = fields_answer(
    other_party="a leading AI laboratory",
    other_party_quote=QUOTE_A,
    who_pays="not stated",
    who_pays_quote="",
    who_pays_document="",
    kind_quote="100 megawatts of computing capacity",
    amount="100",
    amount_unit="MW",
    amount_quote="to deliver 100 megawatts",
    status_quote="Alpha Corp signed an agreement",
)


class FakeFields:
    """Answers every request for fields with the fields of filing A."""

    def __init__(self):
        self.fail = ""
        self.asked = []
        self.fields = FIELDS_A

    def ask(self, params):
        self.asked.append(params["messages"][0]["content"])
        if self.fail:
            raise ServiceFailed(self.fail)
        return Reply(
            stop_reason="end_turn",
            text=json.dumps(self.fields),
            tokens_in=1000,
            tokens_out=200,
        )


class CheckedStore(FolderStore):
    """A folder of tables that refuses, as the database does, an answer or the
    fields of a filing that the table filings does not hold."""

    def replace(self, tables):
        filings = tables["filings"] if "filings" in tables else self.rows("filings")
        stored = {row["accession"] for row in filings}
        for name in ("answers", "fields"):
            if any(row["accession"] not in stored for row in tables.get(name, [])):
                raise StoreError(f"{name}: a row without its filing")
        super().replace(tables)


class World:
    """A folder of tables for the database, the files of a run in a temporary
    folder, and stand-ins for every service."""

    def __init__(self, folder):
        self.folder = folder
        self.store = CheckedStore(folder / "database")
        self.clock = FakeClock()
        self.sec = TableSec(sec_table())
        self.batches = FakeService({A: YES_A})
        self.names = FakeNames()
        self.single = FakeFields()
        # What the stand-in for the tests and the check programs reports as failed
        self.failed_checks = []
        self.rebuilds = 0
        self.started = 0
        # The file of the ECB (spec 025), or None: it does not answer
        self.ecb = None
        self.rates_asked = 0
        (folder / "instructions.md").write_text(INSTRUCTIONS)
        (folder / "fields.md").write_text("Record the fields.")
        (folder / "party.md").write_text("Is this the name of a person?")
        self.parts = run.Parts(
            store=self.store,
            collect_client=lambda: self.client("collect", "collector"),
            answer_client=lambda: self.client("answer", "extraction"),
            batches=self.batches,
            names=self.names,
            fields_client=lambda: self.client("fields", "fields"),
            single=self.single,
            rebuild=self.rebuild,
            checks=lambda: list(self.failed_checks),
            deals_client=lambda: self.client("deals", "deals"),
            rates_file=self.rates_file,
            collector_cache=folder / "collector-cache",
            instructions=folder / "instructions.md",
            fields_instructions=folder / "fields.md",
            party_check=folder / "party.md",
            built=(folder / "page.txt",),
            copy_folder=folder / "copy",
            pause=self.clock.sleep,
        )

    def rates_file(self) -> bytes:
        """The ECB does not answer, unless a test gives its file."""
        self.rates_asked += 1
        if self.ecb is None:
            raise rates.RatesError("the ECB did not answer")
        return self.ecb

    def client(self, program, package):
        return SecClient(
            program,
            CONTACT_STRING,
            cache_folder=self.folder / f"{package}-cache",
            send=self.sec,
            clock=self.clock,
            project_folder=self.folder,
            store=self.store,
        )

    def rebuild(self):
        """Stands in for the numbers file and the page: a file made from the answers."""
        self.rebuilds += 1
        answers = self.answers()
        labels = sorted(f"{row['accession']} {row['label']}" for row in answers)
        (self.folder / "page.txt").write_text("\n".join(labels))

    def run(self, started_by="hand", now=None):
        # Each run an hour after the one before, so each has a name of its own
        self.clock.seconds += 3600
        self.started += 1
        now = now or NOW + timedelta(hours=self.started - 1)
        return run.daily_run(started_by, now, self.parts)

    def answers(self):
        return self.store.rows("answers")

    def fields(self):
        return self.store.rows("fields")

    def filings(self):
        return self.store.rows("filings")

    def runs(self):
        """The log of the daily run."""
        return self.store.rows("daily_runs")

    def data(self):
        """Every table that is not a log, and every file outside the tables, the
        copy and the caches, with its content."""
        # The run logs have a key, the run, and are logs all the same
        tables = {
            spec.name: self.store.rows(spec.name)
            for spec in TABLES
            if not spec.is_log and not spec.name.endswith("_runs")
        }
        outside = ("database", "copy")
        files = {
            path.relative_to(self.folder).as_posix(): path.read_bytes()
            for path in sorted(self.folder.rglob("*"))
            if path.is_file()
            and path.relative_to(self.folder).parts[0] not in outside
            and not any(part.endswith("-cache") for part in path.parts)
        }
        return tables | files

    def copy_matches(self):
        """True if the copy holds every table as the database does."""
        copy = FolderStore(self.folder / "copy")
        return all(
            copy.rows(spec.name) == self.store.rows(spec.name) for spec in TABLES
        )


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


# No filing day for too long (spec 009)


def test_a_run_that_finds_nothing_new_passes_while_a_filing_day_is_recent(world):
    world.run()
    # Wednesday: Friday is the newest filing day, five days ago
    row = world.run(now=datetime(2026, 12, 16, 7, 23, tzinfo=UTC))
    assert row["outcome"] == "nothing new"


def test_a_run_fails_when_the_newest_filing_day_is_more_than_five_days_old(world):
    world.run()
    data = world.data()
    # Thursday: Friday is six days ago, and the SEC lists no newer day
    row = world.run(now=datetime(2026, 12, 17, 7, 23, tzinfo=UTC))

    assert row["outcome"] == "no filing day"
    assert row["note"] == "the newest filing day is 2026-12-11, 6 days ago"
    # Nothing is put back and nothing is lost
    assert world.data() == data


def test_no_filing_day_does_not_rest_the_schedule(world):
    world.run()
    world.run(started_by="schedule", now=datetime(2026, 12, 17, 7, 23, tzinfo=UTC))
    row = world.run(
        started_by="schedule", now=datetime(2026, 12, 17, 13, 23, tzinfo=UTC)
    )
    assert row["outcome"] == "no filing day"


def test_a_world_without_a_stored_filing_does_not_fail_for_this(world):
    world.sec = TableSec({collect.listing_address(THURSDAY): (200, listing())})
    row = world.run()
    assert row["outcome"] == "nothing new"


def test_no_filing_day_shows_as_failed_on_github_and_keeps_its_files():
    assert run.exit_code("no filing day") == 1
    assert run.exit_code("nothing new") == 0
    # Its files passed the checks, so the workflow commits its logs
    assert run.NO_FILING_DAY in run.PASSED


# A run that goes through


def test_a_run_collects_and_answers_every_day_and_logs_one_row(world):
    row = world.run()

    assert [f["accession"] for f in world.filings()] == [A, B, C]
    assert [a["label"] for a in world.answers()] == ["yes", "no", "no"]
    assert row["outcome"] == "published"
    assert (row["first_day"], row["last_day"]) == ("2026-12-05", FRIDAY)
    assert (row["fetched"], row["answered"], row["new_rows"]) == (3, 3, 1)
    # Six requests for the filings, and one for the seat of Alpha
    assert (row["failed"], row["sec_requests"]) == (0, 7)
    assert row["cost"] > 0
    assert world.runs() == [text_row(table("daily_runs"), row)]
    assert list(row) == RUN_COLUMNS
    # The copy holds every table as the database does after the run
    assert world.copy_matches()


def test_no_filing_is_requested_twice_and_the_listing_once(world):
    world.run()

    assert sorted(world.sec.requests) == sorted(sec_table())
    # The answer program read every cut from the Collector's cache
    answer_runs = world.store.rows("answer_runs")
    assert [r["sec_requests"] for r in answer_runs] == ["0", "0"]


def test_every_run_of_the_collector_and_the_answer_program_has_its_own_name(world):
    world.run()

    collected = world.store.rows("collector_runs")
    answered = world.store.rows("answer_runs")
    # Five days without an index, two with one. Only those two have filings to answer
    assert len({r["run"] for r in collected}) == len(collected) == 7
    assert [r["filings"] for r in answered] == [THURSDAY, FRIDAY]


def test_the_quote_is_checked_for_names_and_never_printed(world, capsys):
    row = world.run()

    assert world.names.asked[0] == QUOTE_A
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
    assert (row["new_deals"], row["joined_deals"]) == (0, 0)


# The fields of the rows (spec 009, criterion 9)


def test_a_run_asks_for_the_fields_of_each_new_row_in_the_same_run(world):
    row = world.run()

    # Only filing A is a row. Its cut came from the Collector's cache
    assert len(world.single.asked) == 1 and A in world.single.asked[0]
    assert [(f["accession"], f["state"]) for f in world.fields()] == [(A, "answered")]
    assert world.fields()[0]["other_party"] == "a leading AI laboratory"
    assert (row["sec_requests"], row["failed"]) == (7, 0)
    fields_runs = world.store.rows("field_runs")
    assert [r["filings"] for r in fields_runs] == [PAGE_RUN]
    # Each quote of a field and the name of the other party were checked
    checked = world.store.rows("field_name_checks")
    assert len(checked) == 5
    assert "Name: a leading AI laboratory" in world.names.asked[-1]
    paid = float(fields_runs[0]["cost"]) + sum(float(c["cost"]) for c in checked)
    assert row["cost"] > paid > 0


def test_a_second_run_asks_for_no_fields(world):
    world.run()

    world.run("schedule")

    assert len(world.single.asked) == 1
    assert len(world.store.rows("field_runs")) == 1


def test_a_row_whose_fields_got_no_answer_is_asked_again_by_the_next_run(world):
    world.single.fail = "the service is busy"
    first = world.run()

    assert first["outcome"] == "published"
    assert "no answer for the fields" in first["note"]
    assert world.fields() == []

    world.single.fail = ""
    second = world.run("schedule")

    # Nothing was fetched or labelled, and the page still changed
    assert (second["fetched"], second["answered"]) == (0, 0)
    assert second["outcome"] == "published"
    assert [f["state"] for f in world.fields()] == ["answered"]


def test_a_field_whose_quote_names_a_person_is_not_stored(world):
    world.names.names_a_person = True
    world.run()

    stored = world.fields()[0]
    assert stored["state"] == "answered"
    assert stored["other_party"] == "" and stored["kind"] == ""
    assert stored["kind_check"] == "names a person"
    # A value without a quote needs no check
    assert stored["who_pays"] == "not stated"


def test_the_fields_count_in_the_budget_and_the_measurement_does_not(world):
    measured = dict.fromkeys(ANSWER_RUN_COLUMNS, 0)
    measured.update(run="fields.answer-20261213T101500Z", filings="sets-test")
    measured["cost"] = MONTHLY_BUDGET
    world.store.add("field_runs", [measured])

    assert world.run()["outcome"] == "published"

    for_rows = measured | {"run": "fields-20261213T111500Z", "filings": PAGE_RUN}
    world.store.add("field_runs", [for_rows])
    row = world.run("schedule")

    assert row["outcome"] == "stopped: budget"


def test_when_the_run_stops_early_no_fields_are_asked_for(world):
    world.batches.fail_create = "the key is not valid"

    world.run()

    assert world.single.asked == []


# Criterion 5


def test_a_batch_that_has_not_ended_is_noted_and_read_by_the_next_run(world):
    world.batches.fail_results = "not ended after 120 minutes of waiting"
    row = world.run()

    assert row["outcome"] == "waiting"
    notes = [(r["model"], r["filings"]) for r in world.store.rows("pending_batches")]
    assert notes == [("haiku", THURSDAY), ("haiku", FRIDAY)]
    assert world.answers() == []

    world.batches.fail_results = ""
    row = world.run("schedule")

    assert row["outcome"] == "published"
    assert (row["fetched"], row["answered"]) == (0, 3)
    # Two batches in all, one per day: none was sent a second time
    assert len(world.batches.sent) == 2
    assert world.store.rows("pending_batches") == []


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


def spend_the_budget(world, cost=MONTHLY_BUDGET):
    """Adds a run of the answer program that cost the whole budget of December,
    or the dollars given."""
    spent = dict.fromkeys(ANSWER_RUN_COLUMNS, 0)
    spent.update(run="answer-20261203T101500Z", filings="2026-12-02", cost=cost)
    world.store.add("answer_runs", [spent])


def test_at_the_budget_nothing_is_sent_to_the_model_or_to_the_sec(world):
    spend_the_budget(world)

    row = world.run("schedule")

    assert row["outcome"] == "stopped: budget"
    assert f"{MONTHLY_BUDGET:.2f} dollars" in row["note"]
    assert world.sec.requests == []
    assert (world.batches.sent, world.names.asked) == ([], [])


def test_a_month_that_has_cost_15_dollars_still_sends_its_batches(world):
    """Q raised the budget from 15 to 20 dollars a month (spec 021)."""
    assert MONTHLY_BUDGET == 20
    spend_the_budget(world, 15)

    row = world.run("schedule")

    assert row["outcome"] != "stopped: budget"
    assert world.batches.sent


def test_at_the_budget_a_batch_that_waits_is_still_read(world):
    world.batches.fail_results = "not ended after 120 minutes of waiting"
    assert world.run()["outcome"] == "waiting"
    spend_the_budget(world)
    world.sec.requests.clear()

    world.batches.fail_results = ""
    row = world.run("schedule")

    # The two batches are paid for, so their answers are read
    assert (row["outcome"], row["answered"]) == ("stopped: budget", 3)
    assert [a["label"] for a in world.answers()] == ["yes", "no", "no"]
    assert world.store.rows("pending_batches") == []
    # Nothing new: no batch, and no request to the SEC but the one for the
    # seat of Alpha, whose filing became a row of the page in this run
    assert len(world.batches.sent) == 2
    assert world.sec.requests == [SEAT_1]


def test_money_spent_in_another_month_does_not_count(world):
    spent = dict.fromkeys(ANSWER_RUN_COLUMNS, 0)
    spent.update(run="answer-20261130T101500Z", filings="2026-11-30", cost=15)
    world.store.add("answer_runs", [spent])

    assert world.run()["outcome"] == "published"


# Criterion 9


def test_after_a_failed_check_only_the_logs_of_the_run_are_kept(world):
    world.failed_checks = ["page.check"]
    row = world.run()

    assert row["outcome"] == "failed check"
    assert row["note"] == "failed: page.check"
    # What the run did is in its row, and nothing of it is in the data
    assert (row["fetched"], row["answered"]) == (3, 3)
    data = world.data()
    assert all(data[name] == [] for name in run.DATA_TABLES)
    assert sorted(name for name in data if "." in name) == [
        "fields.md",
        "instructions.md",
        "party.md",
    ]
    # The notes of the two batches stay: they are paid for, and the next run reads them
    notes = [(r["model"], r["filings"]) for r in data["pending_batches"]]
    assert notes == [("haiku", THURSDAY), ("haiku", FRIDAY)]
    assert len(world.store.rows("collector_runs")) == 7
    assert len(world.store.rows("answer_runs")) == 2
    assert [r["outcome"] for r in world.runs()] == ["failed check"]
    # The copy holds the tables as they were put back
    assert world.copy_matches()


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
    # Only the note of Friday's batch is new: it is paid for, and the next run reads it
    after = world.data()
    assert [r["filings"] for r in after.pop("pending_batches")] == [FRIDAY]
    assert before.pop("pending_batches") == []
    assert after == before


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
    # The run by hand read the two batches of the failed run. It sent none again
    assert len(world.batches.sent) == 2
    outcomes = [r["outcome"] for r in world.runs()]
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
    assert [r["outcome"] for r in world.runs()] == ["broke off"]
    assert world.run("schedule")["outcome"] == "resting"


def test_a_kind_of_deal_without_a_group_keeps_the_last_good_page(world):
    """Spec 018, criterion 3: no wrong sum is published, and the run is not silent."""
    page = world.parts.built[0]
    page.write_text("the last good page")

    def build_with_an_unknown_kind():
        page.write_text("half a page")
        story_data.group_of("deal-1", "barter")

    world.parts.rebuild = build_with_an_unknown_kind
    row = world.run("schedule")

    assert (row["outcome"], row["note"]) == ("broke off", "error: UnknownKind")
    assert run.exit_code(row["outcome"]) == 1
    assert page.read_text() == "the last good page"
    assert world.filings() == []
    assert world.run("schedule")["outcome"] == "resting"


def test_a_note_of_a_batch_comes_back_when_the_run_that_read_it_fails(world):
    world.batches.fail_results = "not ended after 120 minutes of waiting"
    world.run()
    notes = world.store.rows("pending_batches")
    assert len(notes) == 2

    world.batches.fail_results = ""
    world.failed_checks = ["the tests"]
    assert world.run()["outcome"] == "failed check"

    assert world.store.rows("pending_batches") == notes
    assert world.answers() == []

    world.failed_checks = []
    row = world.run()

    assert (row["outcome"], row["answered"]) == ("published", 3)
    # The answers were read a second time. No batch was sent a second time
    assert len(world.batches.sent) == 2


def test_a_batch_is_read_after_the_run_that_stored_its_filings_failed(world):
    # The run stores the filings, reads their answers and fails: the filings and
    # the answers go back, the notes of the paid batches stay (spec 022)
    world.failed_checks = ["the tests"]
    assert world.run()["outcome"] == "failed check"
    assert world.filings() == []
    assert len(world.store.rows("pending_batches")) == 2

    world.failed_checks = []
    row = world.run()

    assert (row["outcome"], row["answered"]) == ("published", 3)
    assert len(world.answers()) == 3
    assert world.store.rows("pending_batches") == []
    # Read again, and not sent again
    assert len(world.batches.sent) == 2
    # Both readings are in the log, and the budget counts the first (spec 023)
    runs = world.store.rows("answer_runs")
    assert len(runs) == 4
    assert paid_runs(runs) == runs[:2]


def test_a_batch_waits_while_one_of_its_filings_cannot_be_fetched(world):
    world.failed_checks = ["the tests"]
    world.run()
    world.failed_checks = []
    notes = world.store.rows("pending_batches")
    fetched = world.sec.answers[submission_address("2", B)]
    world.sec.answers[submission_address("2", B)] = (500, None)

    row = world.run()

    # Thursday's batch holds B: read now, the answer for B would be lost
    assert row["outcome"] == "waiting"
    assert world.store.rows("pending_batches") == notes[:1]
    assert {r["accession"] for r in world.answers()} == {C}

    world.sec.answers[submission_address("2", B)] = fetched
    row = world.run()

    assert (row["outcome"], row["answered"]) == ("published", 2)
    assert world.store.rows("pending_batches") == []
    assert len(world.batches.sent) == 2


def test_a_filing_fetched_after_its_days_batch_was_sent_is_asked_for_too(world):
    # B cannot be fetched in the first run, so Thursday's batch holds only A
    fetched = world.sec.answers[submission_address("2", B)]
    world.sec.answers[submission_address("2", B)] = (500, None)
    world.batches.fail_results = "not ended after 120 minutes of waiting"
    assert world.run()["outcome"] == "waiting"
    assert [set(requests) for requests in world.batches.sent] == [{A}, {C}]

    world.sec.answers[submission_address("2", B)] = fetched
    world.batches.fail_results = ""
    row = world.run()

    # The run read the batch with A and then sent a batch with B alone
    assert [set(requests) for requests in world.batches.sent] == [{A}, {C}, {B}]
    assert (row["outcome"], row["fetched"], row["answered"]) == ("published", 1, 3)
    assert sorted(a["accession"] for a in world.answers()) == sorted([A, B, C])
    assert world.store.rows("pending_batches") == []


def test_a_batch_is_read_also_when_its_day_has_left_the_seven_days(world):
    world.batches.fail_results = "not ended after 120 minutes of waiting"
    assert world.run()["outcome"] == "waiting"

    # The next run comes ten days later: after a rest, or after the budget stopped it
    world.batches.fail_results = ""
    later = datetime(2026, 12, 22, 7, 23, tzinfo=UTC)
    assert THURSDAY not in run.window(later.date())
    row = world.run(now=later)

    assert (row["outcome"], row["answered"]) == ("published", 3)
    assert world.store.rows("pending_batches") == []
    assert len(world.batches.sent) == 2


def test_only_a_note_of_a_filing_day_makes_a_run_wait(world):
    # A session may have sent a batch for the trial. The daily run leaves it alone
    trial = {"model": "haiku", "filings": "trial", "note": {}}
    world.store.replace({"pending_batches": [trial]})

    assert world.run()["outcome"] == "published"
    assert [r["filings"] for r in world.store.rows("pending_batches")] == ["trial"]


# Failed answers


def test_an_answer_that_failed_for_good_is_not_asked_again(world):
    # As for a filing that is too long for the model
    too_long = Reply(error="error from the service: invalid_request_error")
    world.batches.replies[C] = too_long
    assert world.run()["failed"] == 1
    before, sent = world.data(), len(world.batches.sent)
    world.sec.requests.clear()

    row = world.run("schedule")

    assert row["outcome"] == "nothing new"
    assert len(world.batches.sent) == sent
    assert world.sec.requests == [collect.listing_address(THURSDAY)]
    assert world.data() == before


def test_an_answer_that_failed_while_the_service_was_busy_is_asked_again(world):
    world.batches.replies[C] = Reply(error="error from the service: overloaded_error")
    assert world.run()["failed"] == 1
    world.sec.requests.clear()

    del world.batches.replies[C]
    row = world.run("schedule")

    # Only C is sent again. Its cut is in the cache, so the SEC is not asked for it
    assert set(world.batches.sent[-1]) == {C}
    assert submission_address("3", C) not in world.sec.requests
    assert (row["outcome"], row["answered"], row["failed"]) == ("published", 1, 0)
    assert [a["status"] for a in world.answers()] == ["answered"] * 3


def test_when_the_service_takes_no_batch_the_run_goes_to_no_further_day(world):
    world.batches.fail_create = "AuthenticationError, status 401"

    row = world.run()

    assert (
        row["note"]
        == "the service took no batch on 2026-12-10, so the run stopped there"
    )
    assert collect.daily_index_address(FRIDAY) not in world.sec.requests
    assert world.batches.sent == []
    # Nothing reached the model, so the next run asks for A and B again
    assert [a["status"] for a in world.answers()] == ["failed", "failed"]
    world.batches.fail_create = ""
    assert world.run()["answered"] == 3


# The deals (spec 012, criterion 7)


def deals_of(world):
    return world.store.rows("deals")


def omega_fields():
    """The fields of filing A, with a company that is listed with the SEC."""
    return fields_answer(
        **(json.loads(json.dumps(FIELDS_A)) | {"other_party": "Omega Cloud Inc."})
    )


def test_a_run_puts_each_new_row_into_a_deal_and_logs_how_many(world):
    row = world.run()

    assert [(d["deal"], d["companies"], d["filings"]) for d in deals_of(world)] == [
        (A, "Alpha and a leading AI laboratory", "1")
    ]
    filings = world.store.rows("deal_filings")
    assert [(f["deal"], f["accession"]) for f in filings] == [(A, A)]
    # The filer has its number from the daily index. The other party is not
    # named, so it has no key, and the SEC's list is not needed
    companies = world.store.rows("companies")
    assert [(c["name"], c["key"]) for c in companies] == [("Alpha", "cik-1")]
    assert SEC_LIST_ADDRESS not in world.sec.requests
    assert (row["new_deals"], row["joined_deals"]) == (1, 0)
    assert "1 new deals, 0 deals with a new filing" in run.summary(row)


def test_a_new_name_costs_one_request_for_the_secs_list_and_the_next_run_none(world):
    world.single.fields = omega_fields()
    titles = {"0": {"cik_str": 77, "ticker": "OMG", "title": "OMEGA CLOUD INC"}}
    world.sec.answers[SEC_LIST_ADDRESS] = (200, json.dumps(titles).encode())

    row = world.run()

    assert world.sec.requests.count(SEC_LIST_ADDRESS) == 1
    # The six requests of the run, the list, and the seats of Alpha and Omega
    assert row["sec_requests"] == 9
    companies = world.store.rows("companies")
    assert ("Omega Cloud Inc.", "cik-77", "SEC list") in [
        (c["name"], c["key"], c["by"]) for c in companies
    ]
    assert deals_of(world)[0]["companies"] == "Alpha and Omega Cloud Inc."

    world.sec.requests.clear()
    row = world.run()
    assert SEC_LIST_ADDRESS not in world.sec.requests
    assert (row["new_deals"], row["joined_deals"]) == (0, 0)


def test_when_the_sec_refuses_its_list_the_rows_wait_for_the_next_run(world):
    world.single.fields = omega_fields()
    world.sec.answers[SEC_LIST_ADDRESS] = (403, None)

    row = world.run()

    assert "new rows wait for their deals" in row["note"]
    assert row["outcome"] == "published"
    assert deals_of(world) == []
    assert world.store.rows("companies") == []

    titles = {"0": {"cik_str": 77, "ticker": "OMG", "title": "OMEGA CLOUD INC"}}
    world.sec.answers[SEC_LIST_ADDRESS] = (200, json.dumps(titles).encode())
    row = world.run()

    assert row["note"] == ""
    assert (row["new_deals"], len(deals_of(world))) == (1, 1)


def test_after_a_refusal_in_the_run_the_list_is_not_asked_for(world):
    world.single.fields = omega_fields()
    world.sec.answers[SEC_LIST_ADDRESS] = (403, None)
    world.run()
    world.sec.requests.clear()

    done, requests, wait = run.put_into_deals(world.parts, refused=True)

    assert world.sec.requests == []
    assert (done, requests) == ({"new_deals": 0, "joined_deals": 0}, 0)
    assert "wait for their deals" in wait


# The SEC says no


def test_after_a_refusal_the_run_goes_to_no_further_day(world):
    world.sec.answers[submission_address("1", A)] = (403, None)
    world.sec.answers[submission_address("2", B)] = (403, None)

    row = world.run()

    assert collect.daily_index_address(FRIDAY) not in world.sec.requests
    assert "the SEC refused a request on 2026-12-10" in row["note"]
    assert (row["outcome"], row["fetched"], row["failed"]) == ("nothing new", 0, 2)
    assert [f["status"] for f in world.filings()] == ["failed", "failed"]


def test_a_refusal_of_an_earlier_run_does_not_stop_the_next_run(world):
    fetched = world.sec.answers[submission_address("1", A)]
    world.sec.answers[submission_address("1", A)] = (403, None)
    row = world.run()
    # The run stopped after Thursday, so Friday's filing is not there yet
    assert "the SEC refused a request on 2026-12-10" in row["note"]
    assert [f["status"] for f in world.filings()] == ["failed", "fetched"]

    # An hour later the SEC answers again. Each client still remembers the refusal
    world.sec.answers[submission_address("1", A)] = fetched
    row = world.run()

    assert row["note"] == ""
    assert (row["outcome"], row["fetched"]) == ("published", 2)
    assert [f["status"] for f in world.filings()] == ["fetched"] * 3


# The lock and the database (spec 014, criteria 9 and 10)


def test_a_run_that_finds_another_one_writing_changes_nothing_and_ends_as_busy(world):
    world.run()
    before, runs = world.data(), world.runs()
    world.sec.requests.clear()
    # Another program writes, for example the fields of a measurement
    assert world.store.take_lock("fields.answer-20261212T100000Z")

    row = world.run()

    assert row["outcome"] == "busy"
    assert "another program was writing" in row["note"]
    assert world.sec.requests == [] and len(world.batches.sent) == 2
    assert (world.data(), world.runs()) == (before, runs)
    # The other program's lock stays, and GitHub shows the run as failed
    assert world.store.rows("writer")[0]["holder"] == "fields.answer-20261212T100000Z"
    assert run.exit_code("busy") == 1


def test_a_lock_older_than_six_hours_is_left_over_and_taken(world):
    seven_hours_ago = datetime.now(UTC) - timedelta(hours=7)
    assert world.store.take_lock("daily-left-over", seven_hours_ago)

    assert world.run()["outcome"] == "published"
    # The run freed the lock at its end
    assert world.store.rows("writer") == []


def test_a_run_frees_the_lock_also_after_a_failed_check_or_an_error(world):
    world.failed_checks = ["page.check"]
    assert world.run()["outcome"] == "failed check"
    assert world.store.rows("writer") == []

    def broken():
        raise RuntimeError("cannot build")

    world.parts.rebuild = broken
    assert world.run()["outcome"] == "broke off"
    assert world.store.rows("writer") == []


class Unreachable:
    """A database that answers no request."""

    def __getattr__(self, name):
        def refuse(*args, **kwargs):
            raise StoreError("the database answered 503")

        return refuse


def test_a_run_that_cannot_reach_the_database_sends_nothing(world):
    world.parts.store = Unreachable()

    with pytest.raises(StoreError):
        world.run()

    assert world.sec.requests == []
    assert (world.batches.sent, world.names.asked, world.single.asked) == ([], [], [])


def test_without_the_address_of_the_database_the_program_ends_as_failed(
    monkeypatch, capsys
):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a-key")
    monkeypatch.setenv("SEC_USER_AGENT", CONTACT_STRING)
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)

    assert run.main(["hand"]) == 1
    error = capsys.readouterr().err
    assert "SUPABASE_URL" in error and CONTACT_STRING not in error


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
        returncode = 1 if "pytest" in command else 0
        return type("Result", (), {"returncode": returncode, "stdout": b""})

    monkeypatch.setenv("ANTHROPIC_API_KEY", "a-key")
    monkeypatch.setenv("SEC_USER_AGENT", CONTACT_STRING)
    monkeypatch.setattr(run.subprocess, "run", fake_run)

    assert run.run_checks() == ["the tests"]
    assert len(seen) == len(run.CHECKS)
    assert all("ANTHROPIC_API_KEY" not in env for env in seen)
    assert all("SEC_USER_AGENT" not in env for env in seen)


# What pytest -q writes about failed tests, here with a text that must not be
# passed on wherever the output of a test can hold it (spec 022)
PYTEST_OUTPUT = b"""..F.
E       AssertionError: a sentence of a filing
FAILED tests/test_a.py::test_above_the_summary
=========================== short test summary info ============================
FAILED tests/test_page.py::test_the_page - AssertionError: a sentence of a filing
FAILED tests/test_page.py::test_a_row[a sentence of a filing] - assert 1 == 2
FAILED tests/test_page.py::test_a_row[another sentence of a filing]
a sentence of a filing
ERROR tests/story/test_b.py::TestStory::test_c - KeyError: 'a sentence of a filing'
ERROR tests/test_d.py
2 failed, 1 passed in 1.00s
"""


def test_a_failed_test_is_named_and_nothing_else_of_its_output(monkeypatch, capsys):
    def fake_run(command, **kwargs):
        failed = "pytest" in command
        stdout = PYTEST_OUTPUT if failed else b""
        return type("Result", (), {"returncode": int(failed), "stdout": stdout})

    monkeypatch.setattr(run.subprocess, "run", fake_run)

    named = (
        "the tests (tests/test_page.py::test_the_page, "
        "tests/test_page.py::test_a_row, "
        "tests/story/test_b.py::TestStory::test_c, tests/test_d.py)"
    )
    assert run.run_checks() == [named]
    printed = capsys.readouterr().out
    assert f"{named}: FAILED\n" in printed
    assert "sentence" not in printed


def test_at_most_ten_failed_tests_are_named():
    lines = [f"FAILED tests/test_a.py::test_{number}" for number in range(12)]
    output = "\n".join([run.SUMMARY_START, *lines])

    assert run.failed_tests(output) == [
        f"tests/test_a.py::test_{number}" for number in range(10)
    ]


def test_the_note_of_a_failed_run_names_the_failed_tests(world):
    world.failed_checks = [
        "the tests (tests/test_page.py::test_the_page)",
        "page.check",
    ]
    row = world.run()

    assert row["note"] == (
        "failed: the tests (tests/test_page.py::test_the_page), page.check"
    )
    assert world.store.rows("daily_runs")[-1]["note"] == row["note"]


def test_the_run_tells_the_workflow_that_it_reached_its_end(monkeypatch, tmp_path):
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    run.tell_the_workflow()

    output = tmp_path / "output"
    output.write_text("commit=abc\n")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    run.tell_the_workflow()

    assert output.read_text() == "commit=abc\nfinished=yes\n"


# Criterion 10: what a commit of the run may hold


def git(folder, *words):
    result = subprocess.run(
        ["git", "-c", "commit.gpgsign=false", *words],
        cwd=folder,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


@pytest.fixture
def repository(tmp_path):
    """A small repository with one commit: a program, and the copy of two tables,
    the filings and the log of the daily run."""
    files = {
        "daily/run.py": "print('code')\n",
        "data/filings.csv": "day\n",
        "data/daily_runs.csv": ",".join(RUN_COLUMNS) + "\n",
    }
    for path, text in files.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text)
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "add", "-A")
    someone = ["-c", "user.name=Someone", "-c", "user.email=someone" + "@mail.test"]
    git(tmp_path, *someone, "commit", "-q", "-m", "008: start")
    return tmp_path


def commits(folder):
    return git(folder, "log", "--format=%s").splitlines()


def test_the_run_commits_the_copy_of_the_tables_the_numbers_file_and_the_page(
    repository,
):
    row = dict.fromkeys(RUN_COLUMNS, 0)
    row.update(run="daily-20261214T072301Z", outcome="published", fetched=212)
    FolderStore(repository / "data").add("daily_runs", [row])
    written = [
        "data/filings.csv",
        "data/answers.csv",
        "data/pending_batches.csv",
        "docs/extraction-numbers.md",
        "page/site/index.html",
    ]
    for path in written:
        (repository / path).parent.mkdir(parents=True, exist_ok=True)
        (repository / path).write_text("new\n")

    assert commit.commit(repository, repository / "data") == 0

    assert commits(repository)[0] == (
        "run: published. 212 filings fetched, 0 answered, 0 new rows on the page "
        "(daily-20261214T072301Z)"
    )
    in_commit = git(repository, "show", "--name-only", "--format=").split()
    assert in_commit == sorted([*written, "data/daily_runs.csv"])
    assert git(repository, "status", "--porcelain") == ""
    # Author and committer are GitHub's account for workflows
    people = git(repository, "log", "-1", "--format=%an %ae %cn %ce").split()
    assert people[0] == people[2] == "github-actions[bot]"
    assert people[1] == people[3]
    assert people[1].endswith("github-actions[bot]" + "@users.noreply.github.com")


@pytest.mark.parametrize(
    "path",
    [
        "daily/run.py",
        "README.md",
        "extraction/instructions.md",
        "docs/roadmap.md",
        ".github/workflows/daily.yml",
        "collector/data.py",
        "data.py",
        # Since spec 014 the data lie in the database and its copy, not here
        "collector/data/filings-2026-12.csv",
        "daily/data/runs.csv",
    ],
)
def test_the_commit_is_refused_if_any_other_file_changed(repository, path, capsys):
    (repository / "data/filings.csv").write_text("day\nnew\n")
    (repository / path).parent.mkdir(parents=True, exist_ok=True)
    (repository / path).write_text("changed\n")

    assert commit.commit(repository, repository / "data") == 1

    assert commits(repository) == ["008: start"]
    assert path in capsys.readouterr().out


def test_without_a_change_there_is_no_commit(repository):
    assert commit.commit(repository, repository / "data") == 0
    assert commits(repository) == ["008: start"]


# Criterion 13: when the workflow starts, and who gets the secrets


def workflow_steps():
    """The text of the workflow, and its steps: each from its name to the next one."""
    text = (PROJECT_FOLDER / ".github" / "workflows" / "daily.yml").read_text()
    code = "\n".join(
        line for line in text.splitlines() if not line.strip().startswith("#")
    )
    steps = {}
    for step in code.split("      - name: ")[1:]:
        name, _, rest = step.partition("\n")
        steps[name] = rest
    return code, steps


def test_the_workflow_starts_twice_a_day_and_by_hand_and_never_otherwise():
    code, _ = workflow_steps()
    triggers = code.split("\non:\n")[1].split("\npermissions:")[0]
    assert [line.strip() for line in triggers.splitlines() if line.strip()] == [
        "schedule:",
        '- cron: "23 7 * * *"',
        '- cron: "23 13 * * *"',
        "workflow_dispatch:",
    ]
    assert "pull_request" not in code


def test_only_the_step_that_runs_the_chain_gets_the_secrets():
    code, steps = workflow_steps()
    assert code.count("secrets.") == 4
    chain = steps["Run the chain"]
    assert "secrets.ANTHROPIC_API_KEY" in chain
    assert "secrets.SEC_USER_AGENT" in chain
    # The database (spec 014). The legal notice is not among them
    assert "secrets.SUPABASE_URL" in chain
    assert "secrets.SUPABASE_SECRET_KEY" in chain
    assert "LEGAL_NOTICE" not in code
    assert "python -m daily.run" in chain


def test_the_workflow_runs_only_from_main_and_pushes_only_what_was_committed():
    code, steps = workflow_steps()
    assert "if: github.ref == 'refs/heads/main'" in code
    names = list(steps)
    assert names.index("Run the chain") < names.index(
        "Commit what the run wrote, and nothing else"
    )
    assert (
        "python -m daily.commit" in steps["Commit what the run wrote, and nothing else"]
    )
    # A push comes only in the last step, and only if the commit step passed
    push = steps[names[-1]]
    assert code.count("git push") == push.count("git push origin HEAD:main") == 2
    assert "steps.commit.outcome == 'success'" in push
    assert "git add" not in code and "git commit" not in code


def test_the_workflow_works_on_the_newest_main_and_commits_only_after_a_whole_run():
    code, steps = workflow_steps()
    # A run that waited for another one starts from what that one pushed
    assert "ref: main" in steps["Get the code"]
    assert "github.sha" not in code
    # A run that was stopped before its end left files nobody checked
    commit_step = steps["Commit what the run wrote, and nothing else"]
    assert "steps.chain.outputs.finished == 'yes'" in commit_step
    assert "id: chain" in steps["Run the chain"]
    # If main moved, the commit of the run goes on top of it, the tests run
    # on the two together without showing their output, and it is pushed again
    push = steps[list(steps)[-1]]
    rebase = push.index("pull --rebase origin main")
    tests = push.index(".venv/bin/pytest -q > /dev/null 2>&1")
    assert rebase < tests < push.rindex("git push origin HEAD:main")


# The check program of the package


def test_a_run_that_looked_too_far_back_is_found():
    fine = {"run": "daily-1", "first_day": "2026-12-05", "last_day": "2026-12-11"}
    nothing = {"run": "daily-2", "first_day": "", "last_day": ""}
    assert check.windows_as_decided([fine, nothing])[0]
    early = {"run": "daily-3", "first_day": "2026-12-04", "last_day": "2026-12-10"}
    long = {"run": "daily-4", "first_day": "2026-12-05", "last_day": "2026-12-12"}
    ok, detail = check.windows_as_decided([fine, early, long])
    assert not ok and "daily-3" in detail and "daily-4" in detail


def test_a_request_of_the_answer_program_in_the_rehearsal_is_found():
    def answer_run(name, filings, requests):
        return {"run": name, "filings": filings, "sec_requests": requests}

    rehearsal = answer_run("answer-20261212T150000Z", "2026-12-08", "0")
    # A later run for the same day, and a run for a day of package 006
    later = answer_run("answer-20261215T072500Z", "2026-12-08", "3")
    older = answer_run("answer-20261206T193548Z", "2026-12-02", "200")
    assert check.answer_program_fetched_nothing([rehearsal, later, older])[0]
    assert not check.answer_program_fetched_nothing([later, older])[0]
    fetched = answer_run("answer-20261212T160000Z", "2026-12-09", "2")
    ok, detail = check.answer_program_fetched_nothing([rehearsal, fetched])
    assert not ok and "2 requests to the SEC" in detail


def test_a_stored_quote_without_a_passed_check_is_found():
    days = {A: THURSDAY, B: THURSDAY}
    answers = [
        {"accession": A, "quote": QUOTE_A},
        {"accession": B, "quote": ""},
        # A filing of the sample of package 007, stored before the check existed
        {"accession": C, "quote": "an older quote"},
    ]
    passed = [{"accession": A, "verdict": "no person"}]
    unclear = [{"accession": A, "verdict": "no clear answer"}]
    assert check.quotes_passed_the_check(answers, days, passed)[0]
    assert not check.quotes_passed_the_check(answers, days, unclear)[0]
    assert not check.quotes_passed_the_check(answers, days, [])[0]


def test_a_quote_in_the_log_of_the_check_is_found():
    row = {"run": "answer-1", "accession": A, "model": "haiku", "verdict": "no person"}
    assert check.log_holds_no_quote([], [QUOTE_A])[0]
    assert check.log_holds_no_quote([row], [QUOTE_A])[0]
    assert not check.log_holds_no_quote([row | {"verdict": QUOTE_A}], [QUOTE_A])[0]
    # Also inside a longer value
    inside = row | {"instructions": f"see: {QUOTE_A}."}
    assert not check.log_holds_no_quote([inside], [QUOTE_A])[0]


def test_the_rehearsal_is_complete_only_with_every_filing_fetched_and_answered():
    def filing(day, accession, status="fetched"):
        return {"day": day, "accession": accession, "status": status}

    days = check.REHEARSAL_DAYS
    filings = [filing(day, f"{number}") for number, day in enumerate(days)]
    answers = [
        {"accession": f"{number}", "model": "haiku", "status": "answered", "reason": ""}
        for number in range(len(days))
    ]
    assert check.rehearsal_complete(filings, answers, [])[0]
    assert not check.rehearsal_complete(filings[1:], answers, [])[0]
    assert not check.rehearsal_complete(filings, answers[1:], [])[0]
    assert not check.rehearsal_complete(filings, answers, ["a note"])[0]
    failed = [filing(days[0], "0", "failed"), *filings[1:]]
    ok, detail = check.rehearsal_complete(failed, answers, [])
    assert not ok and f"{days[0]}: 1 not fetched, 0 not answered" in detail
    # An answer that failed counts only with its reason, and the line names it
    too_long = {"accession": "0", "model": "haiku", "status": "failed"}
    with_reason = [{**too_long, "reason": "error from the service"}, *answers[1:]]
    ok, detail = check.rehearsal_complete(filings, with_reason, [])
    assert ok and "1 of them failed with a reason" in detail
    without = [{**too_long, "reason": ""}, *answers[1:]]
    assert not check.rehearsal_complete(filings, without, [])[0]


def test_two_requests_of_different_runs_less_than_a_second_apart_are_found():
    def request(name, time):
        return {"run": name, "sent_at": f"2026-12-12T15:00:{time}+00:00"}

    apart = [request("collect-20261212T150000Z", "01.000")]
    apart.append(request("answer-20261212T150001Z", "02.100"))
    assert check.seconds_between_requests(apart)[0]
    close = [*apart, request("collect-20261212T150002Z", "02.900")]
    assert not check.seconds_between_requests(close)[0]
    # Requests of earlier packages do not count here
    older = [{"run": "collect-20261206T161852Z", "sent_at": "2026-12-12T15:00:01.500"}]
    assert not check.seconds_between_requests(older)[0]


def test_a_commit_of_the_run_that_changed_code_is_found(repository):
    (repository / "data/filings.csv").write_text("day\nnew\n")
    commit.commit(repository, repository / "data")
    ok, detail = check.run_commits(repository)
    assert ok and detail == "1 commits of the daily run"

    (repository / "daily/run.py").write_text("print('changed')\n")
    git(repository, "add", "-A")
    someone = ["-c", "user.name=Someone", "-c", "user.email=someone" + "@mail.test"]
    git(repository, *someone, "commit", "-q", "-m", "run: by someone else")
    ok, detail = check.run_commits(repository)
    assert not ok
    assert "changed daily/run.py" in detail and "carries another address" in detail


def test_the_runs_of_the_backfill_of_spec_011_may_look_back():
    rows = [
        {
            "run": "daily-20261213T123718Z",
            "started_by": "hand",
            "first_day": "2026-12-01",
            "last_day": "2026-12-12",
        }
    ]
    ok, detail = check.windows_as_decided(rows)
    assert ok and "1 runs of the back-fill" in detail
    rows[0]["started_by"] = "schedule"
    assert not check.windows_as_decided(rows)[0]


def test_a_commit_of_the_run_from_before_spec_014_may_change_the_old_folders(
    tmp_path,
):
    """Before spec 014 the run committed the files in the folders of the packages."""
    bot = ["-c", f"user.name={commit.BOT}", "-c", f"user.email={commit.BOT_ADDRESS}"]
    old_data = tmp_path / "collector/data/filings-2026-12.csv"
    old_data.parent.mkdir(parents=True)
    old_data.write_text("day\n")
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "add", "-A")
    git(tmp_path, *bot, "commit", "-q", "-m", "008: start")
    old_data.write_text("day\nnew\n")
    git(tmp_path, *bot, "commit", "-q", "-am", "run: published, before the copy")
    assert check.run_commits(tmp_path) == (True, "1 commits of the daily run")

    # Once the copy is there, the old folders are no longer the run's
    copy = tmp_path / "data/daily_runs.csv"
    copy.parent.mkdir()
    copy.write_text("run\n")
    git(tmp_path, "add", "-A")
    git(tmp_path, *bot, "commit", "-q", "-m", "014: the copy")
    old_data.write_text("day\nnewer\n")
    git(tmp_path, *bot, "commit", "-q", "-am", "run: published, after the copy")
    ok, detail = check.run_commits(tmp_path)
    assert not ok and "changed collector/data/filings-2026-12.csv" in detail


# The seats of new companies (spec 015, In scope 8)


def test_a_run_fetches_the_seat_of_a_new_company_and_the_next_run_none(world):
    world.run()

    seats = world.store.rows("company_seats")
    assert [(s["key"], s["city"], s["postcode"], s["by"]) for s in seats] == [
        ("cik-1", "REDMOND", "98052", "SEC")
    ]
    world.sec.requests.clear()
    world.run()
    assert SEAT_1 not in world.sec.requests


def test_after_a_refusal_in_the_run_no_seat_is_fetched(world):
    world.store.replace(
        {
            "companies": [
                {"name": "Alpha", "key": "cik-1", "shown": "Alpha", "by": "daily index"}
            ]
        }
    )

    assert run.find_seats(world.parts, refused=True) == 0
    assert world.sec.requests == []
    assert run.find_seats(world.parts, refused=False) == 1
    assert world.sec.requests == [SEAT_1]


def test_a_failed_run_puts_back_the_seats_the_rates_and_the_pages():
    assert {"company_seats", "exchange_rates"} <= set(run.DATA_TABLES)
    built = run.Parts.__dataclass_fields__["built"].default
    assert run.page_build.STORY_PATH in built
    assert run.page_build.MOVED_PATH in built
    assert run.page_build.FILINGS_PATH in built


# The exchange rates (spec 025)


def in_won(world):
    """The deal of the run states 1.5 billion won in place of megawatts."""
    world.single.fields = FIELDS_A | {"amount": "1500000000", "amount_unit": "KRW"}


def test_a_run_stores_the_rate_of_a_deal_in_another_currency_and_the_next_none(world):
    in_won(world)
    world.ecb = ecb({THURSDAY: {"USD": "1.1", "KRW": "1500"}})
    assert world.run()["outcome"] == "published"

    assert world.store.rows("exchange_rates") == [
        {
            "day": THURSDAY,
            "currency": "KRW",
            "rate_day": THURSDAY,
            "per_euro": "1500",
            "dollars_per_euro": "1.1",
        }
    ]
    world.run()
    assert world.rates_asked == 1


def test_a_run_goes_on_when_the_ecb_does_not_answer_and_the_next_asks_again(world):
    in_won(world)
    row = world.run()
    assert row["outcome"] == "published" and not world.failed_checks
    assert row["note"] == "no exchange rates: the ECB did not answer"
    assert world.store.rows("exchange_rates") == []

    world.ecb = ecb({THURSDAY: {"USD": "1.1", "KRW": "1500"}})
    assert world.run()["note"] == ""
    assert len(world.store.rows("exchange_rates")) == 1


def test_a_run_without_another_currency_does_not_ask_the_ecb(world):
    world.run()
    assert world.rates_asked == 0


def test_a_failed_check_takes_the_new_rate_back(world):
    in_won(world)
    world.ecb = ecb({THURSDAY: {"USD": "1.1", "KRW": "1500"}})
    world.failed_checks = ["the tests"]
    assert world.run()["outcome"] == "failed check"
    assert world.store.rows("exchange_rates") == []
