"""Ask a model for the fields of a filing, check each quote, and store them (spec 009).

Usage:
    python -m fields.answer haiku instructions
    python -m fields.answer haiku test
    python -m fields.answer page

The first two forms are for the measurement. The first word names the model:
haiku, sonnet or opus. The second names the filings of fields/data/sets.csv:
the 14 for writing the instructions, or the 71 of the test set. Their
requests go out in one batch, and the answers are stored in
fields/data/answers-sets.csv. No check for names runs here: nothing of these
answers is shown on the page.

"page" asks for the fields of every row of the page that has none: each
filing that the first request labelled "yes" or "borderline". The model is
the one fields.files.MODEL names. Each filing is one request that is
answered at once, so the daily run does not wait for a second batch. The
fields are stored in fields/data/fields-YYYY-MM.csv.

The model gets the label of the filing and its cut: the main document and
the press releases, as in the first request. It answers the five fields and
the mark of docs/fields.md in a fixed form, each field with a quote and the
document the quote is from.

Each field is checked on its own:

- A value that docs/fields.md does not allow is "not in the fixed form".
- A value that needs a quote and has none: "no quote".
- A quote of more than 30 words: "too long".
- A quote that does not stand word for word in the document it names: "not
  found".
- For a row of the page, the model of extraction/names.py is asked whether
  the quote names a person, and whether the name of the other party is the
  name of a person. If so: "names a person".

Only a field whose check says "found", or whose value needs no quote, is
stored. The cells of every other field stay empty, and its check says why.

A filing that the service refuses as too long is asked once more with the
beginning of its cut, as in the first request. Its row says "read in part".
"""

import json
import sys
from pathlib import Path

import anthropic

from collector.files import CACHE_FOLDER as COLLECTOR_CACHE_FOLDER
from collector.files import DATA_FOLDER as COLLECTOR_DATA_FOLDER
from collector.files import append_row, read_rows, write_rows
from extraction.answer import READ_IN_PART, cut_of, part_of
from extraction.files import DATA_FOLDER as EXTRACTION_DATA_FOLDER
from extraction.files import INSTRUCTIONS_PATH as LABEL_INSTRUCTIONS_PATH
from extraction.files import MODELS, RUN_COLUMNS, answer_cost, checksum
from extraction.names import NameCheck, NameService
from extraction.service import (
    TOO_LONG,
    BatchService,
    KeyMissing,
    Reply,
    ServiceFailed,
    check_key,
    failure,
    filing_text,
    request_params,
)
from fields.files import (
    ANSWER_COLUMNS,
    DATA_FOLDER,
    FOR_INSTRUCTIONS,
    FOR_TEST,
    INSTRUCTIONS_PATH,
    MODEL,
    PAGE_RUN,
    PARTY_CHECK_PATH,
    RUN_LOG_NAME,
    SETS_ANSWERS_NAME,
    SETS_PATH,
    fields_path,
    sec_client,
)
from fields.sets import is_row
from fields.values import (
    AMOUNT_STATED,
    AN_INDIVIDUAL,
    FIELDS,
    FURTHER,
    KINDS,
    MAX_QUOTE_WORDS,
    NOT_STATED,
    STATUSES,
    VALUE_COLUMNS,
    WHO_PAYS,
    WITHOUT_QUOTE,
    field_problem,
    value_of,
)
from source_check.quotes import quote_is_in
from source_check.sec_client import (
    ContactStringMissing,
    RunEnded,
    SecClient,
    read_contact_string,
)
from source_check.text import Document

# What the check of a field can say
FOUND = "found"
NOT_FOUND = "not found"
QUOTE_TOO_LONG = "too long"
NO_QUOTE = "no quote"
NAMES_A_PERSON = "names a person"
NOT_IN_THE_FORM = "not in the fixed form"
# A model gave a quote for the field, whatever became of it (T14)
WITH_A_QUOTE = (FOUND, NOT_FOUND, QUOTE_TOO_LONG, NAMES_A_PERSON)

ANSWERED = "answered"
FAILED = "failed"


# The fixed form of an answer


def text_of(choices: tuple[str, ...] | None = None) -> dict:
    return (
        {"type": "string"}
        if choices is None
        else {"type": "string", "enum": [*choices]}
    )


