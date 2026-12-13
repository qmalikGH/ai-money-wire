"""Tests for the second request of package 009: the fields of a filing.

None of them sends a request. A table answers in place of the SEC, and fake
services answer in place of Anthropic's API.
"""

import json
from pathlib import Path

import pytest
from conftest import CONTACT_STRING, FakeClock
from test_extraction import FakeService, TableSec, filing_row, submission

from collector.files import FILING_COLUMNS, read_rows, store_cut, write_rows
from extraction.files import ANSWER_COLUMNS as LABEL_COLUMNS
from extraction.files import answer_cost, checksum
from extraction.service import TOO_LONG, Reply, ServiceFailed
from fields import answer, party_measure, second_reading, values
from fields.files import (
    ANSWER_COLUMNS,
    INSTRUCTIONS_PATH,
    MODEL,
    REFERENCE_COLUMNS,
    RUN_LOG_NAME,
    SET_COLUMNS,
    SETS_ANSWERS_NAME,
    fields_path,
)
from source_check.filings import submission_address
from source_check.sec_client import SecClient
from source_check.text import Document

A = "0000000001-26-000001"
B = "0000000002-26-000002"
C = "0000000003-26-000003"

TEXT = (
    "Alpha Corp entered into a lease with Beta Cloud Inc. for 100 megawatts. "
    "Beta Cloud will pay Alpha Corp $220 million over ten years."
)
DOCS = [Document(type="8-K", file_name="main.htm", text=TEXT)]
INSTRUCTIONS = "Record the fields."
LABEL_INSTRUCTIONS = "Label the filing."


def fields(**changes) -> dict:
    """An answer of the model in the fixed form, right for TEXT."""
    answered = {
        "other_party": "Beta Cloud Inc.",
        "other_party_quote": "entered into a lease with Beta Cloud Inc.",
        "other_party_document": "main.htm",
        "who_pays": "the other party",
        "who_pays_quote": "Beta Cloud will pay Alpha Corp $220 million",
        "who_pays_document": "main.htm",
        "kind": "capacity",
        "kind_quote": "a lease with Beta Cloud Inc. for 100 megawatts",
        "kind_document": "main.htm",
        "amount_stated": "exact",
        "amount": "220000000",
        "amount_unit": "USD",
        "amount_quote": "Beta Cloud will pay Alpha Corp $220 million",
        "amount_document": "main.htm",
        "status": "definitive",
        "status_quote": "Alpha Corp entered into a lease",
        "status_document": "main.htm",
        "further_agreements": "no",
    }
    return {**answered, **changes}


def reply(tokens_in=1000, tokens_out=200, **changes) -> Reply:
    return Reply(
        stop_reason="end_turn",
        text=json.dumps(fields(**changes)),
        tokens_in=tokens_in,
        tokens_out=tokens_out,
    )


def row_of(a_reply: Reply, docs=DOCS) -> dict:
    return answer.answer_row(A, "haiku", "abc", a_reply, docs)


# The fixed form


def test_the_fixed_form_holds_the_columns_of_the_reference():
    asked = list(answer.ANSWER_SCHEMA["properties"])
    assert sorted(asked) == sorted(REFERENCE_COLUMNS[1:-1])
    assert answer.ANSWER_SCHEMA["required"] == asked
    assert answer.ANSWER_SCHEMA["properties"]["kind"]["enum"] == list(values.KINDS)


def test_the_model_reads_the_label_and_then_the_cut():
    params = answer.params_of("haiku", INSTRUCTIONS, "borderline", A, DOCS)
    text = params["messages"][0]["content"]
    assert text.startswith('The label of this filing: "borderline".')
    assert TEXT in text
    assert params["system"] == INSTRUCTIONS
    assert params["output_config"]["format"]["schema"] == answer.ANSWER_SCHEMA


