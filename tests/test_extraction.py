"""Tests for package 004: the extraction of one field.

None of them sends a request. A table answers in place of the SEC, a fake
service answers in place of Anthropic's Batch API, and a fake clock lets no
test wait.
"""

import json
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
from conftest import CONTACT_STRING, FakeClock

from database.export import COPY_FOLDER
from database.store import FolderStore
from extraction import answer, check, report, service
from extraction.files import (
    ANSWER_COLUMNS,
    RUN_COLUMNS,
    answer_cost,
    answers_path,
    checksum,
    paid_runs,
    read_rows,
    spent_in_month,
    write_rows,
)
from extraction.service import Reply, ServiceFailed
from extraction.withhold import withhold
from source_check.filings import submission_address
from source_check.sec_client import SecClient, path_in_cache
from source_check.text import Document

# The copy of the database in data/
COPY = FolderStore(COPY_FOLDER)
DAY = "2026-12-01"
A = "0000000001-26-000001"
B = "0000000002-26-000002"
C = "0000000003-26-000003"
# One of the five examples of the rule, which the measurement leaves out
EXAMPLE = "0001683168-26-009032"

TEXT_A = (
    "Alpha Corp signed an agreement with a leading AI laboratory to deliver "
    "100 megawatts of computing capacity."
)
QUOTE_A = "signed an agreement with a leading AI laboratory"
TEXT_B = "Item 8.01 Other Events. The board met."
INSTRUCTIONS = "Label the filing under the rule."


def submission(accession, main_text):
    return (
        f"<SEC-DOCUMENT>{accession}.txt : 20261201\n"
        f"ACCESSION NUMBER:\t\t{accession}\n"
        "CONFORMED SUBMISSION TYPE:\t8-K\n"
        "<DOCUMENT>\n<TYPE>8-K\n<FILENAME>main.htm\n"
        f"<TEXT>\n<html><body><p>{main_text}</p></body></html>\n</TEXT>\n</DOCUMENT>\n"
        "<DOCUMENT>\n<TYPE>EX-99.1\n<FILENAME>ex991.htm\n"
        "<TEXT>\n<html><body><p>Press release.</p></body></html>\n</TEXT>\n</DOCUMENT>\n"
        "<DOCUMENT>\n<TYPE>EX-10.1\n<FILENAME>ex101.htm\n"
        "<TEXT>\n<html><body><p>An agreement.</p></body></html>\n</TEXT>\n</DOCUMENT>\n"
    ).encode()


def filing_row(accession, cik, day=DAY, status="fetched"):
    return {
        "day": day,
        "accession": accession,
        "form": "8-K",
        "cik": cik,
        "company": f"Company {cik}",
        "status": status,
        "reason": "" if status == "fetched" else "status 404",
        "documents": "8-K EX-99.1",
        "characters": "100",
    }


def reply(label, quote="", document="", tokens_in=1000, tokens_out=200):
    text = json.dumps({"label": label, "quote": quote, "document": document})
    return Reply(
        stop_reason="end_turn", text=text, tokens_in=tokens_in, tokens_out=tokens_out
    )


YES_A = reply("yes", QUOTE_A, "main.htm")


class TableSec:
    """Answers from a table: address -> (status, body). Other addresses get 404."""

    def __init__(self, answers):
        self.answers = answers
        self.requests = []

    def __call__(self, address, contact_string):
        self.requests.append(address)
        return self.answers.get(address, (404, None))


class FakeService:
    """Answers in place of Anthropic's Batch API, and keeps what it was sent."""

    def __init__(self, replies=None, fail_create="", fail_results=""):
        self.replies = replies or {}
        self.fail_create = fail_create
        self.fail_results = fail_results
        # One dict of requests per batch, and the batches whose answers were asked for
        self.sent = []
        self.asked = []

    def create(self, requests):
        if self.fail_create:
            raise ServiceFailed(self.fail_create)
        self.sent.append(requests)
        return f"batch-{len(self.sent)}"

    def results(self, batch_id):
        self.asked.append(batch_id)
        if self.fail_results:
            raise ServiceFailed(self.fail_results)
        sent = {accession for requests in self.sent for accession in requests}
        return {a: self.replies.get(a, reply("no")) for a in sent | set(self.replies)}


def sec_answers():
    return {
        submission_address("1", A): (200, submission(A, TEXT_A)),
        submission_address("2", B): (200, submission(B, TEXT_B)),
    }


@pytest.fixture
def world(tmp_path):
    """The files a run reads: the labelled set, a month of the Collector, instructions."""
    set_rows = [
        {"accession": A, "cik": "1", "part_r": "yes", "part_k": "no", "part_p": "no"},
        {"accession": B, "cik": "2", "part_r": "yes", "part_k": "no", "part_p": "no"},
        {"accession": EXAMPLE, "cik": "9", "part_r": "no", "part_k": "yes"},
    ]
    write_rows(
        set_rows,
        tmp_path / "set.csv",
        ["accession", "cik", "part_r", "part_k", "part_p"],
    )
    month = [
        filing_row(B, "2"),
        filing_row(A, "1"),
        filing_row(C, "3", status="failed"),
        filing_row("0000000004-26-000004", "4", day="2026-12-02"),
    ]
    database(tmp_path).replace({"filings": month})
    (tmp_path / "instructions.md").write_text(INSTRUCTIONS)
    return tmp_path


