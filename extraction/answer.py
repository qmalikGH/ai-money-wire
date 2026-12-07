"""Ask a model for the label of each filing, check the answers, and store them (spec 004).

Usage:
    python -m extraction.answer haiku trial
    python -m extraction.answer haiku measurement-set
    python -m extraction.answer haiku 2026-12-01

The first word names the model: haiku, sonnet or opus. The second names the filings:

- trial: 5 filings of 2026-12-01, the first three by accession number whose
  cut holds an AI word of package 002 and the first two without one. Its
  answers stay in extraction/cache, because spec 004 does not keep them.
- measurement-set: the labelled set of package 002 without the five
  examples of the rule, whose labels the instructions give. 332 filings.
- a filing day: every filing of that day that the Collector stored as fetched.

What a run does:

1. It reads the instructions and their checksum.
2. It leaves out every filing that has an answer from this model with these
   instructions. A failed answer is asked for again.
3. It fetches the cut of each remaining filing from the SEC, or reads it from
   extraction/cache/cuts. The complete submission is deleted at once, as the
   Collector does. The cut stays in the cache until the package is done.
4. It sends all requests in one batch and waits for the answers. A batch
   whose run stopped before the answers came is picked up by the next run
   for the same model and filings, and not sent again. If the service does
   not take the batch, each of its filings fails with the reason, and the
   next run asks again.
5. It checks each answer, stores it, and adds one row to the run log.

An answer is checked like this. A refusal, an answer cut off at the token
limit, an error, or an answer not in the fixed form fails. So does a "yes"
or "borderline" without a quote, or with a quote from a document that is not
in the cut. A quote that does not stand word for word in its document is
stored as "not found". A quote of more than 30 words is not stored: the
answer keeps its label and its document, its quote check says "too long",
and no later run asks for it again (spec 006). For "no", no quote is stored.
"""

import json
import sys
from datetime import date
from pathlib import Path

from collector.collect import check_submission
from collector.files import DATA_FOLDER as COLLECTOR_DATA_FOLDER
from collector.files import month_path
from extraction.files import (
    ANSWER_COLUMNS,
    DATA_FOLDER,
    INSTRUCTIONS_PATH,
    MODELS,
    RUN_COLUMNS,
    RUN_LOG_NAME,
    answer_cost,
    answers_path,
    append_row,
    checksum,
    read_rows,
    sec_client,
    write_rows,
)
from extraction.service import (
    BatchService,
    KeyMissing,
    Reply,
    ServiceFailed,
    check_key,
    filing_text,
    request_params,
)
from labelled_set.fetch import holds_ai_word
from labelled_set.files import SET_PATH
from labelled_set.quotes import MAX_QUOTE_WORDS
from source_check.filings import submission_address
from source_check.quotes import quote_is_in
from source_check.sec_client import (
    ContactStringMissing,
    RunEnded,
    SecClient,
    path_in_cache,
    read_contact_string,
)
from source_check.text import Document

LABELS = ("yes", "borderline", "no")

# The five examples of docs/ai-deal-rule.md. The instructions give their
# labels, so they are left out of the measurement (spec 004).
EXAMPLES = {
    "0001683168-26-009032": "Nocera",
    "0001213900-26-122707": "Valor Energy",
    "0001104659-26-131673": "GridAI Power",
    "0001493152-26-053364": "Aether Holdings",
    "0001193125-26-478564": "Tempus AI",
}

TRIAL_DAY = "2026-12-01"
TRIAL_WITH_AI_WORD = 3
TRIAL_WITHOUT_AI_WORD = 2


# The filings


def measurement_set(set_path: Path = SET_PATH) -> list[dict]:
    """The labelled set without the five examples of the rule."""
    return [
        {"accession": row["accession"], "cik": row["cik"]}
        for row in read_rows(set_path)
        if row["accession"] not in EXAMPLES
    ]


def day_filings(day: str, collector_folder: Path = COLLECTOR_DATA_FOLDER) -> list[dict]:
    """The filings of a day that the Collector stored as fetched."""
    rows = read_rows(month_path(day, collector_folder))
    return sorted(
        (
            {"accession": row["accession"], "cik": row["cik"]}
            for row in rows
            if row["day"] == day and row["status"] == "fetched"
        ),
        key=lambda filing: filing["accession"],
    )


def trial_filings(client: SecClient, day_rows: list[dict]) -> list[dict]:
    """The first three filings with an AI word in the cut, and the first two without."""
    with_word, without_word = [], []
    for filing in day_rows:
        docs, reason = cut_of(client, filing)
        if reason:
            continue
        if holds_ai_word("\n".join(d.text for d in docs)):
            if len(with_word) < TRIAL_WITH_AI_WORD:
                with_word.append(filing)
        elif len(without_word) < TRIAL_WITHOUT_AI_WORD:
            without_word.append(filing)
        if len(with_word) == TRIAL_WITH_AI_WORD and (
            len(without_word) == TRIAL_WITHOUT_AI_WORD
        ):
            break
    return with_word + without_word