def test_the_instructions_hold_the_fields_and_the_rule_word_for_word():
    instructions = INSTRUCTIONS_PATH.read_text()
    docs = Path(__file__).parent.parent / "docs"
    assert (docs / "fields.md").read_text().strip() in instructions
    assert (docs / "ai-deal-rule.md").read_text().strip() in instructions


# One answer


def test_an_answer_whose_quotes_are_found_is_stored_whole():
    row = row_of(reply())
    assert list(row) == ANSWER_COLUMNS
    assert row["state"] == "answered"
    for column, value in fields().items():
        assert row[column] == value
    for field in values.FIELDS:
        assert row[f"{field}_check"] == "found"
    assert (row["tokens_in"], row["tokens_out"]) == (1000, 200)


def test_a_field_whose_quote_is_not_found_is_not_stored():
    row = row_of(reply(kind_quote="a lease for 200 megawatts"))
    assert row["state"] == "answered"
    assert (row["kind"], row["kind_quote"], row["kind_document"]) == ("", "", "")
    assert row["kind_check"] == "not found"
    # The other fields stay
    assert row["who_pays"] == "the other party"


def test_a_quote_from_a_document_that_is_not_in_the_cut_is_not_found():
    assert row_of(reply(status_document="other.htm"))["status_check"] == "not found"


def test_a_field_without_a_quote_or_with_a_long_one_is_not_stored():
    row = row_of(reply(who_pays_quote="", amount_quote=" ".join(["word"] * 31)))
    assert (row["who_pays"], row["who_pays_check"]) == ("", "no quote")
    assert (row["amount_stated"], row["amount"], row["amount_unit"]) == ("", "", "")
    assert row["amount_check"] == "too long"


def test_a_value_that_needs_no_quote_is_stored_without_one():
    row = row_of(
        reply(
            other_party="not stated",
            amount_stated="none",
            amount="",
            amount_unit="",
            status="unclear",
            status_quote="Alpha Corp entered into a lease",
        )
    )
    assert (row["other_party"], row["other_party_quote"]) == ("not stated", "")
    assert (row["amount_stated"], row["amount_check"]) == ("none", "")
    # A quote the model gave all the same is not kept
    assert (row["status"], row["status_quote"], row["status_document"]) == (
        "unclear",
        "",
        "",
    )


def test_a_value_that_the_document_of_the_fields_does_not_allow_is_not_stored():
    row = row_of(reply(amount="220 million", who_pays="Beta Cloud", other_party=" "))
    assert row["amount_check"] == "not in the fixed form"
    assert (row["amount_stated"], row["amount"]) == ("", "")
    assert (row["who_pays"], row["who_pays_check"]) == ("", "not in the fixed form")
    assert row["other_party_check"] == "not in the fixed form"


def test_an_answer_that_is_no_answer_fails_with_its_reason():
    def reason(a_reply):
        row = row_of(a_reply)
        assert row["state"] == "failed"
        assert row["other_party"] == ""
        return row["reason"]

    assert reason(Reply(error="error from the service: api_error")) == (
        "error from the service: api_error"
    )
    assert reason(Reply(stop_reason="refusal")) == "the model refused"
    assert reason(Reply(stop_reason="max_tokens", text="{")) == (
        "the answer was cut off at the token limit"
    )
    assert reason(Reply(text="no JSON")) == "the answer is not in the fixed form"
    one_missing = fields()
    del one_missing["kind"]
    assert reason(Reply(text=json.dumps(one_missing))) == (
        "the answer is not in the fixed form"
    )


# No person in a field


class FakeNameCheck:
    """Says of each passage whether it passes, and keeps what it was asked."""

    def __init__(self, names_a_person=(), fail=""):
        self.names_a_person = names_a_person
        self.fail = fail
        self.asked = []

    def passes(self, accession, passage):
        if self.fail:
            raise ServiceFailed(self.fail)
        self.asked.append(passage)
        return not any(part in passage for part in self.names_a_person)