@pytest.fixture
def run_answer(world):
    """Runs the answer program in the temporary folder. Runs in one test share it.

    Returns the run log row, the addresses asked of the SEC, and the service.
    """
    runs_so_far = []

    def run(
        filings="measurement-set",
        service=None,
        answers=None,
        model="haiku",
        name_check=None,
    ):
        clock = FakeClock()
        # Each run an hour after the one before, so each has a name of its own
        clock.seconds = 3600 * len(runs_so_far)
        runs_so_far.append(filings)
        sec = TableSec(sec_answers() if answers is None else answers)
        client = SecClient(
            "answer",
            CONTACT_STRING,
            cache_folder=world / "cache",
            send=sec,
            clock=clock,
            project_folder=world,
            store=database(world),
        )
        service = service or FakeService({A: YES_A})
        row = answer.answer_run(
            model,
            filings,
            client,
            service,
            database(world),
            data_folder=world / "data",
            set_path=world / "set.csv",
            instructions_path=world / "instructions.md",
            collector_cache=world / "collector-cache",
            name_check=name_check,
        )
        return row, sec.requests, service

    return run


def database(world):
    """The tables of the runs of a test, as a folder of CSV files."""
    return FolderStore(world / "database")


def stored(world, filings="measurement-set"):
    if filings in ("measurement-set", "trial"):
        return read_rows(answers_path(filings, world / "data", world / "cache"))
    return database(world).rows("answers")


# Where things are kept, and what they cost


def test_each_kind_of_filings_has_its_answers_file(tmp_path):
    data, cache = tmp_path / "data", tmp_path / "cache"
    assert (
        answers_path("measurement-set", data, cache).name
        == "answers-measurement-set.csv"
    )
    # The answers of the trial are not kept, so they stay in the cache
    assert answers_path("trial", data, cache).parent == cache


def test_the_checksum_changes_with_one_character():
    assert checksum("Label the filing.") == checksum("Label the filing.")
    assert checksum("Label the filing.") != checksum("Label the filing!")


def test_an_answer_costs_half_with_the_batch_api_and_more_for_a_long_prompt():
    # Claude Haiku 5.5: 0.10 and 0.50 dollars per million tokens in and out
    assert answer_cost("haiku", 100_000, 0, batch=False) == pytest.approx(0.01)
    assert answer_cost("haiku", 0, 1_000_000, batch=True) == pytest.approx(0.25)
    # Above 100,000 tokens in, the long prices apply: 0.50 and 2.50
    assert answer_cost("haiku", 200_000, 0, batch=False) == pytest.approx(0.10)
    assert answer_cost("sonnet", 1_000_000, 0, batch=False) == pytest.approx(2.00)


# The connection to the service


def test_the_program_needs_a_key_and_never_shows_it():
    service.check_key({"ANTHROPIC_API_KEY": "set-by-the-network"})
    for environ in ({}, {"ANTHROPIC_API_KEY": "  "}):
        with pytest.raises(service.KeyMissing):
            service.check_key(environ)


def test_every_request_has_the_same_settings_and_the_fixed_form():
    params = service.request_params("claude-haiku-5-5", INSTRUCTIONS, "The filing.")
    assert params["model"] == "claude-haiku-5-5"
    assert params["system"] == INSTRUCTIONS
    assert params["messages"] == [{"role": "user", "content": "The filing."}]
    assert params["output_config"]["effort"] == "medium"
    schema = params["output_config"]["format"]["schema"]
    assert schema["properties"]["label"]["enum"] == ["yes", "borderline", "no"]
    assert schema["required"] == ["label", "quote", "document"]


def test_each_document_of_the_cut_is_sent_between_its_tags():
    docs = [
        Document("8-K", "main.htm", "Main text."),
        Document("EX-99.1", "p.htm", "PR"),
    ]
    text = service.filing_text(A, docs)
    assert text.startswith(f"The filing {A}.")
    assert '<document file="main.htm" type="8-K">\nMain text.\n</document>' in text
    assert '<document file="p.htm" type="EX-99.1">\nPR\n</document>' in text


def test_each_kind_of_batch_result_becomes_a_reply():
    message = SimpleNamespace(
        stop_reason="end_turn",
        content=[SimpleNamespace(type="text", text='{"label": "no"}')],
        usage=SimpleNamespace(input_tokens=900, output_tokens=150),
    )
    done = service.reply_of(SimpleNamespace(type="succeeded", message=message))
    assert done == Reply(
        stop_reason="end_turn", text='{"label": "no"}', tokens_in=900, tokens_out=150
    )

    error = SimpleNamespace(error=SimpleNamespace(type="invalid_request_error"))
    errored = service.reply_of(SimpleNamespace(type="errored", error=error))
    assert errored.error == "error from the service: invalid_request_error"
    assert service.reply_of(SimpleNamespace(type="expired")).error == (
        "the request was expired"
    )


class FakeBatches:
    """Stands in for client.messages.batches: two looks while processing, then ended."""

    def __init__(self, error=None):
        self.error = error
        self.created = None
        self.looks = 0

    def create(self, requests):
        if self.error:
            raise self.error
        self.created = requests
        return SimpleNamespace(id="msgbatch_1")

    def retrieve(self, batch_id):
        self.looks += 1
        counts = SimpleNamespace(processing=1, succeeded=0)
        status = "ended" if self.looks > 2 else "in_progress"
        return SimpleNamespace(processing_status=status, request_counts=counts)

    def results(self, batch_id):
        expired = SimpleNamespace(type="expired")
        return [SimpleNamespace(custom_id=B, result=expired)]