def answer_schema() -> dict:
    """The fixed form: the columns of the reference, without the note."""
    choices = {
        "who_pays": WHO_PAYS,
        "kind": KINDS,
        "amount_stated": AMOUNT_STATED,
        "status": STATUSES,
    }
    properties = {}
    for field in FIELDS:
        for column in VALUE_COLUMNS[field]:
            properties[column] = text_of(choices.get(column))
        properties[f"{field}_quote"] = text_of()
        properties[f"{field}_document"] = text_of()
    properties["further_agreements"] = text_of(FURTHER)
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


ANSWER_SCHEMA = answer_schema()


def request_text(label: str, accession: str, docs: list[Document]) -> str:
    """What the model reads: the label of the first request, then the cut."""
    return f'The label of this filing: "{label}".\n\n{filing_text(accession, docs)}'


def params_of(
    model: str, instructions: str, label: str, accession: str, docs: list[Document]
) -> dict:
    return request_params(
        MODELS[model][0],
        instructions,
        request_text(label, accession, docs),
        schema=ANSWER_SCHEMA,
    )


# One answer


def field_cells(field: str) -> list[str]:
    """The columns of one field: its value, its quote and the quote's document."""
    return [*VALUE_COLUMNS[field], f"{field}_quote", f"{field}_document"]


def field_check(cells: dict, field: str, docs: list[Document]) -> str:
    """What the check says about one field of an answer."""
    if field_problem(cells, field):
        return NOT_IN_THE_FORM
    if value_of(cells, field) in WITHOUT_QUOTE[field]:
        return ""
    quote = cells[f"{field}_quote"]
    if not quote:
        return NO_QUOTE
    if len(quote.split()) > MAX_QUOTE_WORDS:
        return QUOTE_TOO_LONG
    in_document = [doc for doc in docs if doc.file_name == cells[f"{field}_document"]]
    if not in_document or not quote_is_in(quote, in_document):
        return NOT_FOUND
    return FOUND


def checked_field(answer: dict, field: str, docs: list[Document]) -> dict:
    """The cells of one field as they are stored, with the check."""
    cells = {column: str(answer[column]).strip() for column in field_cells(field)}
    check = field_check(cells, field, docs)
    if check not in (FOUND, ""):
        cells = dict.fromkeys(cells, "")
    elif check == "":
        # "not stated", "none" and "unclear" have no quote
        cells[f"{field}_quote"] = ""
        cells[f"{field}_document"] = ""
    return {**cells, f"{field}_check": check}


def read_answer(text: str, docs: list[Document]) -> tuple[dict, str]:
    """The checked cells of an answer, or what is wrong with the whole answer."""
    try:
        answer = json.loads(text)
    except json.JSONDecodeError:
        return {}, "the answer is not in the fixed form"
    if not isinstance(answer, dict) or set(answer) != set(ANSWER_SCHEMA["properties"]):
        return {}, "the answer is not in the fixed form"
    cells = {}
    for field in FIELDS:
        cells.update(checked_field(answer, field, docs))
    further = str(answer["further_agreements"]).strip()
    cells["further_agreements"] = further if further in FURTHER else ""
    return cells, ""


def answer_row(
    accession: str, model: str, instructions: str, reply: Reply, docs: list[Document]
) -> dict:
    """The stored row for one filing: answered, or failed with the reason."""
    row = dict.fromkeys(ANSWER_COLUMNS, "")
    row.update(
        accession=accession,
        model=model,
        instructions=instructions,
        state=FAILED,
        tokens_in=reply.tokens_in,
        tokens_out=reply.tokens_out,
    )
    if reply.error:
        row["reason"] = reply.error
    elif reply.stop_reason == "refusal":
        row["reason"] = "the model refused"
    elif reply.stop_reason == "max_tokens":
        row["reason"] = "the answer was cut off at the token limit"
    else:
        cells, problem = read_answer(reply.text, docs)
        if problem:
            row["reason"] = problem
        else:
            row.update(cells, state=ANSWERED)
    return row


# No person in a field