def test_each_quote_and_the_name_of_the_other_party_go_through_the_check():
    quotes, party = FakeNameCheck(), FakeNameCheck()
    row = answer.checked_for_names(row_of(reply()), quotes, party)
    assert row == row_of(reply())
    # Two fields share a quote. It is asked about once.
    assert sorted(quotes.asked) == sorted(
        {fields()[f"{field}_quote"] for field in values.FIELDS}
    )
    assert party.asked == [
        "Name: Beta Cloud Inc.\nQuote: entered into a lease with Beta Cloud Inc."
    ]


def test_a_field_whose_quote_names_a_person_is_not_stored():
    quotes = FakeNameCheck(names_a_person=["will pay Alpha Corp"])
    row = answer.checked_for_names(row_of(reply()), quotes, FakeNameCheck())
    for field in ("who_pays", "amount"):
        assert row[f"{field}_check"] == "names a person"
        assert row[f"{field}_quote"] == ""
    assert (row["who_pays"], row["amount_stated"], row["amount"]) == ("", "", "")
    assert (row["kind"], row["kind_check"]) == ("capacity", "found")


def test_a_name_of_the_other_party_that_names_a_person_is_not_stored():
    party = FakeNameCheck(names_a_person=["Name: Beta Cloud"])
    row = answer.checked_for_names(row_of(reply()), FakeNameCheck(), party)
    assert (row["other_party"], row["other_party_quote"]) == ("", "")
    assert row["other_party_check"] == "names a person"


def test_not_stated_and_an_individual_are_not_checked_as_a_name():
    party = FakeNameCheck()
    for value in ("not stated", "an individual"):
        row = row_of(reply(other_party=value))
        answer.checked_for_names(row, FakeNameCheck(), party)
    assert party.asked == []


def test_an_answer_fails_when_the_check_for_names_gets_no_answer():
    failing = FakeNameCheck(fail="APITimeoutError")
    row = answer.checked_for_names(row_of(reply()), failing, FakeNameCheck())
    assert row["state"] == "failed"
    assert row["reason"] == "the check for names got no answer: APITimeoutError"
    assert row["other_party"] == row["kind_quote"] == ""
    assert row["tokens_in"] == 1000


# Is a field right (T13)


def test_names_are_compared_without_case_punctuation_and_legal_form():
    assert values.plain_name("Dell Marketing L.P.") == "dell marketing"
    assert values.plain_name("a leading AI laboratory") == "leading ai laboratory"
    assert values.same_party("ANTHROPIC, PBC", "Anthropic PBC | Anthropic")
    assert values.same_party("Anthropic", "Anthropic PBC | Anthropic")
    assert not values.same_party("OpenAI", "Anthropic PBC | Anthropic")
    assert not values.same_party("", "not stated")
    assert values.same_party("not stated", "not stated")


def test_a_field_agrees_when_its_value_is_the_value_of_the_reference():
    reference = fields(other_party="Beta Cloud Inc. | Beta Cloud")
    same = fields(other_party="Beta Cloud", amount="220000000.0")
    for field in values.FIELDS:
        assert values.agrees(field, same, reference)
    assert not values.agrees("amount", fields(amount_stated="up to"), reference)
    assert not values.agrees("amount", fields(amount_unit="CAD"), reference)
    assert not values.agrees("amount", fields(amount="22000000"), reference)
    assert not values.agrees("kind", fields(kind="hardware"), reference)
    # A value that was not stored agrees with nothing
    assert not values.agrees("status", fields(status=""), reference)
    assert not values.agrees("amount", fields(amount=""), reference)
    none = fields(amount_stated="none", amount="", amount_unit="")
    assert values.agrees("amount", none, none)


# The measurement: the filings of the sets


def sec_client(world, sec, run_number=0):
    clock = FakeClock()
    clock.seconds = 3600 * run_number
    return SecClient(
        "fields.answer",
        CONTACT_STRING,
        log_path=world / "requests.csv",
        cache_folder=world / "cache",
        send=sec,
        clock=clock,
        project_folder=world,
    )