# The cut of a filing, kept in the cache while the package runs


def cut_path(cache_folder: Path, accession: str) -> Path:
    return Path(cache_folder) / "cuts" / f"{accession}.json"


def cached_cut(cache_folder: Path, accession: str) -> list[Document] | None:
    path = cut_path(cache_folder, accession)
    if not path.exists():
        return None
    return [Document(**doc) for doc in json.loads(path.read_text())]


def cut_of(client: SecClient, filing: dict) -> tuple[list[Document], str]:
    """The cut of a filing from the cache, or else from the SEC. No reason: it worked."""
    accession = filing["accession"]
    docs = cached_cut(client.cache_folder, accession)
    if docs is not None:
        return docs, ""

    address = submission_address(filing["cik"], accession)
    response = client.fetch(address)
    if response.status != 200:
        status = "no answer" if response.status is None else f"status {response.status}"
        return [], f"filing not fetched: {status}"
    docs, reason = check_submission(
        accession, response.body.decode("utf-8", errors="replace")
    )
    # The complete submission holds every exhibit and picture, often megabytes.
    path_in_cache(address, client.cache_folder).unlink(missing_ok=True)
    if reason:
        return [], reason

    path = cut_path(client.cache_folder, accession)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([doc.__dict__ for doc in docs]))
    return docs, ""


# One answer


def read_answer(text: str, docs: list[Document]) -> tuple[dict, str]:
    """The label, quote, document and quote check of an answer, or what is wrong with it."""
    try:
        answer = json.loads(text)
    except json.JSONDecodeError:
        return {}, "the answer is not in the fixed form"
    if not isinstance(answer, dict) or answer.get("label") not in LABELS:
        return {}, "the answer is not in the fixed form"

    label = answer["label"]
    if label == "no":
        return {"label": "no", "quote": "", "document": "", "quote_check": ""}, ""

    quote = str(answer.get("quote", "")).strip()
    document = str(answer.get("document", "")).strip()
    if not quote:
        return {}, f'no quote for a "{label}"'
    in_document = [doc for doc in docs if doc.file_name == document]
    if not in_document:
        return {}, "the quote names no document of the cut"
    if len(quote.split()) > MAX_QUOTE_WORDS:
        # Decided in spec 006: the label is kept, the quote is not stored
        return {
            "label": label,
            "quote": "",
            "document": document,
            "quote_check": "too long",
        }, ""
    found = quote_is_in(quote, in_document)
    return {
        "label": label,
        "quote": quote,
        "document": document,
        "quote_check": "found" if found else "not found",
    }, ""


def answer_row(
    accession: str, model: str, instructions: str, reply: Reply, docs: list[Document]
) -> dict:
    """The stored row for one filing: answered, or failed with the reason."""
    row = {
        "accession": accession,
        "model": model,
        "instructions": instructions,
        "status": "failed",
        "reason": "",
        "label": "",
        "quote": "",
        "document": "",
        "quote_check": "",
        "tokens_in": reply.tokens_in,
        "tokens_out": reply.tokens_out,
    }
    if reply.error:
        row["reason"] = reply.error
    elif reply.stop_reason == "refusal":
        row["reason"] = "the model refused"
    elif reply.stop_reason == "max_tokens":
        row["reason"] = "the answer was cut off at the token limit"
    else:
        answer, problem = read_answer(reply.text, docs)
        if problem:
            row["reason"] = problem
        else:
            row.update(answer, status="answered")
    return row


def failed_without_request(accession: str, model: str, instructions: str, reason: str):
    return answer_row(accession, model, instructions, Reply(error=reason), [])


# A batch that was sent, kept until its answers are stored


def pending_path(cache_folder: Path, model: str, filings: str) -> Path:
    return Path(cache_folder) / f"pending-{model}-{filings}.json"


# A run