def party_passage(row: dict) -> str:
    """What the check reads for the name of the other party: the name and its quote."""
    return f"Name: {row['other_party']}\nQuote: {row['other_party_quote']}"


def without_field(row: dict, field: str) -> dict:
    """The row with the cells of one field emptied, because it names a person."""
    emptied = dict.fromkeys(field_cells(field), "")
    return {**row, **emptied, f"{field}_check": NAMES_A_PERSON}


def checked_for_names(row: dict, quote_check, party_check) -> dict:
    """The row after the checks for names (spec 009, "In scope" 3).

    Each quote is read by the check of package 008. The name of the other
    party is read by a check of its own, together with its quote. A field
    that does not pass is not stored. If a check got no answer, the whole
    answer fails, so the next run asks again and nothing is stored unchecked.
    """
    if row["state"] != ANSWERED:
        return row
    accession = row["accession"]
    # The same passage may serve several fields. It is asked about once.
    verdicts = {}
    try:
        for field in FIELDS:
            quote = row[f"{field}_quote"]
            if not quote:
                continue
            if quote not in verdicts:
                verdicts[quote] = quote_check.passes(accession, quote)
            if not verdicts[quote]:
                row = without_field(row, field)
        name = row["other_party"]
        is_a_name = name and name not in (NOT_STATED, AN_INDIVIDUAL)
        if is_a_name and not party_check.passes(accession, party_passage(row)):
            row = without_field(row, "other_party")
    except ServiceFailed as problem:
        failed = dict.fromkeys(ANSWER_COLUMNS, "")
        failed.update(
            accession=accession,
            model=row["model"],
            instructions=row["instructions"],
            state=FAILED,
            reason=f"the check for names got no answer: {problem}",
            tokens_in=row["tokens_in"],
            tokens_out=row["tokens_out"],
        )
        return failed
    return row


# The run log


def log_run(
    run: str,
    filings: str,
    model: str,
    listed: int,
    new_rows: list[dict],
    sec_requests: int,
    batch: bool,
    note: str,
    data_folder: Path,
) -> dict:
    """Adds the row of a run to the run log and returns it."""
    row = {
        "run": run,
        "filings": filings,
        "model": model,
        "listed": listed,
        "answered": sum(row["state"] == ANSWERED for row in new_rows),
        "failed": sum(row["state"] == FAILED for row in new_rows),
        "sec_requests": sec_requests,
        "tokens_in": sum(int(row["tokens_in"]) for row in new_rows),
        "tokens_out": sum(int(row["tokens_out"]) for row in new_rows),
        "cost": round(
            sum(
                answer_cost(model, int(row["tokens_in"]), int(row["tokens_out"]), batch)
                for row in new_rows
            ),
            6,
        ),
        "note": note,
    }
    append_row(row, Path(data_folder) / RUN_LOG_NAME, RUN_COLUMNS)
    return row


def failed_without_request(accession: str, model: str, instructions: str, reason: str):
    return answer_row(accession, model, instructions, Reply(error=reason), [])


def fetched_cut(client: SecClient, filing: dict, collector_cache: Path | None):
    """The cut of a filing, and why there is none."""
    try:
        return cut_of(client, filing, collector_cache)
    except RunEnded as stop:
        return [], f"filing not fetched: {stop}"


# The measurement: the filings of the sets, in one batch


def pending_path(data_folder: Path, model: str, use: str) -> Path:
    return Path(data_folder) / f"pending-{model}-{use}.json"