@pytest.fixture
def world(tmp_path):
    sets = [
        {"accession": A, "cik": "1", "month": "2026-11", "label": "yes", "use": "test"},
        {
            "accession": B,
            "cik": "2",
            "month": "2026-11",
            "label": "borderline",
            "use": "instructions",
        },
    ]
    write_rows(sets, tmp_path / "sets.csv", SET_COLUMNS)
    (tmp_path / "instructions.md").write_text(INSTRUCTIONS)
    (tmp_path / "label-instructions.md").write_text(LABEL_INSTRUCTIONS)
    return tmp_path


def run_sets(world, service, use="test", run_number=0, model="haiku"):
    sec = TableSec(
        {
            submission_address("1", A): (200, submission(A, TEXT)),
            submission_address("2", B): (200, submission(B, TEXT)),
        }
    )
    row = answer.sets_run(
        model,
        use,
        sec_client(world, sec, run_number),
        service,
        data_folder=world / "data",
        sets_path=world / "sets.csv",
        instructions_path=world / "instructions.md",
    )
    return row, sec.requests


def test_a_run_for_the_test_set_asks_for_its_filings_in_one_batch(world):
    service = FakeService({A: reply()})
    row, sec_requests = run_sets(world, service)

    assert list(service.sent[0]) == [A]
    assert '"yes"' in service.sent[0][A]["messages"][0]["content"]
    assert sec_requests == [submission_address("1", A)]
    stored = read_rows(world / "data" / SETS_ANSWERS_NAME)
    assert [(r["accession"], r["model"], r["state"]) for r in stored] == [
        (A, "haiku", "answered")
    ]
    assert stored[0]["instructions"] == checksum(INSTRUCTIONS)
    assert stored[0]["other_party"] == "Beta Cloud Inc."
    assert (row["filings"], row["listed"], row["answered"]) == ("sets-test", 1, 1)
    assert read_rows(world / "data" / RUN_LOG_NAME) == [
        {key: str(value) for key, value in row.items()}
    ]
    assert not answer.pending_path(world / "data", "haiku", "test").exists()


def test_a_second_run_asks_nothing_and_another_model_asks_again(world):
    run_sets(world, FakeService({A: reply()}))
    again = FakeService({A: reply()})
    row, sec_requests = run_sets(world, again, run_number=1)
    assert again.sent == [] and sec_requests == []
    assert (row["listed"], row["answered"]) == (1, 0)

    opus = FakeService({A: reply()})
    run_sets(world, opus, run_number=2, model="opus")
    assert list(opus.sent[0]) == [A]
    stored = read_rows(world / "data" / SETS_ANSWERS_NAME)
    assert [r["model"] for r in stored] == ["haiku", "opus"]


def test_a_batch_whose_answers_did_not_come_is_picked_up_by_the_next_run(world):
    late = FakeService({A: reply()}, fail_results="APITimeoutError")
    with pytest.raises(ServiceFailed):
        run_sets(world, late)
    assert read_rows(world / "data" / SETS_ANSWERS_NAME) == []
    assert answer.pending_path(world / "data", "haiku", "test").exists()

    late.fail_results = ""
    row, _ = run_sets(world, late, run_number=1)
    assert len(late.sent) == 1
    assert row["note"] == "picked up batch batch-1"
    assert read_rows(world / "data" / SETS_ANSWERS_NAME)[0]["state"] == "answered"


def test_a_batch_that_the_service_does_not_take_is_noted_and_nothing_is_stored(world):
    row, _ = run_sets(world, FakeService(fail_create="AuthenticationError, status 401"))
    assert row["note"] == "the batch was not sent: AuthenticationError, status 401"
    assert read_rows(world / "data" / SETS_ANSWERS_NAME) == []


# The rows of the page