def test_the_batch_service_sends_once_and_waits_until_the_batch_has_ended():
    batches = FakeBatches()
    waits = []
    client = SimpleNamespace(messages=SimpleNamespace(batches=batches))
    batch_service = service.BatchService(client, sleep=waits.append)

    assert batch_service.create({A: {"model": "m"}}) == "msgbatch_1"
    assert batches.created == [{"custom_id": A, "params": {"model": "m"}}]
    replies = batch_service.results("msgbatch_1")
    assert waits == [service.WAIT_SECONDS, service.WAIT_SECONDS]
    assert replies == {B: Reply(error="the request was expired")}


def test_an_error_of_the_service_names_its_kind_and_status_only():
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages/batches")
    refused = anthropic.AuthenticationError(
        "invalid x-api-key", response=httpx2.Response(401, request=request), body=None
    )
    client = SimpleNamespace(messages=SimpleNamespace(batches=FakeBatches(refused)))
    with pytest.raises(ServiceFailed) as failed:
        service.BatchService(client).create({A: {}})
    assert str(failed.value) == "AuthenticationError, status 401"
    no_connection = anthropic.APIConnectionError(request=request)
    assert str(service.failure(no_connection)) == "APIConnectionError"


# One answer

DOCS_A = [Document("8-K", "main.htm", TEXT_A), Document("EX-99.1", "ex991.htm", "PR")]


@pytest.mark.parametrize(
    ("text", "label", "quote_check"),
    [
        (YES_A.text, "yes", "found"),
        (
            reply("borderline", "a leading AI   laboratory", "main.htm").text,
            "borderline",
            "found",
        ),
        (reply("yes", "an agreement with OpenAI", "main.htm").text, "yes", "not found"),
        # A quote for "no" is not stored
        (reply("no", "anything", "main.htm").text, "no", ""),
    ],
)
def test_an_answer_in_the_fixed_form_is_read_and_its_quote_checked(
    text, label, quote_check
):
    stored_answer, problem = answer.read_answer(text, DOCS_A)
    assert problem == ""
    assert stored_answer["label"] == label
    assert stored_answer["quote_check"] == quote_check
    if label == "no":
        assert stored_answer["quote"] == stored_answer["document"] == ""


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("Yes, it is.", "the answer is not in the fixed form"),
        (json.dumps({"label": "maybe"}), "the answer is not in the fixed form"),
        (reply("yes", "", "main.htm").text, 'no quote for a "yes"'),
        (
            reply("yes", QUOTE_A, "ex101.htm").text,
            "the quote names no document of the cut",
        ),
    ],
)
def test_an_answer_that_breaks_the_rules_fails_with_the_reason(text, problem):
    assert answer.read_answer(text, DOCS_A) == ({}, problem)


@pytest.mark.parametrize(
    ("given", "reason"),
    [
        (
            Reply(error="error from the service: overloaded_error"),
            "error from the service: overloaded_error",
        ),
        (Reply(stop_reason="refusal", text="{}"), "the model refused"),
        (
            Reply(stop_reason="max_tokens", text='{"lab'),
            "the answer was cut off at the token limit",
        ),
    ],
)
def test_an_error_a_refusal_or_a_cut_off_answer_fails(given, reason):
    row = answer.answer_row(A, "haiku", "abc", given, DOCS_A)
    assert (row["status"], row["reason"], row["label"]) == ("failed", reason, "")


# The filings


def test_the_measurement_set_leaves_out_the_examples_of_the_rule(world):
    filings = answer.measurement_set(world / "set.csv")
    assert [f["accession"] for f in filings] == [A, B]


def test_a_day_holds_its_fetched_filings_in_accession_order(world):
    filings = answer.day_filings(DAY, database(world))
    assert filings == [
        {"accession": A, "cik": "1", "form": "8-K"},
        {"accession": B, "cik": "2", "form": "8-K"},
    ]


# A run


def test_a_run_answers_each_filing_and_stores_label_quote_and_tokens(run_answer, world):
    row, requests, fake = run_answer()

    assert len(requests) == 2
    assert list(fake.sent[0]) == [A, B]
    params = fake.sent[0][A]
    assert params["model"] == "claude-haiku-5-5"
    assert params["system"] == INSTRUCTIONS
    assert TEXT_A in params["messages"][0]["content"]
    # Only the cut: the exhibit 10 is not sent
    assert "An agreement." not in params["messages"][0]["content"]

    rows = stored(world)
    assert [(r["accession"], r["label"], r["quote_check"]) for r in rows] == [
        (A, "yes", "found"),
        (B, "no", ""),
    ]
    assert {r["instructions"] for r in rows} == {checksum(INSTRUCTIONS)}
    assert rows[0]["tokens_in"] == "1000"
    assert (row["listed"], row["answered"], row["failed"]) == (2, 2, 0)
    assert row["sec_requests"] == 2
    assert row["cost"] == pytest.approx(0.0002)
    assert len(database(world).rows("answer_runs")) == 1


def test_the_complete_submission_is_deleted_and_the_cut_kept(run_answer, world):
    run_answer()
    address = submission_address("1", A)
    assert not path_in_cache(address, world / "cache").exists()
    assert answer.cached_cut(world / "cache", A)[0].text == TEXT_A


def test_a_second_run_sends_nothing_and_changes_only_the_run_log(run_answer, world):
    run_answer()
    folders = (world / "data", world / "database")
    before = {
        path.name: path.read_text()
        for folder in folders
        for path in folder.iterdir()
        if path.name != "answer_runs.csv"
    }
    row, requests, fake = run_answer()
    after = {
        path.name: path.read_text()
        for folder in folders
        for path in folder.iterdir()
        if path.name != "answer_runs.csv"
    }
    assert requests == [] and fake.sent == [] and fake.asked == []
    assert after == before
    assert len(database(world).rows("answer_runs")) == 2
    assert row["note"] == "every filing has an answer, nothing to ask"