def sets_run(
    model: str,
    use: str,
    client: SecClient,
    service: BatchService,
    data_folder: Path = DATA_FOLDER,
    sets_path: Path = SETS_PATH,
    instructions_path: Path = INSTRUCTIONS_PATH,
) -> dict:
    """Asks one model for the fields of the filings of one use. Returns its log row.

    A filing that has an answer of this model with these instructions is not
    asked again, whatever the answer was. A batch whose run stopped before
    the answers came is picked up by the next run and not sent again.
    """
    instructions = Path(instructions_path).read_text()
    instructions_checksum = checksum(instructions)
    path = Path(data_folder) / SETS_ANSWERS_NAME
    stored = read_rows(path)
    have = {
        row["accession"]
        for row in stored
        if row["model"] == model and row["instructions"] == instructions_checksum
    }
    listed = [row for row in read_rows(sets_path) if row["use"] == use]
    to_answer = [row for row in listed if row["accession"] not in have]
    requests_before = client.requests_sent

    new_rows = []
    cuts = {}
    for filing in to_answer:
        accession = filing["accession"]
        docs, reason = fetched_cut(client, filing, None)
        if reason:
            new_rows.append(
                failed_without_request(accession, model, instructions_checksum, reason)
            )
        else:
            cuts[accession] = docs

    note = ""
    pending = pending_path(data_folder, model, use)
    if pending.exists():
        sent = json.loads(pending.read_text())
        if sent["instructions"] != instructions_checksum:
            raise ValueError(f"{pending} was sent with other instructions")
        batch_id = sent["batch"]
        note = f"picked up batch {batch_id}"
    elif cuts:
        labels = {row["accession"]: row["label"] for row in to_answer}
        requests = {
            accession: params_of(
                model, instructions, labels[accession], accession, docs
            )
            for accession, docs in cuts.items()
        }
        try:
            batch_id = service.create(requests)
        except ServiceFailed as problem:
            batch_id = ""
            note = f"the batch was not sent: {problem}"
        else:
            pending.parent.mkdir(parents=True, exist_ok=True)
            pending.write_text(
                json.dumps({"batch": batch_id, "instructions": instructions_checksum})
            )
    else:
        batch_id = ""

    if batch_id:
        # If the service gives no answers yet, the note of the batch stays
        # and this raises: nothing is stored, and the next run picks it up
        replies = service.results(batch_id)
        for accession, docs in cuts.items():
            reply = replies.get(accession, Reply(error="no result for this request"))
            new_rows.append(
                answer_row(accession, model, instructions_checksum, reply, docs)
            )
        pending.unlink()

    write_rows(stored + new_rows, path, ANSWER_COLUMNS)
    return log_run(
        client.run,
        f"sets-{use}",
        model,
        len(listed),
        new_rows,
        client.requests_sent - requests_before,
        True,
        note,
        data_folder,
    )


# The rows of the page: one request per filing, answered at once


class SingleService:
    """Sends one request to the model and waits for its answer."""

    def __init__(self, client=None):
        self.client = client or anthropic.Anthropic()

    def ask(self, params: dict) -> Reply:
        """The model's reply. Raises ServiceFailed if none came."""
        try:
            message = self.client.messages.create(**params)
        except anthropic.BadRequestError as error:
            if "too long" in str(getattr(error, "message", "")):
                return Reply(error=TOO_LONG)
            raise failure(error) from None
        except anthropic.APIError as error:
            raise failure(error) from None
        text = next((b.text for b in message.content if b.type == "text"), "")
        return Reply(
            stop_reason=message.stop_reason or "",
            text=text,
            tokens_in=message.usage.input_tokens,
            tokens_out=message.usage.output_tokens,
        )


def rows_of_the_page(
    extraction_folder: Path, label_instructions: str
) -> dict[str, list[dict]]:
    """For each month, the answers of the first request that the page can show."""
    months = {}
    for path in sorted(Path(extraction_folder).glob("answers-????-??.csv")):
        month = path.stem.removeprefix("answers-")
        months[month] = [
            row
            for row in read_rows(path)
            if is_row(row) and row["instructions"] == label_instructions
        ]
    return months


def asked_row(
    filing: dict,
    label: str,
    model: str,
    instructions: str,
    instructions_checksum: str,
    docs: list[Document],
    service: SingleService,
) -> dict:
    """Asks for the fields of one filing. A filing that is too long is asked in part."""
    accession = filing["accession"]
    reply = service.ask(params_of(model, instructions, label, accession, docs))
    in_part = reply.error == TOO_LONG
    if in_part:
        part = part_of(docs)
        reply = service.ask(params_of(model, instructions, label, accession, part))
    # The quotes are checked against the whole cut
    row = answer_row(accession, model, instructions_checksum, reply, docs)
    if in_part and row["state"] == ANSWERED:
        row["reason"] = READ_IN_PART
    return row