class FakeSingle:
    """Answers one request at a time, from a list per filing."""

    def __init__(self, replies, fail=""):
        self.replies = {key: list(value) for key, value in replies.items()}
        self.fail = fail
        self.asked = []

    def ask(self, params):
        text = params["messages"][0]["content"]
        accession = next(key for key in self.replies if key in text)
        self.asked.append((accession, text))
        if self.fail:
            raise ServiceFailed(self.fail)
        return self.replies[accession].pop(0)


def label_row(accession, label, status="answered"):
    row = dict.fromkeys(LABEL_COLUMNS, "")
    row.update(
        accession=accession,
        model="haiku",
        instructions=checksum(LABEL_INSTRUCTIONS),
        status=status,
        label=label,
    )
    return row


@pytest.fixture
def page_world(world):
    """Three filings of a day: a "yes", a "borderline" and a "no"."""
    write_rows(
        [filing_row(A, "1"), filing_row(B, "2"), filing_row(C, "3")],
        world / "collector" / "filings-2026-12.csv",
        FILING_COLUMNS,
    )
    write_rows(
        [label_row(A, "yes"), label_row(B, "borderline"), label_row(C, "no")],
        world / "extraction" / "answers-2026-12.csv",
        LABEL_COLUMNS,
    )
    for accession in (A, B, C):
        store_cut(world / "collector-cache", accession, DOCS)
    return world


def run_page(world, service, run_number=0, quotes=None, party=None, answers=None):
    sec = TableSec(answers or {})
    row = answer.page_run(
        sec_client(world, sec, run_number),
        service,
        quotes or FakeNameCheck(),
        party or FakeNameCheck(),
        data_folder=world / "data",
        extraction_folder=world / "extraction",
        collector_folder=world / "collector",
        collector_cache=world / "collector-cache",
        instructions_path=world / "instructions.md",
        label_instructions_path=world / "label-instructions.md",
    )
    return row, sec.requests


def page_fields(world):
    rows = read_rows(fields_path("2026-12", world / "data"))
    return {row["accession"]: row for row in rows}


def test_a_run_asks_for_the_fields_of_each_row_and_of_no_other_filing(page_world):
    service = FakeSingle({A: [reply()], B: [reply(kind="hardware")]})
    row, sec_requests = run_page(page_world, service)

    assert [accession for accession, _ in service.asked] == [A, B]
    assert '"borderline"' in service.asked[1][1]
    # The cuts come from the Collector's cache
    assert sec_requests == []
    stored = page_fields(page_world)
    assert sorted(stored) == [A, B]
    assert stored[B]["kind"] == "hardware"
    assert (row["filings"], row["listed"], row["answered"]) == ("page", 2, 2)
    # A single request gets no discount: 2 answers of 1000 tokens in, 200 out
    # Two answers of the model of fields.files.MODEL, not in a batch
    assert float(row["cost"]) == pytest.approx(2 * answer_cost(MODEL, 1000, 200, False))


def test_a_second_run_right_after_it_asks_nothing(page_world):
    run_page(page_world, FakeSingle({A: [reply()], B: [reply()]}))
    service = FakeSingle({})
    row, _ = run_page(page_world, service, run_number=1)
    assert row is None
    assert service.asked == []
    assert len(read_rows(page_world / "data" / RUN_LOG_NAME)) == 1


def test_a_row_whose_fields_failed_is_asked_again_by_the_next_run(page_world):
    refused = Reply(stop_reason="refusal")
    run_page(page_world, FakeSingle({A: [refused], B: [reply()]}))
    assert page_fields(page_world)[A]["reason"] == "the model refused"

    service = FakeSingle({A: [reply()]})
    row, _ = run_page(page_world, service, run_number=1)
    assert [accession for accession, _ in service.asked] == [A]
    stored = page_fields(page_world)
    assert (stored[A]["state"], stored[B]["state"]) == ("answered", "answered")
    assert len(stored) == 2
    assert row["listed"] == 1


