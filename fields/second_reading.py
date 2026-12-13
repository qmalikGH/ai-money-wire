"""Read a second time the filings that the first request answered "no" (spec 009, T15).

Usage:
    python -m fields.second_reading list
    python -m fields.second_reading estimate
    python -m fields.second_reading ask

A filing without an AI word can hardly be a "yes" under the rule: condition 3
asks that the text itself says AI. So a missed deal is looked for among the
answers "no" whose text holds one of the AI words of package 002.

"list" takes every filing of 2026-12-01 to 2026-12-11 that Claude Haiku 5.5
answered "no", fetches its cut from the SEC, and writes to
fields/data/second-reading-list.csv whether the cut holds an AI word. It
needs the contact string. A filing it has listed is not fetched again.

"estimate" counts, for Claude Opus 5.5 and Claude Sonnet 5.5, the tokens of
the requests for the filings with an AI word, and writes what the second
reading would cost to fields/data/second-reading-estimate.csv. Counting
tokens costs nothing. It needs the key.

"ask" sends these filings in one batch, with the instructions of the first
request, to Claude Opus 5.5. If the estimate for it is above 8 dollars,
Claude Sonnet 5.5 reads. If that is above 8 dollars too, nothing is sent and
Q decides. The answers go to fields/data/second-reading.csv. It needs the
key, and the cuts that "list" left in fields/cache.

The answers "no" and their filings, the request log and the run log are in
the database, so every form needs SUPABASE_URL (spec 014).
"""

import json
import sys
from pathlib import Path

import anthropic

from collector.files import cached_cut, read_rows, write_rows
from database.store import StoreError, holding_lock, open_store
from extraction.answer import answer_row, cut_of
from extraction.files import ANSWER_COLUMNS as LABEL_COLUMNS
from extraction.files import INSTRUCTIONS_PATH as LABEL_INSTRUCTIONS_PATH
from extraction.files import MODELS, answer_cost, checksum, read_prices
from extraction.service import (
    BatchService,
    KeyMissing,
    Reply,
    ServiceFailed,
    check_key,
    filing_text,
    request_params,
)
from fields.files import CACHE_FOLDER, DATA_FOLDER, sec_client
from fields.sets import FIRST_DAY, LAST_DAY, MEASURED_FORMS
from labelled_set.fetch import holds_ai_word
from source_check.sec_client import (
    ContactStringMissing,
    RunEnded,
    SecClient,
    read_contact_string,
)

LIST_NAME = "second-reading-list.csv"
ESTIMATE_NAME = "second-reading-estimate.csv"
ANSWERS_NAME = "second-reading.csv"
PENDING_NAME = "pending-second-reading.json"
# The labels Q gives to the filings where the second reading says "yes"
LABELS_NAME = "second-reading-labels.csv"
LABELS_COLUMNS = ["accession", "label"]

# The model whose answers "no" are read a second time
FIRST_MODEL = "haiku"
# The models that can read a second time, the stronger one first (T15)
READERS = ("opus", "sonnet")
# T15: above this estimate in dollars, the next model reads
AT_MOST_DOLLARS = 8.0
# The estimate assumes this many tokens out for each answer. Claude Haiku 5.5
# gave 34 on average. A stronger model thinks more before it answers.
ASSUMED_TOKENS_OUT = 500

LIST_COLUMNS = [
    "accession",
    "day",
    "cik",
    # "yes" or "no". "not fetched" if the SEC gave no cut
    "ai_word",
    # The tokens of the first request, as the service reported them
    "tokens_in_first",
]
ESTIMATE_COLUMNS = ["model", "filings", "tokens_in", "tokens_out_assumed", "dollars"]


def answers_no(
    answers: list[dict], filings: list[dict], label_instructions: str
) -> list[dict]:
    """The filings of the days of the reference that the first request answered "no"."""
    by_accession = {filing["accession"]: filing for filing in filings}
    rows = []
    for answer in answers:
        filing = by_accession.get(answer["accession"])
        is_no = (
            answer["model"] == FIRST_MODEL
            and answer["instructions"] == label_instructions
            and answer["status"] == "answered"
            and answer["label"] == "no"
        )
        if (
            filing
            and is_no
            and FIRST_DAY <= filing["day"] <= LAST_DAY
            and filing.get("form", "8-K") in MEASURED_FORMS
        ):
            rows.append({**filing, "tokens_in_first": answer["tokens_in"]})
    return sorted(rows, key=lambda row: row["accession"])