def page_run(
    client: SecClient,
    service: SingleService,
    quote_check,
    party_check,
    model: str = MODEL,
    data_folder: Path = DATA_FOLDER,
    extraction_folder: Path = EXTRACTION_DATA_FOLDER,
    collector_folder: Path = COLLECTOR_DATA_FOLDER,
    collector_cache: Path | None = COLLECTOR_CACHE_FOLDER,
    instructions_path: Path = INSTRUCTIONS_PATH,
    label_instructions_path: Path = LABEL_INSTRUCTIONS_PATH,
) -> dict | None:
    """Asks for the fields of every row of the page that has none.

    A row has fields when an answer for it is stored. A failed answer is
    asked for again. Returns the row added to the run log, or None if no row
    was without fields: then nothing is sent and nothing is logged.
    If the service gives no answer for a filing, the run stops there: the
    next filing would likely end the same.
    """
    instructions = Path(instructions_path).read_text()
    instructions_checksum = checksum(instructions)
    label_instructions = checksum(Path(label_instructions_path).read_text())
    requests_before = client.requests_sent

    listed = 0
    new_rows = []
    note = ""
    for month, answers in rows_of_the_page(
        extraction_folder, label_instructions
    ).items():
        path = fields_path(month, data_folder)
        stored = read_rows(path)
        have = {row["accession"] for row in stored if row["state"] == ANSWERED}
        to_ask = [row for row in answers if row["accession"] not in have]
        if not to_ask or note:
            continue
        filings = {
            row["accession"]: row
            for row in read_rows(Path(collector_folder) / f"filings-{month}.csv")
        }
        fresh = {}
        for answer in to_ask:
            accession = answer["accession"]
            listed += 1
            docs, reason = fetched_cut(client, filings[accession], collector_cache)
            if reason:
                row = failed_without_request(
                    accession, model, instructions_checksum, reason
                )
            else:
                try:
                    row = asked_row(
                        filings[accession],
                        answer["label"],
                        model,
                        instructions,
                        instructions_checksum,
                        docs,
                        service,
                    )
                except ServiceFailed as problem:
                    note = f"no answer from the service: {problem}"
                    break
                row = checked_for_names(row, quote_check, party_check)
            fresh[accession] = row
        new_rows += fresh.values()
        # A new answer takes the place of a failed one
        kept = [row for row in stored if row["accession"] not in fresh]
        merged = sorted(kept + [*fresh.values()], key=lambda row: row["accession"])
        if fresh:
            write_rows(merged, path, ANSWER_COLUMNS)

    if not listed:
        return None
    return log_run(
        client.run,
        PAGE_RUN,
        model,
        listed,
        new_rows,
        client.requests_sent - requests_before,
        False,
        note,
        data_folder,
    )


def name_checks(
    run: str,
    data_folder: Path = DATA_FOLDER,
    service=None,
    party_check_path: Path = PARTY_CHECK_PATH,
):
    """The two checks for names of a run: for a quote, and for the other party's name."""
    service = service or NameService()
    quote_check = NameCheck(service, run, data_folder)
    party_check = NameCheck(
        service, run, data_folder, instructions_path=party_check_path
    )
    return quote_check, party_check


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    uses = (FOR_INSTRUCTIONS, FOR_TEST)
    for_sets = len(argv) == 2 and argv[0] in MODELS and argv[1] in uses
    if not for_sets and argv != ["page"]:
        print(__doc__)
        return 2
    try:
        check_key()
        contact_string = read_contact_string()
    except (KeyMissing, ContactStringMissing) as problem:
        print(problem, file=sys.stderr)
        return 2

    client = sec_client("fields.answer", contact_string)
    if for_sets:
        row = sets_run(argv[0], argv[1], client, BatchService())
    else:
        quote_check, party_check = name_checks(client.run)
        row = page_run(client, SingleService(), quote_check, party_check)
        if row is None:
            print("Every row of the page has its fields. Nothing was sent.")
            return 0
    print(
        f"{row['filings']}, {row['model']}: {row['listed']} listed, "
        f"{row['answered']} answered, {row['failed']} failed, "
        f"{row['sec_requests']} requests to the SEC, {row['cost']} dollars. {row['note']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