def test_a_failed_answer_is_asked_for_again_and_an_answer_is_not(run_answer, world):
    busy = Reply(error="error from the service: overloaded_error")
    row, _, _ = run_answer(service=FakeService({A: YES_A, B: busy}))
    assert row["failed"] == 1
    assert row["note"] == "the next run asks for the failed ones again"
    assert stored(world)[1]["reason"] == "error from the service: overloaded_error"

    row, requests, fake = run_answer()
    assert list(fake.sent[0]) == [B]
    # The cut of B is in the cache, so the SEC is not asked again
    assert requests == []
    assert [r["status"] for r in stored(world)] == ["answered", "answered"]


@pytest.mark.parametrize(
    ("given", "reason"),
    [
        (Reply(stop_reason="refusal", text=""), "the model refused"),
        (
            Reply(stop_reason="max_tokens", text='{"lab'),
            "the answer was cut off at the token limit",
        ),
        (
            Reply(stop_reason="end_turn", text="Yes, it is."),
            "the answer is not in the fixed form",
        ),
        (
            # As for a filing that is too long for the model
            Reply(error="error from the service: invalid_request_error"),
            "error from the service: invalid_request_error",
        ),
    ],
)
def test_an_answer_that_failed_for_good_is_not_asked_again(
    run_answer, world, given, reason
):
    row, _, _ = run_answer(service=FakeService({A: YES_A, B: given}))
    assert row["note"] == "the failed ones are not asked for again"
    before = stored(world)
    assert before[1]["reason"] == reason

    row, requests, fake = run_answer()
    assert requests == [] and fake.sent == []
    assert row["note"] == "every filing has an answer, nothing to ask"
    assert stored(world) == before


@pytest.mark.parametrize(
    ("status", "reason", "settled"),
    [
        ("answered", "", True),
        ("failed", "the model refused", True),
        ("failed", "error from the service: invalid_request_error", True),
        ("failed", "error from the service: overloaded_error", False),
        ("failed", "the request was expired", False),
        ("failed", "filing not fetched: status 503", False),
        ("failed", "the batch was not sent: AuthenticationError, status 401", False),
        ("failed", "the check for names got no answer: status 529", False),
        ("failed", "the quote has more than 30 words", False),
    ],
)
def test_only_a_reason_that_can_go_away_is_asked_again(status, reason, settled):
    assert answer.is_settled({"status": status, "reason": reason}) is settled


def test_a_too_long_quote_keeps_its_label_and_is_not_stored():
    words = " ".join(["word"] * 31)
    stored_answer, problem = answer.read_answer(
        reply("borderline", words, "main.htm").text, DOCS_A
    )
    assert problem == ""
    assert stored_answer == {
        "label": "borderline",
        "quote": "",
        "document": "main.htm",
        "quote_check": "too long",
    }
    # 30 words are allowed, and checked against the document as before
    thirty = " ".join(["word"] * 30)
    stored_answer, _ = answer.read_answer(reply("yes", thirty, "main.htm").text, DOCS_A)
    assert stored_answer["quote_check"] == "not found"


def test_an_answer_with_a_too_long_quote_is_not_asked_for_again(run_answer, world):
    too_long = reply("yes", " ".join(["word"] * 31), "main.htm")
    row, _, _ = run_answer(service=FakeService({A: too_long}))
    assert row["failed"] == 0
    first = stored(world)[0]
    assert (first["status"], first["label"]) == ("answered", "yes")
    assert (first["quote"], first["quote_check"]) == ("", "too long")

    row, requests, fake = run_answer()
    assert fake.sent == [] and requests == []
    assert row["note"] == "every filing has an answer, nothing to ask"


def test_a_too_long_quote_counts_in_t8_as_not_found():
    rows = [
        {"accession": "a", "status": "answered", "label": "yes"},
        {"accession": "b", "status": "answered", "label": "yes"},
    ]
    rows[0]["quote_check"], rows[1]["quote_check"] = "found", "too long"
    result = report.thresholds(["a", "b"], {"a": "yes", "b": "yes"}, rows)
    assert result["t8"][:2] == (1, 2)


def test_new_instructions_ask_for_every_filing_again(run_answer, world):
    run_answer()
    (world / "instructions.md").write_text(INSTRUCTIONS + " Changed.")
    _, _, fake = run_answer()
    assert list(fake.sent[0]) == [A, B]
    # The answers with the old instructions stay; the check finds them
    assert len(stored(world)) == 4


def test_a_filing_that_could_not_be_fetched_is_not_sent_to_the_model(run_answer, world):
    answers = {submission_address("1", A): (200, submission(A, TEXT_A))}
    row, _, fake = run_answer(answers=answers)
    assert list(fake.sent[0]) == [A]
    failed = stored(world)[1]
    assert (failed["accession"], failed["reason"]) == (
        B,
        "filing not fetched: status 404",
    )
    assert row["failed"] == 1


def test_a_batch_the_service_did_not_take_fails_and_is_asked_again(run_answer, world):
    refused = FakeService(fail_create="AuthenticationError, status 401")
    row, _, _ = run_answer(service=refused)
    reason = "the batch was not sent: AuthenticationError, status 401"
    assert [r["reason"] for r in stored(world)] == [reason, reason]
    assert row["note"] == reason
    assert database(world).rows("pending_batches") == []

    _, requests, fake = run_answer()
    assert list(fake.sent[0]) == [A, B]
    assert requests == []