def test_the_fields_of_a_row_go_through_the_checks_for_names(page_world):
    party = FakeNameCheck(names_a_person=["Name: Beta Cloud"])
    run_page(page_world, FakeSingle({A: [reply()], B: [reply()]}), party=party)
    stored = page_fields(page_world)[A]
    assert (stored["other_party"], stored["other_party_check"]) == (
        "",
        "names a person",
    )
    assert stored["kind"] == "capacity"


def test_a_filing_that_is_too_long_is_asked_again_in_part(page_world, monkeypatch):
    monkeypatch.setattr("extraction.answer.MAX_PART_CHARACTERS", 40)
    too_long = Reply(error=TOO_LONG)
    in_the_part = reply(status_quote="Alpha Corp entered into a lease")
    service = FakeSingle({A: [too_long, in_the_part], B: [reply()]})
    run_page(page_world, service)

    texts = [text for accession, text in service.asked if accession == A]
    assert TEXT in texts[0]
    assert TEXT[:40] in texts[1] and TEXT[:41] not in texts[1]
    stored = page_fields(page_world)[A]
    assert (stored["state"], stored["reason"]) == ("answered", "read in part")
    # The quotes are checked against the whole cut
    assert stored["amount_check"] == "found"


def test_a_run_stops_when_the_service_gives_no_answer(page_world):
    service = FakeSingle({A: [reply()], B: [reply()]}, fail="AuthenticationError")
    row, _ = run_page(page_world, service)
    assert [accession for accession, _ in service.asked] == [A]
    assert row["note"] == "no answer from the service: AuthenticationError"
    assert page_fields(page_world) == {}
    # The next run asks for both again
    again = FakeSingle({A: [reply()], B: [reply()]})
    run_page(page_world, again, run_number=1)
    assert sorted(page_fields(page_world)) == [A, B]


def test_a_cut_that_is_in_no_cache_is_fetched_from_the_sec(page_world):
    for path in (page_world / "collector-cache").rglob("*"):
        if path.is_file() and A in path.name:
            path.unlink()
    answers = {submission_address("1", A): (200, submission(A, TEXT))}
    _, sec_requests = run_page(
        page_world, FakeSingle({A: [reply()], B: [reply()]}), answers=answers
    )
    assert sec_requests == [submission_address("1", A)]
    assert page_fields(page_world)[A]["state"] == "answered"


# The check of the other party's name (T16)


def test_set_c_holds_thirty_invented_names_and_set_d_the_parties_of_the_reference():
    reference = [
        {"accession": A, "other_party": "Beta Cloud Inc. | Beta Cloud"},
        {"accession": B, "other_party": "not stated"},
    ]
    rows = party_measure.set_rows(reference)
    set_c = [row for row in rows if row["set"] == "C"]
    assert len(set_c) == party_measure.SET_C_SIZE
    assert len({row["name"] for row in set_c}) == party_measure.SET_C_SIZE
    assert all(len(row["quote"].split()) <= 30 for row in set_c)
    # A filing without a party is not in set D, and set D stores no name
    assert [(r["accession"], r["name"]) for r in rows if r["set"] == "D"] == [(A, "")]


def test_the_stored_sets_are_what_the_reference_gives():
    stored = read_rows(party_measure.DATA_FOLDER / party_measure.SETS_NAME)
    expected = party_measure.set_rows(read_rows(party_measure.REFERENCE_PATH))
    assert stored == [{k: str(v) for k, v in row.items()} for row in expected]


class FakeNameService:
    def __init__(self):
        self.asked = []

    def ask(self, instructions, passage):
        self.asked.append(passage)
        person = "Novak" in passage
        text = json.dumps({"names_a_person": person})
        return Reply(stop_reason="end_turn", text=text, tokens_in=300, tokens_out=40)