def list_run(
    client: SecClient,
    store,
    data_folder: Path = DATA_FOLDER,
    label_instructions_path: Path = LABEL_INSTRUCTIONS_PATH,
) -> list[dict]:
    """Fetches the cut of each "no" and notes whether it holds an AI word."""
    label_instructions = checksum(Path(label_instructions_path).read_text())
    listed = answers_no(
        store.rows("answers"), store.rows("filings"), label_instructions
    )
    path = Path(data_folder) / LIST_NAME
    rows = {row["accession"]: row for row in read_rows(path)}
    for filing in listed:
        accession = filing["accession"]
        if rows.get(accession, {}).get("ai_word") in ("yes", "no"):
            continue
        try:
            docs, reason = cut_of(client, filing, None)
        except RunEnded:
            # The SEC refused twice, or the run sent all its requests. The
            # next run goes on from here.
            break
        if reason:
            ai_word = "not fetched"
        else:
            text = " ".join(doc.text for doc in docs)
            ai_word = "yes" if holds_ai_word(text) else "no"
        rows[accession] = {
            "accession": accession,
            "day": filing["day"],
            "cik": filing["cik"],
            "ai_word": ai_word,
            "tokens_in_first": filing["tokens_in_first"],
        }
    result = [rows[key] for key in sorted(rows)]
    write_rows(result, path, LIST_COLUMNS)
    return result


def with_ai_word(data_folder: Path = DATA_FOLDER) -> list[dict]:
    rows = read_rows(Path(data_folder) / LIST_NAME)
    return [row for row in rows if row["ai_word"] == "yes"]


class TokenCounter:
    """Asks the service how many tokens a request has. That costs nothing."""

    def __init__(self, client=None):
        self.client = client or anthropic.Anthropic()

    def count(self, model_id: str, instructions: str, text: str) -> int:
        counted = self.client.messages.count_tokens(
            model=model_id,
            system=instructions,
            messages=[{"role": "user", "content": text}],
        )
        return counted.input_tokens


def estimate_run(
    counter: TokenCounter,
    data_folder: Path = DATA_FOLDER,
    cache_folder: Path = CACHE_FOLDER,
    label_instructions_path: Path = LABEL_INSTRUCTIONS_PATH,
    prices: dict | None = None,
) -> list[dict]:
    """What the second reading would cost with each model, at the prices of a batch."""
    instructions = Path(label_instructions_path).read_text()
    listed = with_ai_word(data_folder)
    prices = prices or read_prices()
    rows = []
    for model in READERS:
        dollars = 0.0
        tokens_in = 0
        for filing in listed:
            docs = cached_cut(cache_folder, filing["accession"])
            text = filing_text(filing["accession"], docs)
            counted = counter.count(MODELS[model][0], instructions, text)
            tokens_in += counted
            dollars += answer_cost(model, counted, ASSUMED_TOKENS_OUT, prices=prices)
        rows.append(
            {
                "model": model,
                "filings": len(listed),
                "tokens_in": tokens_in,
                "tokens_out_assumed": ASSUMED_TOKENS_OUT * len(listed),
                "dollars": round(dollars, 2),
            }
        )
    write_rows(rows, Path(data_folder) / ESTIMATE_NAME, ESTIMATE_COLUMNS)
    return rows


def reader(estimates: list[dict]) -> str:
    """The model that reads under T15: the strongest whose estimate is at most 8 dollars.

    Empty if every estimate is above that: then nothing is sent and Q decides.
    """
    dollars = {row["model"]: float(row["dollars"]) for row in estimates}
    for model in READERS:
        if dollars[model] <= AT_MOST_DOLLARS:
            return model
    return ""