def test_answers_that_did_not_come_are_picked_up_without_sending_again(
    run_answer, world
):
    row, _, _ = run_answer(service=FakeService(fail_results="APIConnectionError"))
    assert "did not come" in row["note"]
    assert answer.pending_note(database(world), "haiku", "measurement-set")
    assert stored(world) == []

    later = FakeService({A: YES_A, B: reply("no")})
    row, requests, fake = run_answer(service=later)
    assert fake.sent == [] and fake.asked == ["batch-1"] and requests == []
    assert row["note"] == "picked up batch batch-1"
    assert [r["label"] for r in stored(world)] == ["yes", "no"]
    assert database(world).rows("pending_batches") == []


def test_the_trial_takes_three_filings_with_an_ai_word_and_two_without(
    run_answer, world
):
    texts = {
        "0000000011-26-000011": TEXT_B,
        "0000000012-26-000012": TEXT_B,
        "0000000013-26-000013": TEXT_A,
        "0000000014-26-000014": "A data center lease.",
        "0000000015-26-000015": TEXT_A,
        "0000000016-26-000016": TEXT_A,
        "0000000017-26-000017": TEXT_B,
    }
    rows = [filing_row(acc, acc[8:10]) for acc in texts]
    database(world).replace({"filings": rows})
    answers = {
        submission_address(acc[8:10], acc): (200, submission(acc, text))
        for acc, text in texts.items()
    }

    row, requests, fake = run_answer("trial", answers=answers)
    assert list(fake.sent[0]) == [
        "0000000013-26-000013",
        "0000000014-26-000014",
        "0000000015-26-000015",
        "0000000011-26-000011",
        "0000000012-26-000012",
    ]
    # It stops fetching once it has the five
    assert len(requests) == 5
    assert len(stored(world, "trial")) == 5
    assert not (world / "data" / "answers-trial.csv").exists()
    assert row["filings"] == "trial"


def refuse(*args, **kwargs):
    raise AssertionError("no client may be made")


@pytest.mark.parametrize("args", [["gpt", "trial"], ["haiku", "tomorrow"], ["haiku"]])
def test_the_program_refuses_a_wrong_model_or_filings(args, monkeypatch):
    monkeypatch.setattr(answer, "sec_client", refuse)
    assert answer.main(args) == 2


