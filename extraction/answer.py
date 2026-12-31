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
   instructions. A failed answer is asked for again only if it failed for a
   reason that can go away by itself (ASKED_AGAIN below).
3. It reads the cut of each remaining filing from the cache: its own, or
   the Collector's, which stored the cut when it fetched the filing (spec
   008). Only a cut that is in neither is fetched from the SEC. The complete
   submission is deleted at once, as the Collector does.
4. It sends all requests in one batch and waits for the answers. A batch
   whose run stopped before the answers came is picked up by the next run
   for the same model and filings, and not sent again: the batch is noted
   in the table pending_batches until its answers are stored. If the
   service does not take the batch, each of its filings fails with the
   reason, and the next run asks again.
5. It checks each answer. For a filing day, it then asks the model whether
   the quote names a person (extraction/names.py). A quote that does is not
   stored. If that check gets no answer, the filing fails and is asked again.
6. It stores the answers and adds one row to the run log. The answers for a
   filing day go into the table answers, those for the measurement set into
   its file (spec 014).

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
from collector.files import CACHE_FOLDER as COLLECTOR_CACHE_FOLDER
from collector.files import cached_cut, filings_of_day, store_cut
from database.store import StoreError, holding_lock, open_store
from extraction.files import (
    ANSWER_COLUMNS,
    DATA_FOLDER,
    INSTRUCTIONS_PATH,
    MODELS,
    PICKED_UP,
    answer_cost,
    answers_path,
    checksum,
    read_rows,
    sec_client,
    write_rows,
)
from extraction.names import NameCheck, NameService
from extraction.service import (
    TOO_LONG,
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

# The failed answers that a later run asks for again, by how their reason
# starts (decided by Q on 2026-12-12). Each failed for a reason that can go
# away by itself: nothing reached the model, no answer came back, or the
# service was busy. Every other failed answer stays as it is: the model
# refused, cut its answer off or broke the fixed form, or the request was not
# valid, as for a filing that is too long for the model. Asked again, it
# would cost the same and end the same.
ASKED_AGAIN = (
    "the batch was not sent:",
    "no result for this request",
    "filing not fetched:",
    "the check for names got no answer:",
    "the request was canceled",
    "the request was expired",
    "error from the service: overloaded_error",
    "error from the service: api_error",
    "error from the service: rate_limit_error",
    # Asked again in part, see READ_IN_PART below (spec 009)
    TOO_LONG,
    # A reason from before spec 006. Since then such an answer keeps its
    # label, so asked again it ends otherwise.
    "the quote has more than 30 words",
)


def is_settled(row: dict) -> bool:
    """True if a stored answer is not asked for again: answered, or failed for good."""
    if row["status"] == "answered":
        return True
    return not row["reason"].startswith(ASKED_AGAIN)


# The filings


def measurement_set(set_path: Path = SET_PATH) -> list[dict]:
    """The labelled set without the five examples of the rule."""
    return [
        {"accession": row["accession"], "cik": row["cik"]}
        for row in read_rows(set_path)
        if row["accession"] not in EXAMPLES
    ]


def day_filings(day: str, store) -> list[dict]:
    """The filings of a day that the Collector stored as fetched."""
    return sorted(
        (
            {"accession": row["accession"], "cik": row["cik"], "form": row["form"]}
            for row in filings_of_day(day, store)
            if row["status"] == "fetched"
        ),
        key=lambda filing: filing["accession"],
    )


def trial_filings(
    client: SecClient, day_rows: list[dict], collector_cache: Path | None = None
) -> list[dict]:
    """The first three filings with an AI word in the cut, and the first two without."""
    with_word, without_word = [], []
    for filing in day_rows:
        docs, reason = cut_of(client, filing, collector_cache)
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


# A filing that is too long for the model (spec 009, "Other decisions")

# How many characters of such a filing the model reads
MAX_PART_CHARACTERS = 800_000
# What the reason of an answer says when only the beginning was read
READ_IN_PART = "read in part"


def part_of(docs: list[Document]) -> list[Document]:
    """The beginning of a cut: its documents in their order, 800,000 characters in
    all.

    The main document comes first in a cut, then the press releases. The
    document that crosses the limit is cut off there, and the ones after it
    are left out.
    """
    part, left = [], MAX_PART_CHARACTERS
    for doc in docs:
        if left <= 0:
            break
        part.append(
            Document(type=doc.type, file_name=doc.file_name, text=doc.text[:left])
        )
        left -= len(doc.text)
    return part


def marked_in_part(row: dict) -> dict:
    """The row of a filing that was asked for in part, with a reason that says so.

    An answer keeps its label and gets the reason "read in part". An answer
    that failed for a reason that can go away is asked for in part again. Any
    other failure stays, also when even the part was too long.
    """
    if row["status"] == "answered":
        return {**row, "reason": READ_IN_PART}
    if row["reason"] != TOO_LONG and not is_settled(row):
        return {**row, "reason": TOO_LONG}
    return {**row, "reason": f"{READ_IN_PART}, and failed: {row['reason']}"}


# The cut of a filing, kept in a cache while the package runs


def cut_in_a_cache(
    accession: str, cache_folders: tuple[Path | None, ...]
) -> list[Document] | None:
    """The cut from the first of these caches that holds it."""
    for folder in cache_folders:
        if folder is None:
            continue
        docs = cached_cut(folder, accession)
        if docs is not None:
            return docs
    return None


def cut_of(
    client: SecClient, filing: dict, collector_cache: Path | None = None
) -> tuple[list[Document], str]:
    """The cut of a filing from a cache, or else from the SEC. No reason: it worked.

    The caches are the client's own and the Collector's.
    """
    accession = filing["accession"]
    docs = cut_in_a_cache(accession, (client.cache_folder, collector_cache))
    if docs is not None:
        return docs, ""

    address = submission_address(filing["cik"], accession)
    response = client.fetch(address)
    if response.status != 200:
        status = "no answer" if response.status is None else f"status {response.status}"
        return [], f"filing not fetched: {status}"
    docs, reason, _ = check_submission(
        accession,
        response.body.decode("utf-8", errors="replace"),
        filing.get("form", "8-K"),
    )
    # The complete submission holds every exhibit and picture, often megabytes.
    path_in_cache(address, client.cache_folder).unlink(missing_ok=True)
    if reason:
        return [], reason

    store_cut(client.cache_folder, accession, docs)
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


def names_a_quote(reply: Reply) -> bool:
    """True if the reply holds a "yes" or a "borderline", so its cut is needed."""
    try:
        answer = json.loads(reply.text)
    except json.JSONDecodeError:
        return False
    return isinstance(answer, dict) and answer.get("label") in ("yes", "borderline")


def checked_for_names(row: dict, name_check) -> dict:
    """The row after the check for names (spec 008). A row without a quote stays.

    A quote that does not pass is not stored: the answer keeps its label and
    its document. If the check got no answer, the whole answer fails, so the
    next run asks again and no quote is lost or stored unchecked.
    """
    if name_check is None or not row["quote"]:
        return row
    try:
        passes = name_check.passes(row["accession"], row["quote"])
    except ServiceFailed as problem:
        return {
            **row,
            "status": "failed",
            "reason": f"the check for names got no answer: {problem}",
            "label": "",
            "quote": "",
            "document": "",
            "quote_check": "",
        }
    if passes:
        return row
    return {**row, "quote": "", "quote_check": "names a person"}


# A batch that was sent, noted until its answers are stored. The note is in
# the table pending_batches: a machine at GitHub is gone after the run, and
# its cache with it (spec 008, spec 014).


def pending_note(store, model: str, filings: str) -> dict | None:
    """The note of the batch that waits for this model and these filings, if any."""
    for row in store.rows("pending_batches"):
        if (row["model"], row["filings"]) == (model, filings):
            return json.loads(row["note"])
    return None


def note_pending(store, model: str, filings: str, note: dict | None) -> None:
    """Notes a batch that waits, or with None takes its note away."""
    rows = [
        row
        for row in store.rows("pending_batches")
        if (row["model"], row["filings"]) != (model, filings)
    ]
    if note is not None:
        rows.append({"model": model, "filings": filings, "note": note})
    store.replace({"pending_batches": rows})


# A run


def answer_run(
    model: str,
    filings: str,
    client: SecClient,
    service: BatchService,
    store,
    data_folder: Path = DATA_FOLDER,
    set_path: Path = SET_PATH,
    instructions_path: Path = INSTRUCTIONS_PATH,
    collector_cache: Path | None = COLLECTOR_CACHE_FOLDER,
    name_check=None,
    read_notes: dict | None = None,
) -> dict:
    """Answers the filings named by `filings`. Returns the row it added to the run log.

    With a `name_check`, every quote is checked for names before it is stored.
    Into `read_notes` goes the note of a batch whose answers this run read,
    by its model and filings. The daily run puts such a note back when it has to take the
    answers back, so the batch is read again and not paid for again. If two
    batches of one day are read, the note of the first one is kept: the
    first batch holds the filings of the day, the second the few that came later.
    """
    instructions = Path(instructions_path).read_text()
    instructions_checksum = checksum(instructions)
    cache = client.cache_folder
    is_a_day = filings not in ("measurement-set", "trial")
    path = answers_path(filings, data_folder, cache)
    stored = store.rows("answers") if is_a_day else read_rows(path)

    if filings == "measurement-set":
        listed = measurement_set(set_path)
    elif filings == "trial":
        listed = trial_filings(client, day_filings(TRIAL_DAY, store), collector_cache)
    else:
        listed = day_filings(filings, store)

    settled_before = {
        row["accession"]
        for row in stored
        if row["model"] == model
        and row["instructions"] == instructions_checksum
        and is_settled(row)
    }
    to_answer = [f for f in listed if f["accession"] not in settled_before]
    # The service refused these as too long. They are asked for in part
    too_long_before = {
        row["accession"]
        for row in stored
        if row["model"] == model
        and row["instructions"] == instructions_checksum
        and row["reason"] == TOO_LONG
    }

    new_rows = []
    sent = pending_note(store, model, filings)
    if sent is not None:
        if sent["instructions"] != instructions_checksum:
            raise ValueError(
                f"the batch that waits for {model} {filings} was sent with "
                "other instructions"
            )
        batch_id, sent_accessions = sent["batch"], sent["accessions"]
        in_part = set(sent.get("in_part", []))
        note = f"{PICKED_UP} {batch_id}"
    else:
        requests = {}
        in_part = set()
        for filing in to_answer:
            accession = filing["accession"]
            try:
                docs, reason = cut_of(client, filing, collector_cache)
            except RunEnded as stop:
                docs, reason = [], f"filing not fetched: {stop}"
            if reason:
                new_rows.append(
                    failed_without_request(
                        accession, model, instructions_checksum, reason
                    )
                )
                continue
            if accession in too_long_before:
                docs = part_of(docs)
                in_part.add(accession)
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
                sent = {
                    "batch": batch_id,
                    "instructions": instructions_checksum,
                    "accessions": sent_accessions,
                    "in_part": sorted(in_part),
                }
                note_pending(store, model, filings, sent)

    replies = {}
    answers_came = False
    if batch_id:
        try:
            replies = service.results(batch_id)
        except ServiceFailed as problem:
            # The batch was sent and is paid for. Its note stays in the
            # table, so the next run picks it up and does not send it again.
            note = (
                f"the answers of batch {batch_id} did not come: {problem}. "
                "The next run picks the batch up"
            )
            sent_accessions = []
        else:
            answers_came = True
    by_accession = {filing["accession"]: filing for filing in listed}
    for accession in sent_accessions:
        reply = replies.get(accession, Reply(error="no result for this request"))
        docs = cut_in_a_cache(accession, (cache, collector_cache))
        if docs is None and names_a_quote(reply) and accession in by_accession:
            # The batch comes from an earlier run whose cache is gone. The
            # quote can only be checked against the cut, so it is fetched again.
            try:
                docs, _ = cut_of(client, by_accession[accession], collector_cache)
            except RunEnded:
                docs = None
        row = answer_row(accession, model, instructions_checksum, reply, docs or [])
        row = checked_for_names(row, name_check)
        new_rows.append(marked_in_part(row) if accession in in_part else row)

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
    if is_a_day:
        if new_rows:
            store.replace({"answers": all_rows})
    elif new_rows or not path.exists():
        write_rows(all_rows, path, ANSWER_COLUMNS)
    if answers_came:
        # Only now, with the answers stored, the note of the batch goes
        if read_notes is not None:
            read_notes.setdefault(
                (model, filings), {"model": model, "filings": filings, "note": sent}
            )
        note_pending(store, model, filings, None)

    answered = sum(row["status"] == "answered" for row in new_rows)
    failed = sum(row["status"] == "failed" for row in new_rows)
    if not note:
        if not listed:
            note = "no filings to answer"
        elif not new_rows:
            note = "every filing has an answer, nothing to ask"
        elif any(not is_settled(row) for row in new_rows):
            note = "the next run asks for the failed ones again"
        elif failed:
            note = "the failed ones are not asked for again"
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
    store.add("answer_runs", [row])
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

    try:
        store = open_store()
        with holding_lock(store, "answer"):
            client = sec_client("answer", contact_string, store)
            # The quotes of a filing day go to the page, so they are checked for names
            is_a_day = filings not in ("trial", "measurement-set")
            name_check = (
                NameCheck(NameService(), client.run, store) if is_a_day else None
            )
            run = answer_run(
                model, filings, client, BatchService(), store, name_check=name_check
            )
            waiting = pending_note(store, model, filings) is not None
    except StoreError as problem:
        print(problem, file=sys.stderr)
        return 1
    print(
        f"Run {run['run']}: {model}, {filings}, {run['listed']} listed, "
        f"{run['answered']} answered, {run['failed']} failed, "
        f"{run['sec_requests']} requests to the SEC, {run['tokens_in']} tokens in, "
        f"{run['tokens_out']} tokens out, {run['cost']} dollars. {run['note']}"
    )
    return 0 if run["listed"] and not run["failed"] and not waiting else 1


if __name__ == "__main__":
    sys.exit(main())