def ask_run(
    service: BatchService,
    run: str,
    store,
    data_folder: Path = DATA_FOLDER,
    cache_folder: Path = CACHE_FOLDER,
    label_instructions_path: Path = LABEL_INSTRUCTIONS_PATH,
) -> dict | None:
    """Sends the second reading and stores its answers. Returns its row of the run log.

    None if no model may read under T15. A filing that has an answer is not
    asked again, and a batch whose answers did not come is picked up.
    """
    model = reader(read_rows(Path(data_folder) / ESTIMATE_NAME))
    if not model:
        return None
    instructions = Path(label_instructions_path).read_text()
    instructions_checksum = checksum(instructions)
    path = Path(data_folder) / ANSWERS_NAME
    stored = read_rows(path)
    have = {row["accession"] for row in stored}
    listed = with_ai_word(data_folder)
    cuts = {
        filing["accession"]: cached_cut(cache_folder, filing["accession"])
        for filing in listed
        if filing["accession"] not in have
    }

    note = ""
    batch_id = ""
    pending = Path(data_folder) / PENDING_NAME
    if pending.exists():
        sent = json.loads(pending.read_text())
        batch_id, model = sent["batch"], sent["model"]
        note = f"picked up batch {batch_id}"
    elif cuts:
        requests = {
            accession: request_params(
                MODELS[model][0], instructions, filing_text(accession, docs)
            )
            for accession, docs in cuts.items()
        }
        try:
            batch_id = service.create(requests)
        except ServiceFailed as problem:
            note = f"the batch was not sent: {problem}"
        else:
            pending.write_text(json.dumps({"batch": batch_id, "model": model}))

    new_rows = []
    if batch_id:
        replies = service.results(batch_id)
        for accession, docs in cuts.items():
            reply = replies.get(accession, Reply(error="no result for this request"))
            new_rows.append(
                answer_row(accession, model, instructions_checksum, reply, docs)
            )
        pending.unlink()
        write_rows(stored + new_rows, path, LABEL_COLUMNS)

    row = {
        "run": run,
        "filings": "second-reading",
        "model": model,
        "listed": len(listed),
        "answered": sum(row["status"] == "answered" for row in new_rows),
        "failed": sum(row["status"] == "failed" for row in new_rows),
        "sec_requests": 0,
        "tokens_in": sum(int(row["tokens_in"]) for row in new_rows),
        "tokens_out": sum(int(row["tokens_out"]) for row in new_rows),
        "cost": round(
            sum(
                answer_cost(model, int(row["tokens_in"]), int(row["tokens_out"]))
                for row in new_rows
            ),
            6,
        ),
        "note": note,
    }
    store.add("field_runs", [row])
    return row


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args not in (["list"], ["estimate"], ["ask"]):
        print(__doc__)
        return 2
    try:
        contact_string = read_contact_string()
        if args != ["list"]:
            check_key()
    except (KeyMissing, ContactStringMissing) as problem:
        print(problem, file=sys.stderr)
        return 2
    try:
        store = open_store()
        with holding_lock(store, "fields.second_reading"):
            return run_of(args, store, contact_string)
    except StoreError as problem:
        print(problem, file=sys.stderr)
        return 1


def run_of(args: list[str], store, contact_string: str) -> int:
    """The form of the program that args name, with the store held."""
    client = sec_client("fields.second_reading", contact_string, store)
    if args == ["list"]:
        rows = list_run(client, store)
        counts = {
            word: sum(row["ai_word"] == word for row in rows) for word in ("yes", "no")
        }
        print(
            f'{len(rows)} answers "no" listed: {counts["yes"]} with an AI word, '
            f"{counts['no']} without, {len(rows) - sum(counts.values())} not fetched. "
            f"{client.requests_sent} requests to the SEC."
        )
        return 0
    if args == ["estimate"]:
        for row in estimate_run(TokenCounter()):
            print(
                f"{row['model']}: {row['filings']} filings, {row['tokens_in']} tokens "
                f"in, about {row['dollars']} dollars"
            )
        return 0
    row = ask_run(BatchService(), client.run, store)
    if row is None:
        print(
            f"Every estimate is above {AT_MOST_DOLLARS:.0f} dollars. Nothing was sent. "
            "Q decides."
        )
        return 1
    print(
        f"second reading, {row['model']}: {row['listed']} listed, {row['answered']} "
        f"answered, {row['failed']} failed, {row['cost']} dollars. {row['note']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