def answer_run(
    model: str,
    filings: str,
    client: SecClient,
    service: BatchService,
    data_folder: Path = DATA_FOLDER,
    collector_folder: Path = COLLECTOR_DATA_FOLDER,
    set_path: Path = SET_PATH,
    instructions_path: Path = INSTRUCTIONS_PATH,
) -> dict:
    """Answers the filings named by `filings`. Returns the row it added to the run log."""
    instructions = Path(instructions_path).read_text()
    instructions_checksum = checksum(instructions)
    cache = client.cache_folder
    path = answers_path(filings, data_folder, cache)
    stored = read_rows(path)

    if filings == "measurement-set":
        listed = measurement_set(set_path)
    elif filings == "trial":
        listed = trial_filings(client, day_filings(TRIAL_DAY, collector_folder))
    else:
        listed = day_filings(filings, collector_folder)

    answered_before = {
        row["accession"]
        for row in stored
        if row["model"] == model
        and row["instructions"] == instructions_checksum
        and row["status"] == "answered"
    }
    to_answer = [f for f in listed if f["accession"] not in answered_before]

    new_rows = []
    pending = pending_path(cache, model, filings)
    if pending.exists():
        sent = json.loads(pending.read_text())
        if sent["instructions"] != instructions_checksum:
            raise ValueError(f"{pending} was sent with other instructions")
        batch_id, sent_accessions = sent["batch"], sent["accessions"]
        note = f"picked up batch {batch_id}"
    else:
        requests = {}
        for filing in to_answer:
            accession = filing["accession"]
            try:
                docs, reason = cut_of(client, filing)
            except RunEnded as stop:
                docs, reason = [], f"filing not fetched: {stop}"
            if reason:
                new_rows.append(
                    failed_without_request(
                        accession, model, instructions_checksum, reason
                    )
                )
                continue
            requests[accession] = request_params(
                MODELS[model][0], instructions, filing_text(accession, docs)
            )
        batch_id, sent_accessions = "", list(requests)
        note = ""
        if requests:
            try:
                batch_id = service.create(requests)
            except ServiceFailed as problem:
                # Nothing was sent, so nothing is paid. The next run asks again.
                note = f"the batch was not sent: {problem}"
                new_rows += [
                    failed_without_request(a, model, instructions_checksum, note)
                    for a in requests
                ]
                sent_accessions = []
            else:
                pending.parent.mkdir(parents=True, exist_ok=True)
                pending.write_text(
                    json.dumps(
                        {
                            "batch": batch_id,
                            "instructions": instructions_checksum,
                            "accessions": sent_accessions,
                        }
                    )
                )

    replies = {}
    if batch_id:
        try:
            replies = service.results(batch_id)
        except ServiceFailed as problem:
            # The batch was sent and is paid for. Its file stays in the cache,
            # so the next run picks it up and does not send it again.
            note = (
                f"the answers of batch {batch_id} did not come: {problem}. "
                "The next run picks the batch up"
            )
            sent_accessions = []
        else:
            pending.unlink()
    for accession in sent_accessions:
        reply = replies.get(accession, Reply(error="no result for this request"))
        docs = cached_cut(cache, accession) or []
        new_rows.append(
            answer_row(accession, model, instructions_checksum, reply, docs)
        )

    replaced = {(row["accession"], model, instructions_checksum) for row in new_rows}
    kept = [
        row
        for row in stored
        if (row["accession"], row["model"], row["instructions"]) not in replaced
    ]
    all_rows = sorted(
        kept + new_rows,
        key=lambda row: (row["accession"], row["model"], row["instructions"]),
    )
    if new_rows or not path.exists():
        write_rows(all_rows, path, ANSWER_COLUMNS)

    answered = sum(row["status"] == "answered" for row in new_rows)
    failed = sum(row["status"] == "failed" for row in new_rows)
    if not note:
        if not listed:
            note = "no filings to answer"
        elif not new_rows:
            note = "every filing has an answer, nothing to ask"
        elif failed:
            note = "the next run asks for the failed ones again"
        else:
            note = "all answered"
    row = {
        "run": client.run,
        "filings": filings,
        "model": model,
        "listed": len(listed),
        "answered": answered,
        "failed": failed,
        "sec_requests": client.requests_sent,
        "tokens_in": sum(int(r["tokens_in"]) for r in new_rows),
        "tokens_out": sum(int(r["tokens_out"]) for r in new_rows),
        "cost": round(
            sum(
                answer_cost(model, int(r["tokens_in"]), int(r["tokens_out"]))
                for r in new_rows
            ),
            4,
        ),
        "note": note,
    }
    append_row(row, Path(data_folder) / RUN_LOG_NAME, RUN_COLUMNS)
    return row


def check_filings(filings: str) -> None:
    if filings in ("trial", "measurement-set"):
        return
    try:
        date.fromisoformat(filings)
    except ValueError:
        raise ValueError(
            f"{filings!r} is not trial, measurement-set or a day YYYY-MM-DD"
        ) from None


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2 or args[0] not in MODELS:
        print(
            "Usage: python -m extraction.answer haiku|sonnet|opus "
            "trial|measurement-set|YYYY-MM-DD",
            file=sys.stderr,
        )
        return 2
    model, filings = args
    try:
        check_filings(filings)
        check_key()
        contact_string = read_contact_string()
    except (ValueError, KeyMissing, ContactStringMissing) as problem:
        print(problem, file=sys.stderr)
        return 2

    client = sec_client("answer", contact_string)
    run = answer_run(model, filings, client, BatchService())
    print(
        f"Run {run['run']}: {model}, {filings}, {run['listed']} listed, "
        f"{run['answered']} answered, {run['failed']} failed, "
        f"{run['sec_requests']} requests to the SEC, {run['tokens_in']} tokens in, "
        f"{run['tokens_out']} tokens out, {run['cost']} dollars. {run['note']}"
    )
    waiting = pending_path(client.cache_folder, model, filings).exists()
    return 0 if run["listed"] and not run["failed"] and not waiting else 1


if __name__ == "__main__":
    sys.exit(main())
