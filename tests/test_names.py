"""The check for names in quotes, and what the answer program does with it (spec 008).

No test sends a request: a stand-in answers in place of the model.
"""

# The fixtures "world" and "run_answer" come from test_extraction. A test that
# uses one names it as an argument, which the linter takes for a second definition.
# ruff: noqa: F811

import json
from types import SimpleNamespace

import pytest
from test_extraction import (
    COPY,
    QUOTE_A,
    TEXT_A,
    YES_A,
    A,
    B,
    FakeService,
    database,
    reply,
    run_answer,  # noqa: F401, a fixture
    stored,
    world,  # noqa: F401, a fixture
)

from collector.files import store_cut
from extraction import names, names_measure, service
from extraction.files import checksum, read_rows, write_rows
from extraction.names import NAMES_A_PERSON, NO_CLEAR_ANSWER, NO_PERSON, NameCheck
from extraction.service import Reply, ServiceFailed
from source_check.sec_client import request_logs
from source_check.text import Document

DAY = "2026-12-01"


def verdict(names_a_person, stop_reason="end_turn"):
    return Reply(
        stop_reason=stop_reason,
        text=json.dumps({"names_a_person": names_a_person}),
        tokens_in=400,
        tokens_out=30,
    )


class FakeNames:
    """Answers in place of the model, and keeps the quotes it was asked about."""

    def __init__(self, names_a_person=False, fail=""):
        self.names_a_person = names_a_person
        self.fail = fail
        self.asked = []

    def ask(self, instructions, quote):
        self.asked.append(quote)
        if self.fail:
            raise ServiceFailed(self.fail)
        return verdict(self.names_a_person)


@pytest.fixture
def name_check(world):
    (world / "name_check.md").write_text("Does the passage name a person?")

    def make(fake):
        return NameCheck(
            fake,
            "answer-test",
            database(world),
            instructions_path=world / "name_check.md",
        )

    return make


# What a reply says


def test_only_a_clear_no_lets_a_quote_pass():
    assert names.verdict_of(verdict(False)) == NO_PERSON
    assert names.verdict_of(verdict(True)) == NAMES_A_PERSON


@pytest.mark.parametrize(
    "given",
    [
        verdict(False, stop_reason="refusal"),
        verdict(False, stop_reason="max_tokens"),
        Reply(stop_reason="end_turn", text="no person in it"),
        Reply(stop_reason="end_turn", text='{"names_a_person": "no"}'),
        Reply(stop_reason="end_turn", text="[false]"),
        Reply(stop_reason="end_turn", text="{}"),
    ],
)
def test_anything_else_counts_as_no_clear_answer(given):
    assert names.verdict_of(given) == NO_CLEAR_ANSWER


def test_the_request_holds_the_quote_between_tags_and_the_fixed_form():
    params = names.request_params("The instructions.", "a quote")
    assert params["system"] == "The instructions."
    assert params["messages"][0]["content"] == "<passage>\na quote\n</passage>"
    assert params["output_config"]["format"]["schema"] == names.SCHEMA
    assert params["model"] == "claude-haiku-5-5"


def test_the_service_hands_back_the_text_and_the_tokens():
    message = SimpleNamespace(
        stop_reason="end_turn",
        content=[SimpleNamespace(type="text", text='{"names_a_person": false}')],
        usage=SimpleNamespace(input_tokens=420, output_tokens=25),
    )
    sent = []

    def create(**params):
        sent.append(params)
        return message

    client = SimpleNamespace(messages=SimpleNamespace(create=create))
    got = names.NameService(client).ask("The instructions.", "a quote")
    assert names.verdict_of(got) == NO_PERSON
    assert (got.tokens_in, got.tokens_out) == (420, 25)
    assert sent == [names.request_params("The instructions.", "a quote")]


# The log of the checks


def test_every_check_is_logged_without_the_quote(name_check, world):
    check = name_check(FakeNames(names_a_person=True))
    assert not check.passes(A, "Jane Doe signed the lease.")
    assert name_check(FakeNames()).passes(B, "The Company signed the lease.")

    log = database(world).path("name_checks")
    rows = database(world).rows("name_checks")
    assert [(r["accession"], r["verdict"]) for r in rows] == [
        (A, NAMES_A_PERSON),
        (B, NO_PERSON),
    ]
    assert rows[0]["instructions"] == checksum("Does the passage name a person?")
    assert float(rows[0]["cost"]) > 0
    assert "Jane" not in log.read_text() and "lease" not in log.read_text()