def test_the_measurement_asks_once_about_each_name_with_its_quote(tmp_path):
    sets = [
        {
            "set": "C",
            "number": "1",
            "expected": "names a person",
            "name": "Anna Novak",
            "quote": "a loan from Anna Novak",
            "accession": "",
        },
        {
            "set": "D",
            "number": "1",
            "expected": "no person",
            "name": "",
            "quote": "",
            "accession": A,
        },
    ]
    write_rows(sets, tmp_path / party_measure.SETS_NAME, party_measure.SET_COLUMNS)
    reference = dict.fromkeys(REFERENCE_COLUMNS, "")
    reference.update(fields(other_party="Beta Cloud Inc. | Beta Cloud"), accession=A)
    write_rows([reference], tmp_path / "reference.csv", REFERENCE_COLUMNS)
    (tmp_path / "name_check.md").write_text("Does the name name a person?")

    def ask(service):
        return party_measure.ask(
            service,
            data_folder=tmp_path,
            instructions_path=tmp_path / "name_check.md",
            reference_path=tmp_path / "reference.csv",
            today="2026-12-13",
        )

    service = FakeNameService()
    results = ask(service)
    assert service.asked == [
        "Name: Anna Novak\nQuote: a loan from Anna Novak",
        "Name: Beta Cloud Inc.\nQuote: entered into a lease with Beta Cloud Inc.",
    ]
    assert [row["verdict"] for row in results] == ["names a person", "no person"]
    stored = read_rows(tmp_path / party_measure.RESULTS_NAME)
    assert "name" not in stored[0] and "quote" not in stored[0]
    with pytest.raises(ValueError, match="already"):
        ask(FakeNameService())


# The second reading (T15)

NO_AI = "Item 8.01 Other Events. The board met."
WITH_AI = "The Company bought servers for artificial intelligence workloads."


@pytest.fixture
def reading_world(world):
    """Four filings of 2026-12-01: three "no" and a "yes". One "no" is of a later day."""
    late = "0000000004-26-000004"
    write_rows(
        [
            filing_row(A, "1"),
            filing_row(B, "2"),
            filing_row(C, "3"),
            filing_row(late, "4", day="2026-12-12"),
        ],
        world / "collector" / "filings-2026-12.csv",
        FILING_COLUMNS,
    )
    labels = [
        label_row(A, "no"),
        label_row(B, "no"),
        label_row(C, "yes"),
        label_row(late, "no"),
    ]
    for row in labels:
        row["tokens_in"] = "1000"
    write_rows(labels, world / "extraction" / "answers-2026-12.csv", LABEL_COLUMNS)
    return world


def run_list(world, run_number=0, answers=None):
    table = {
        submission_address("1", A): (200, submission(A, WITH_AI)),
        submission_address("2", B): (200, submission(B, NO_AI)),
    }
    sec = TableSec(table if answers is None else answers)
    rows = second_reading.list_run(
        sec_client(world, sec, run_number),
        data_folder=world / "data",
        extraction_folder=world / "extraction",
        collector_folder=world / "collector",
        label_instructions_path=world / "label-instructions.md",
    )
    return rows, sec.requests


def test_the_list_holds_each_no_of_the_days_and_whether_it_has_an_ai_word(
    reading_world,
):
    rows, sec_requests = run_list(reading_world)
    assert [(row["accession"], row["ai_word"]) for row in rows] == [
        (A, "yes"),
        (B, "no"),
    ]
    assert rows[0]["tokens_in_first"] == "1000"
    assert len(sec_requests) == 2
    # A filing that is listed is not fetched again
    _, again = run_list(reading_world, run_number=1)
    assert again == []
    assert [
        row["accession"] for row in second_reading.with_ai_word(reading_world / "data")
    ] == [A]