def test_the_program_stops_without_a_key(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("SEC_USER_AGENT", CONTACT_STRING)
    monkeypatch.setattr(answer, "sec_client", refuse)
    assert answer.main(["haiku", "trial"]) == 2
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().err


# A quote that names a person


def test_a_quote_taken_out_keeps_the_label_and_counts_as_not_found():
    rows = [
        {
            "accession": A,
            "model": "haiku",
            "label": "yes",
            "quote": "x",
            "quote_check": "found",
        },
        {
            "accession": A,
            "model": "sonnet",
            "label": "yes",
            "quote": "x",
            "quote_check": "found",
        },
    ]
    assert withhold(rows, A, "haiku") == 1
    assert (rows[0]["label"], rows[0]["quote"], rows[0]["quote_check"]) == (
        "yes",
        "",
        "names a person",
    )
    assert rows[1]["quote"] == "x"
    assert withhold(rows, A, "haiku") == 0


# The numbers


def measured(yes_right=20, wrong_yes=3, not_found=0):
    """25 reference "yes" and 288 reference "no", answered as the arguments say."""
    reference = {f"y{i}": "yes" for i in range(25)} | {
        f"n{i}": "no" for i in range(288)
    }
    rows = []
    for i in range(25):
        label = "yes" if i < yes_right else "no"
        rows.append({"accession": f"y{i}", "status": "answered", "label": label})
    for i in range(288):
        rows.append(
            {
                "accession": f"n{i}",
                "status": "answered",
                "label": "yes" if i < wrong_yes else "no",
            }
        )
    quoted = [row for row in rows if row["label"] == "yes"]
    for number, row in enumerate(quoted):
        row["quote_check"] = "not found" if number < not_found else "found"
    for row in rows:
        row.setdefault("quote_check", "")
    return list(reference), reference, rows


def test_the_thresholds_pass_at_their_bands():
    result = report.thresholds(*measured())
    assert result == {"t6": (20, 25, True), "t7": (3, 288, True), "t8": (23, 23, True)}


@pytest.mark.parametrize(
    ("changes", "failing"),
    [({"yes_right": 19}, "t6"), ({"wrong_yes": 4}, "t7"), ({"not_found": 2}, "t8")],
)
def test_a_model_outside_a_band_does_not_pass(changes, failing):
    result = report.thresholds(*measured(**changes))
    assert [name for name, (_, _, ok) in result.items() if not ok] == [failing]


def test_a_failed_answer_counts_as_a_missed_yes():
    accessions, reference, rows = measured()
    rows[0] = {"accession": "y0", "status": "failed", "label": "", "quote_check": ""}
    assert report.thresholds(accessions, reference, rows)["t6"] == (19, 25, False)


def test_one_month_is_the_mean_answer_times_the_filings_of_a_month():
    rows = [{"tokens_in": "10000", "tokens_out": "1000"}] * 3
    with_batch, without_batch = report.month_cost("haiku", rows, report.read_prices())
    # (10,000 x 0.10 + 1,000 x 0.50) / 1,000,000 dollars, times 6,256 filings
    assert without_batch == pytest.approx(0.0015 * 6256)
    assert with_batch == pytest.approx(without_batch / 2)


def test_the_cheapest_model_that_passes_is_chosen_up_to_25_dollars():
    assert report.chosen_model({}) is None
    cheap = {"passed": True, "month": 8}
    dear = {"passed": True, "month": 30}
    assert (
        report.chosen_model({"haiku": cheap, "sonnet": {"passed": True, "month": 20}})
        == "haiku"
    )
    assert (
        report.chosen_model({"haiku": {"passed": False, "month": 5}, "sonnet": dear})
        is None
    )
    assert report.chosen_model({"haiku": {"passed": False, "month": 5}}) is None


@pytest.fixture
def report_world(run_answer, world):
    labels = [
        {"accession": A, "label": "yes"},
        {"accession": B, "label": "no"},
        {"accession": EXAMPLE, "label": "yes"},
    ]
    write_rows(labels, world / "labels.csv", ["accession", "label"])
    run_answer()
    return world


def build(world):
    return report.build_report(
        database(world),
        data_folder=world / "data",
        set_path=world / "set.csv",
        labels_path=world / "labels.csv",
        instructions_path=world / "instructions.md",
    )


def test_the_numbers_file_of_package_004_matches_the_data_files():
    # Fails if the data changed and the report was not run again (spec 006).
    # The data are the copy of the database in data/ (spec 014)
    assert report.NUMBERS_PATH.read_text() == report.build_report(COPY)


def test_the_numbers_file_holds_every_number_and_is_the_same_twice(report_world):
    text = build(report_world)
    assert text == build(report_world)
    for part in [
        "without the five examples of the rule: 2 filings",
        "## Claude Haiku 5.5 on the measurement set",
        "| T6 | 1 of the 1 reference",
        "| 20 or more | not passed |",
        "| T8 | 1 of 1 quotes",
        "Part R: drawn from the source:",
        "Per filing day",
        "95 % interval",
        "One month of the source (6,256 filings)",
        "No measured model passes T6, T7 and T8.",
        "Total: 0.00 dollars. Budget: 60 dollars (within the budget).",
    ]:
        assert part in text


# The check


def test_the_instructions_hold_the_rule_and_the_decided_readings():
    instructions = answer.INSTRUCTIONS_PATH.read_text()
    readings = check.decided_readings(check.SPEC_PATH.read_text())
    assert len(readings) == 7
    assert check.rule_in_instructions(instructions, check.RULE_PATH.read_text())[0]
    assert check.readings_in_instructions(instructions, readings)[0]

    changed = instructions.replace("highest label", "high label")
    ok, detail = check.readings_in_instructions(changed, readings)
    assert not ok and "Several agreements in one filing." in detail


def test_only_haiku_is_needed_if_it_passes():
    assert check.models_to_measure({"haiku": {"passed": True}}) == ["haiku"]
    assert check.models_to_measure({"haiku": {"passed": False}}) == [
        "haiku",
        "sonnet",
        "opus",
    ]
    assert check.models_to_measure({}) == ["haiku", "sonnet", "opus"]


def test_the_check_finds_a_filing_without_answer_and_a_failure_without_reason():
    rows = [
        {"accession": "a", "model": "haiku", "status": "answered", "reason": ""},
        {"accession": "b", "model": "haiku", "status": "failed", "reason": ""},
        {"accession": "x", "model": "haiku", "status": "answered", "reason": ""},
        {"accession": "c", "model": "sonnet", "status": "answered", "reason": ""},
    ]
    ok, detail = check.answers_complete(["a", "b", "c"], rows, "haiku")
    assert not ok
    assert "1 without an answer, the first c" in detail
    assert "b: failed without a reason" in detail
    assert "x is not one of the filings" in detail
    assert check.answers_complete(["c"], rows, "sonnet")[0]


def test_a_filing_of_a_day_that_waits_for_a_batch_may_have_no_answer_yet():
    filings = [
        {"accession": "a", "day": "2026-12-10", "status": "fetched"},
        {"accession": "b", "day": "2026-12-10", "status": "failed"},
        {"accession": "c", "day": "2026-12-11", "status": "fetched"},
    ]
    notes = [{"filings": "2026-12-10"}, {"filings": "trial"}]
    waiting = check.waiting_filings(filings, notes)
    assert waiting == {"a"}

    # "a" was asked before and failed, and waits for its second batch
    rows = [
        {
            "accession": "a",
            "model": "haiku",
            "status": "failed",
            "reason": "no result for this request",
        },
    ]
    ok, detail = check.answers_complete(["a", "c"], rows, "haiku", may_wait=waiting)
    assert not ok
    assert "1 without an answer, the first c" in detail
    assert "is not one of the filings" not in detail
    assert check.answers_complete(["a"], rows, "haiku", may_wait=waiting)[0]
    assert check.answers_complete(["a"], [], "haiku", may_wait=waiting)[0]
    assert not check.answers_complete(["a"], [], "haiku")[0]


@pytest.mark.parametrize(
    ("changes", "problems"),
    [
        ({}, []),
        ({"label": "no", "quote": "", "document": "", "quote_check": ""}, []),
        ({"label": "no"}, ['an answer "no" has a quote']),
        ({"quote_check": ""}, ["not marked found or not found"]),
        ({"quote": " ".join(["word"] * 31)}, ["more than 30 words"]),
        ({"document": ""}, ["no document"]),
        ({"quote_check": "names a person"}, ["a quote that names a person is stored"]),
        ({"quote_check": "names a person", "quote": ""}, []),
        ({"quote_check": "too long"}, ["a quote that is too long is stored"]),
        ({"quote_check": "too long", "quote": ""}, []),
        ({"status": "failed", "label": "", "quote": ""}, []),
    ],
)
def test_the_quote_rules_of_criterion_5(changes, problems):
    row = {
        "status": "answered",
        "label": "yes",
        "quote": QUOTE_A,
        "document": "main.htm",
        "quote_check": "found",
    } | changes
    assert check.quote_problems(row) == problems


def test_a_quote_is_checked_again_against_its_cut_while_the_cut_is_cached(
    run_answer, world
):
    run_answer()
    rows = stored(world)
    rows[0]["quote_check"] = "not found"
    ok, detail = check.quotes_against_cut({"answers.csv": rows}, world / "cache")
    assert not ok and "marked not found, wrongly" in detail


def test_quotes_are_not_checked_when_no_cut_is_in_the_cache(run_answer, world):
    run_answer()
    rows = stored(world)
    # A wrong mark, which the check would find if it had the cut
    rows[0]["quote_check"] = "not found"
    ok, detail = check.quotes_against_cut({"answers.csv": rows}, world / "elsewhere")
    assert ok is None
    assert "0 checked against the cut, 1 not" in detail
    # Without an answer that has a quote there is nothing to check: ok
    assert check.quotes_against_cut({"answers.csv": []}, world / "elsewhere")[0]
    # The cut can also come from the cache of the Collector (spec 008)
    ok, detail = check.quotes_against_cut(
        {"answers.csv": rows}, world / "elsewhere", collector_cache=world / "cache"
    )
    assert not ok and "1 checked against the cut, 0 not" in detail


def test_a_line_that_was_not_checked_says_so_and_does_not_fail_the_program():
    assert check.ending(None) == "not checked"
    assert (check.ending(True), check.ending(False)) == ("ok", "FAILED")
    assert check.exit_code([("a", (True, "")), ("b", (None, ""))]) == 0
    assert check.exit_code([("a", (None, "")), ("b", (False, ""))]) == 1


def test_contact_details_and_keys_are_found_but_not_reserved_examples():
    assert check.contact_detail_in("Write to " + "ir" + "@company.com today")
    # Built from parts, so this file holds no number outside the reserved ones
    assert check.contact_detail_in("Call (212) 555-" + "2368")
    assert not check.contact_detail_in("Test Project test@example.com")
    assert not check.contact_detail_in("Call (212) 555-0100")
    # Built from parts, so this file holds no key
    assert check.API_KEY.search("key " + "sk-" + "ant-api03-" + "x" * 30)
    assert not check.API_KEY.search("the pattern sk-ant-[\\w-]")


def test_contact_details_are_found_by_file_and_line(tmp_path):
    (tmp_path / "notes.csv").write_text("a,b\n1,ir" + "@company.com\n")
    ok, detail = check.no_contact_details([tmp_path / "notes.csv"], tmp_path)
    assert not ok and detail == "1 files, notes.csv line 2"


def test_the_run_log_must_match_the_request_log():
    request_log = [{"run": "answer-1"}, {"run": "answer-1"}, {"run": "answer-2"}]
    runs = [
        {"run": "answer-1", "sec_requests": "2"},
        {"run": "answer-3", "sec_requests": "0"},
    ]
    ok, detail = check.run_log_matches(runs, request_log)
    assert not ok and "runs without a row in the run log: ['answer-2']" in detail
    runs.append({"run": "answer-2", "sec_requests": "1"})
    assert check.run_log_matches(runs, request_log)[0]


def test_answer_rows_have_the_columns_of_the_answers_file(run_answer, world):
    run_answer()
    assert list(stored(world)[0]) == ANSWER_COLUMNS


# A filing that is too long for the model (spec 009)

DAY = "2026-12-01"


def day_answers(world):
    return {row["accession"]: row for row in database(world).rows("answers")}


def errored(kind, message):
    error = SimpleNamespace(type=kind, message=message)
    return SimpleNamespace(type="errored", error=SimpleNamespace(error=error))


def test_the_service_calling_a_request_too_long_gets_a_reason_of_its_own():
    too_long = errored(
        "invalid_request_error", "prompt is too long: 2909230 tokens > 1000000 maximum"
    )
    assert service.reply_of(too_long).error == service.TOO_LONG
    other = errored("invalid_request_error", "something else is wrong")
    assert (
        service.reply_of(other).error == "error from the service: invalid_request_error"
    )


def test_the_part_of_a_cut_is_its_beginning_document_by_document(monkeypatch):
    monkeypatch.setattr(answer, "MAX_PART_CHARACTERS", 15)
    docs = [
        Document(type="8-K", file_name="main.htm", text="0123456789"),
        Document(type="EX-99.1", file_name="press.htm", text="abcdefghij"),
        Document(type="EX-99.2", file_name="more.htm", text="left out"),
    ]
    part = answer.part_of(docs)
    assert [(doc.file_name, doc.text) for doc in part] == [
        ("main.htm", "0123456789"),
        ("press.htm", "abcde"),
    ]


def test_a_filing_refused_as_too_long_is_asked_again_in_part(
    world, run_answer, monkeypatch
):
    monkeypatch.setattr(answer, "MAX_PART_CHARACTERS", 20)
    refused = FakeService({A: Reply(error=service.TOO_LONG)})
    row, _, _ = run_answer(DAY, service=refused)
    assert day_answers(world)[A]["reason"] == service.TOO_LONG
    assert row["note"] == "the next run asks for the failed ones again"

    row, _, second = run_answer(DAY)

    # Only the refused filing is asked for, and only its first 20 characters
    assert list(second.sent[0]) == [A]
    sent_text = second.sent[0][A]["messages"][0]["content"]
    assert TEXT_A[:20] in sent_text
    assert TEXT_A[:21] not in sent_text
    stored = day_answers(world)[A]
    assert (stored["status"], stored["label"]) == ("answered", "yes")
    assert stored["reason"] == "read in part"
    # The quote is checked against the whole cut
    assert stored["quote_check"] == "found"

    row, _, third = run_answer(DAY)
    assert third.sent == []


def test_a_part_that_is_still_too_long_stays_failed(world, run_answer):
    refused = FakeService({A: Reply(error=service.TOO_LONG)})
    run_answer(DAY, service=refused)
    run_answer(DAY, service=FakeService({A: Reply(error=service.TOO_LONG)}))

    stored = day_answers(world)[A]
    assert stored["status"] == "failed"
    assert stored["reason"] == (
        "read in part, and failed: the filing is too long for the model"
    )
    _, _, third = run_answer(DAY)
    assert third.sent == []


def test_a_part_that_failed_for_a_reason_that_can_go_away_is_asked_in_part_again(
    world, run_answer, monkeypatch
):
    monkeypatch.setattr(answer, "MAX_PART_CHARACTERS", 20)
    run_answer(DAY, service=FakeService({A: Reply(error=service.TOO_LONG)}))
    busy = Reply(error="error from the service: overloaded_error")
    run_answer(DAY, service=FakeService({A: busy}))
    assert day_answers(world)[A]["reason"] == service.TOO_LONG

    _, _, third = run_answer(DAY)
    assert TEXT_A[:21] not in third.sent[0][A]["messages"][0]["content"]
    assert day_answers(world)[A]["reason"] == "read in part"


def test_a_batch_picked_up_later_still_knows_what_was_asked_in_part(world, run_answer):
    run_answer(DAY, service=FakeService({A: Reply(error=service.TOO_LONG)}))
    late = FakeService({A: YES_A}, fail_results="APITimeoutError")
    run_answer(DAY, service=late)
    note = answer.pending_note(database(world), "haiku", DAY)
    assert note["in_part"] == [A]

    late.fail_results = ""
    run_answer(DAY, service=late)
    assert day_answers(world)[A]["reason"] == "read in part"


def test_only_an_answer_refused_as_not_valid_is_marked_as_too_long():
    from extraction import too_long

    def stored(accession, status, reason):
        return {
            "accession": accession,
            "model": "haiku",
            "status": status,
            "reason": reason,
        }

    rows = [
        stored(A, "failed", too_long.REFUSED_BEFORE),
        stored(B, "failed", "the model declined to answer"),
        stored(C, "answered", ""),
    ]

    assert too_long.mark(rows, A, "haiku") == 1
    assert too_long.mark(rows, B, "haiku") == 0
    assert too_long.mark(rows, C, "haiku") == 0
    assert [row["reason"] for row in rows] == [
        too_long.TOO_LONG,
        "the model declined to answer",
        "",
    ]
    # The answer program asks for it again, in part
    assert not answer.is_settled(rows[0])


# A batch counts once in the budget (spec 023)


def log_row(run: str, note: str, tokens_in: int = 1000, cost: float = 0.5) -> dict:
    return dict.fromkeys(RUN_COLUMNS, 0) | {
        "run": f"answer-{run}",
        "filings": "2026-12-21",
        "model": "haiku",
        "tokens_in": tokens_in,
        "tokens_out": 100,
        "cost": cost,
        "note": note,
    }


SENT = log_row("20261222T100000Z", "all answered")
READ_AGAIN = log_row("20261226T100000Z", "picked up batch b1")


def test_a_batch_that_is_read_again_counts_once(tmp_path):
    third = READ_AGAIN | {"run": "answer-20261227T100000Z"}
    assert paid_runs([SENT, READ_AGAIN, third]) == [SENT]
    # Whatever order the store gives the rows in
    assert paid_runs([third, READ_AGAIN, SENT]) == [SENT]

    store = database(tmp_path)
    store.add("answer_runs", [SENT, READ_AGAIN, third])
    assert spent_in_month("2026-12", store) == 0.5


def test_a_batch_that_is_picked_up_for_the_first_time_counts():
    """The run that sent it did not wait for its end, and logged no tokens."""
    waited = log_row("20261222T100000Z", "the answers did not come", 0, 0)
    assert paid_runs([waited, READ_AGAIN]) == [waited, READ_AGAIN]


def test_only_the_same_batch_is_a_repeat():
    for other in (
        READ_AGAIN | {"tokens_in": 1001},
        READ_AGAIN | {"filings": "2026-12-22"},
        READ_AGAIN | {"model": "sonnet"},
        # Asked again and paid again: no batch was picked up
        READ_AGAIN | {"note": "all answered"},
    ):
        assert paid_runs([SENT, other]) == [SENT, other], other


def test_a_batch_read_again_in_the_next_month_counts_in_the_first(tmp_path):
    store = database(tmp_path)
    january = READ_AGAIN | {"run": "answer-20270101T100000Z"}
    store.add("answer_runs", [SENT, january])
    assert spent_in_month("2026-12", store) == 0.5
    assert spent_in_month("2027-01", store) == 0


def test_the_table_of_the_months_counts_the_dollars_of_the_budget():
    lines = report.months_part([SENT, READ_AGAIN], [])
    row = next(line for line in lines if line.startswith("| 2026-12 "))
    assert row.split(" | ")[1] == "2" and row.endswith("0.50 |")