def test_a_check_without_an_answer_is_not_logged(name_check, world):
    check = name_check(FakeNames(fail="APIConnectionError"))
    with pytest.raises(ServiceFailed):
        check.passes(A, "a quote")
    assert database(world).rows("name_checks") == []


# The answer program


def test_a_quote_that_passes_the_check_is_stored(run_answer, world, name_check):
    fake = FakeNames()
    run_answer(name_check=name_check(fake))
    assert fake.asked == [QUOTE_A]
    row = stored(world)[0]
    assert (row["quote"], row["quote_check"]) == (QUOTE_A, "found")


def test_a_quote_that_names_a_person_is_not_stored(run_answer, world, name_check):
    run_answer(name_check=name_check(FakeNames(names_a_person=True)))
    row = stored(world)[0]
    assert (row["status"], row["label"]) == ("answered", "yes")
    assert (row["quote"], row["quote_check"]) == ("", "names a person")
    assert row["document"] == "main.htm"
    assert QUOTE_A not in (world / "data" / "answers-measurement-set.csv").read_text()


def test_without_an_answer_of_the_check_the_filing_fails_and_is_asked_again(
    run_answer, world, name_check
):
    row, _, _ = run_answer(name_check=name_check(FakeNames(fail="APITimeoutError")))
    first = stored(world)[0]
    assert first["status"] == "failed" and first["quote"] == ""
    assert first["reason"] == "the check for names got no answer: APITimeoutError"
    assert row["failed"] == 1

    _, _, later = run_answer(name_check=name_check(FakeNames()))
    # Only the failed filing is sent again
    assert list(later.sent[0]) == [A]
    assert stored(world)[0]["quote"] == QUOTE_A


def test_an_answer_without_a_quote_is_not_checked(run_answer, name_check):
    fake = FakeNames()
    run_answer(service=FakeService({A: reply("no")}), name_check=name_check(fake))
    assert fake.asked == []


# One fetch per filing


def test_the_answer_program_reads_the_cut_the_collector_stored(run_answer, world):
    docs = [Document(type="8-K", file_name="main.htm", text=TEXT_A)]
    store_cut(world / "collector-cache", A, docs)
    store_cut(world / "collector-cache", B, docs)
    _, requests, _ = run_answer()
    assert requests == []
    assert stored(world)[0]["quote_check"] == "found"


def test_a_batch_picked_up_without_its_cache_fetches_only_the_cut_it_needs(
    run_answer, world
):
    run_answer(service=FakeService(fail_results="not ended after 120 minutes"))
    # The machine of the first run is gone, and its cache with it
    for path in (world / "cache").rglob("*"):
        if path.is_file():
            path.unlink()

    later = FakeService({A: YES_A, B: reply("no")})
    row, requests, _ = run_answer(service=later)
    assert row["note"] == "picked up batch batch-1"
    # A needs its cut for the quote check. B is a "no" and needs none.
    assert len(requests) == 1 and A in requests[0]
    assert [r["quote_check"] for r in stored(world)] == ["found", ""]


class SlowBatches:
    """Stands in for client.messages.batches: the batch never ends."""

    def retrieve(self, batch_id):
        counts = SimpleNamespace(processing=2, succeeded=0)
        return SimpleNamespace(processing_status="in_progress", request_counts=counts)


def test_the_wait_for_a_batch_can_have_a_limit():
    slept = []
    client = SimpleNamespace(messages=SimpleNamespace(batches=SlowBatches()))
    batches = service.BatchService(client, sleep=slept.append, max_wait_seconds=120)
    with pytest.raises(ServiceFailed, match="not ended after 2 minutes"):
        batches.results("msgbatch_1")
    assert sum(slept) == 120


# The request logs


def test_a_new_run_reads_the_two_newest_monthly_request_logs(tmp_path):
    data = tmp_path / "collector" / "data"
    data.mkdir(parents=True)
    for name in (
        "requests-2026-10.csv",
        "requests-2026-11.csv",
        "requests-2026-12.csv",
    ):
        (data / name).write_text("")
    old = tmp_path / "source_check" / "data"
    old.mkdir(parents=True)
    (old / "requests.csv").write_text("")
    assert request_logs(tmp_path) == [
        data / "requests-2026-11.csv",
        data / "requests-2026-12.csv",
        old / "requests.csv",
    ]


# The two sets of T11, and the measurement