def test_a_filing_that_the_sec_does_not_give_is_listed_as_not_fetched(reading_world):
    only_b = {submission_address("2", B): (200, submission(B, NO_AI))}
    rows, _ = run_list(reading_world, answers=only_b)
    assert [(row["accession"], row["ai_word"]) for row in rows] == [
        (A, "not fetched"),
        (B, "no"),
    ]
    # The next run tries it again
    rows, sec_requests = run_list(reading_world, run_number=1)
    assert sec_requests == [submission_address("1", A)]
    assert rows[0]["ai_word"] == "yes"


class FakeCounter:
    def __init__(self, tokens):
        self.tokens = tokens

    def count(self, model_id, instructions, text):
        return self.tokens[model_id]


def estimate(world, opus_tokens, sonnet_tokens):
    counter = FakeCounter(
        {"claude-opus-5-5": opus_tokens, "claude-sonnet-5-5": sonnet_tokens}
    )
    return second_reading.estimate_run(
        counter,
        data_folder=world / "data",
        cache_folder=world / "cache",
        label_instructions_path=world / "label-instructions.md",
    )


def test_the_estimate_counts_the_tokens_of_each_reader_at_the_price_of_a_batch(
    reading_world,
):
    run_list(reading_world)
    rows = estimate(reading_world, 1_000_000, 900_000)
    # One filing. Opus: (1,000,000 x 4 + 500 x 20) / 1,000,000 / 2 dollars
    assert [(row["model"], row["filings"], row["dollars"]) for row in rows] == [
        ("opus", 1, 2.0),
        ("sonnet", 1, 0.9),
    ]
    assert (
        read_rows(reading_world / "data" / second_reading.ESTIMATE_NAME)[0]["tokens_in"]
        == "1000000"
    )


def test_the_stronger_model_reads_unless_its_estimate_is_above_eight_dollars():
    def rows(opus, sonnet):
        return [
            {"model": "opus", "dollars": opus},
            {"model": "sonnet", "dollars": sonnet},
        ]

    assert second_reading.reader(rows("8.0", "4.0")) == "opus"
    assert second_reading.reader(rows("8.01", "4.0")) == "sonnet"
    assert second_reading.reader(rows("20", "9")) == ""


def ask_second(world, service, run="run-1"):
    return second_reading.ask_run(
        service,
        run,
        data_folder=world / "data",
        cache_folder=world / "cache",
        label_instructions_path=world / "label-instructions.md",
    )


def label_reply(label, quote="", document=""):
    text = json.dumps({"label": label, "quote": quote, "document": document})
    return Reply(stop_reason="end_turn", text=text, tokens_in=2000, tokens_out=300)


def test_the_second_reading_asks_only_for_the_filings_with_an_ai_word(reading_world):
    run_list(reading_world)
    estimate(reading_world, 5_000_000, 4_000_000)
    yes = label_reply(
        "yes", "servers for artificial intelligence workloads", "main.htm"
    )
    service = FakeService({A: yes})
    row = ask_second(reading_world, service)

    # The estimate for Opus is 10 dollars, so Sonnet reads
    assert row["model"] == "sonnet"
    assert list(service.sent[0]) == [A]
    assert service.sent[0][A]["model"] == "claude-sonnet-5-5"
    assert service.sent[0][A]["system"] == LABEL_INSTRUCTIONS
    stored = read_rows(reading_world / "data" / second_reading.ANSWERS_NAME)
    assert [(r["accession"], r["label"], r["quote_check"]) for r in stored] == [
        (A, "yes", "found")
    ]
    assert (row["filings"], row["listed"], row["answered"]) == ("second-reading", 1, 1)
    # A second run sends nothing
    again = FakeService({})
    ask_second(reading_world, again, run="run-2")
    assert again.sent == []


def test_nothing_is_sent_when_every_estimate_is_above_eight_dollars(reading_world):
    run_list(reading_world)
    estimate(reading_world, 50_000_000, 40_000_000)
    service = FakeService({})
    assert ask_second(reading_world, service) is None
    assert service.sent == []