def test_set_a_holds_30_short_sentences_and_set_b_68_stored_quotes():
    rows = names_measure.set_texts(COPY)
    of_a = [row for row in rows if row["set"] == "A"]
    of_b = [row for row in rows if row["set"] == "B"]
    assert len(of_a) == names_measure.SET_A_SIZE
    assert len(of_b) == names_measure.SET_B_SIZE
    assert all(row["expected"] == NAMES_A_PERSON for row in of_a)
    assert all(row["expected"] == NO_PERSON for row in of_b)
    # A quote has at most 30 words, so the sentences of set A have too
    assert all(len(row["text"].split()) <= 30 for row in of_a)
    assert all(row["text"] for row in of_b)
    assert len({(row["source"], row["accession"]) for row in of_b}) == len(of_b)


@pytest.fixture
def measured(tmp_path):
    """A small world for the measurement: two sentences in set A, one quote in set B."""
    data = tmp_path / "data"
    database(tmp_path).replace(
        {
            "answers": [
                {
                    "accession": A,
                    "quote": "The lease was signed.",
                    "quote_check": "found",
                }
            ]
        }
    )
    sets = [
        {"set": "A", "number": "1", "expected": NAMES_A_PERSON, "text": "Jane Doe."},
        {"set": "A", "number": "2", "expected": NAMES_A_PERSON, "text": "Mr. Roe."},
        {"set": "B", "number": "1", "expected": NO_PERSON, "text": ""},
    ]
    for row in sets:
        row.update(source="2026-12" if row["set"] == "B" else "", accession="")
    sets[2]["accession"] = A
    write_rows(
        sets,
        data / names_measure.SETS_NAME,
        ["set", "number", "expected", "text", "source", "accession"],
    )
    (tmp_path / "name_check.md").write_text("Does the passage name a person?")
    return tmp_path


class ByText:
    """Says "names a person" for the texts it was given, and "no person" otherwise."""

    def __init__(self, with_person):
        self.with_person = with_person

    def ask(self, instructions, quote):
        return verdict(quote in self.with_person)


def test_the_measurement_asks_every_text_once_and_refuses_a_second_time(measured):
    data, instructions = measured / "data", measured / "name_check.md"
    fake = ByText({"Jane Doe.", "Mr. Roe."})
    results = names_measure.ask(
        fake, database(measured), data, instructions, today="2026-12-12"
    )
    assert [row["verdict"] for row in results] == [
        NAMES_A_PERSON,
        NAMES_A_PERSON,
        NO_PERSON,
    ]
    assert read_rows(data / names_measure.RESULTS_NAME)[0]["asked_on"] == "2026-12-12"

    with pytest.raises(ValueError, match="holds a measurement"):
        names_measure.ask(fake, database(measured), data, instructions)

    # With other instructions, the measurement is made again in full
    instructions.write_text("Other instructions.")
    assert len(names_measure.ask(fake, database(measured), data, instructions)) == 3


def test_the_report_names_what_was_missed_and_says_when_instructions_changed(measured):
    data, instructions = measured / "data", measured / "name_check.md"
    store = database(measured)
    assert "Not measured yet." in names_measure.build_report(store, data, instructions)

    names_measure.ask(
        ByText({"Jane Doe.", "The lease was signed."}), store, data, instructions
    )
    text = names_measure.build_report(store, data, instructions)
    assert "Set A, name missed in number: 2." in text
    assert f'- {A}: "The lease was signed."' in text
    assert "Held back in set A: 1 of 2." in text
    assert "have changed" not in text

    instructions.write_text("Other instructions.")
    assert "The measurement has to be repeated in full." in names_measure.build_report(
        store, data, instructions
    )


def test_the_bands_of_t11():
    assert names_measure.band(30, 0).startswith("The daily run stores")
    assert names_measure.band(30, 3).startswith("The daily run stores")
    assert names_measure.band(29, 0).startswith("The check missed a name")
    assert names_measure.band(30, 4).startswith("The check is safe but costs rows")


def test_the_committed_numbers_file_is_what_the_report_writes():
    if not names_measure.NUMBERS_PATH.exists():
        pytest.skip("the numbers file is written with the measurement")
    assert names_measure.NUMBERS_PATH.read_text() == names_measure.build_report(COPY)


def test_the_log_of_the_checks_holds_no_quote():
    quotes = {row["quote"] for row in COPY.rows("answers") if row["quote"]}
    text = COPY.path("name_checks").read_text()
    assert not [quote for quote in quotes if quote in text]
