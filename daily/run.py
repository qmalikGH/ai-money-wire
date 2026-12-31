"""The daily run: collect the last filing days, ask the model, check, rebuild (spec 008).

Usage:
    python -m daily.run schedule
    python -m daily.run hand

The word says who started the run. The workflow .github/workflows/daily.yml
passes it on.

The run reads and writes the tables of the database (spec 014). It needs
SUPABASE_URL, and the key of the database where no proxy puts it in.

What a run does:

0. It takes the lock of the database. If another program holds it, the run
   changes nothing and ends as "busy". If the database cannot be reached or
   refuses, the run sends no request to the SEC and none to the model, and
   shows as failed on GitHub.
1. If the run before failed a check or broke off, and the schedule started
   this one, it does nothing and ends as "resting". A run started by hand
   works again.
2. For each batch that an earlier run sent, it reads the answers, with the
   check for names, whatever the month has cost: the batch is paid for. A
   batch that has not ended stays noted, and the next run reads it. After a
   run that was put back, the filings of a batch are no longer stored: the
   Collector fetches them first. While one of them is not fetched, the batch
   waits, because an answer is stored only with its filing (spec 022).
3. It takes the last seven days that are over, the oldest first, and none
   before 2026-12-05. For each day whose batch is not still waiting:
   - If the month has cost its budget, it stops here and ends as "stopped:
     budget".
   - If a filing of the day is not stored as fetched, it runs the Collector
     for the day.
   - If a fetched filing has no answer, or an answer that failed for a reason
     that can go away by itself, it runs the answer program for the day, with
     the check for names. An answer that failed for good is not asked again.
   If the SEC refuses a request, or the service takes no batch, the run
   stops after that day. A day that is complete costs no request and gets no
   row in a log.
4. It asks for the fields of every row of the page that has none (spec 009):
   one request per filing, answered at once, each quote and the name of the
   other party checked for the name of a person. Not if the run stopped
   early, or if the month has cost its budget.
   Then it puts the rows of the page into deals, without the model (spec
   012). A name the table of names does not hold may need the SEC's list of
   companies, one request. If the SEC refused a request in this run, or
   refuses the list, the new rows wait for their deals until the next run.
   Then it fetches the seat of each company with the SEC's number that has
   none yet (spec 015, In scope 8): one request each, at most 20, and none
   after a refusal in this run or while the rows wait for their deals.
   Then it fetches the exchange rates that a deal in another currency needs
   and the table does not hold (spec 025): one file of the European Central
   Bank. Without an answer the run goes on, and the next one asks again.
5. It adds its row to the table daily_runs.
   A run that found nothing new, while the newest filing day it knows is
   more than five days old, ends as "no filing day" (spec 009). It shows as
   failed on GitHub and rests no schedule.
6. It rebuilds the numbers file and the page from the tables, writes the
   copy of the tables into data/, then runs the tests and the check programs.
7. If one of them fails, or if the program meets an error it does not
   handle, it puts the tables it changed and the files it built back as they
   were before the run: the filings, the days listed, the answers, the
   fields, the companies, the deals, the seats and the exchange rates, the
   numbers file and the pages. The logs stay, because the requests were sent and the money was spent.
8. It frees the lock and writes the copy in data/ again, so that the copy
   matches the database after the run.

The run commits nothing. The workflow commits what the run left.

The run prints no quote and no text of a filing, and it does not print what
the tests and the check programs wrote: the log of a run on GitHub is public.
Of a failed test it takes the file and the function, which are names in our own
code, and puts them into its log and its note (spec 022).
"""

import contextlib
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from collector.collect import collect_day, is_complete, listing_address
from collector.files import CACHE_FOLDER as COLLECTOR_CACHE_FOLDER
from collector.files import sec_client as collector_client
from daily.files import (
    BROKE_OFF,
    BUSY,
    BY_HAND,
    BY_SCHEDULE,
    FAILED_CHECK,
    NO_FILING_DAY,
    NOTHING_NEW,
    PASSED,
    PUBLISHED,
    RESTING,
    STOPPED_BUDGET,
    STOPS_THE_SCHEDULE,
    WAITING,
)
from database.export import COPY_FOLDER, export
from database.store import StoreError, open_store
from deals import rates, seats
from deals.files import sec_client as deals_sec_client
from deals.group import ListMissing, fetch_sec_list, update
from extraction import report
from extraction.answer import answer_run, day_filings, is_settled, pending_note
from extraction.files import (
    INSTRUCTIONS_PATH,
    MONTHLY_BUDGET,
    answer_cost,
    checksum,
    spent_in_month,
)
from extraction.files import sec_client as extraction_client
from extraction.names import NameCheck, NameService
from extraction.service import (
    DAILY_WAIT_SECONDS,
    BatchService,
    KeyMissing,
    check_key,
)
from fields.answer import SingleService, name_checks, page_run
from fields.files import INSTRUCTIONS_PATH as FIELDS_INSTRUCTIONS_PATH
from fields.files import PARTY_CHECK_PATH
from fields.files import sec_client as fields_client
from fields.files import spent_in_month as fields_spent_in_month
from page import build as page_build
from source_check.sec_client import (
    PROJECT_FOLDER,
    ContactStringMissing,
    RunEnded,
    SecClient,
    read_contact_string,
)

# Claude Haiku 5.5, the model the measurement of package 004 chose
MODEL = "haiku"
# The first day the daily run handles. The days before it are the sample of
# package 007 and stay as they are.
FIRST_DAY = "2026-12-05"
WINDOW_DAYS = 7
# A run that finds nothing new fails when the newest filing day it knows is
# older than this many days (spec 009, "Other decisions")
MAX_DAYS_WITHOUT_FILING_DAY = 5

# What a run checks after it has rebuilt the numbers file and the page.
# collector.check is not among them: it asks the SEC for the daily index of
# every stored day, one request per day.
CHECKS = [
    ("the tests", ["-m", "pytest", "-q"]),
    ("extraction.check", ["-m", "extraction.check"]),
    ("page.check", ["-m", "page.check"]),
    ("fresh_sample.check", ["-m", "fresh_sample.check"]),
]
# A line of pytest's summary for a test that failed. Only the file and the
# function are taken from it: not the values in square brackets and not the
# message, which can hold text of a filing (spec 022)
FAILED_TEST = re.compile(
    r"^(?:FAILED|ERROR) (tests/[\w/]+\.py(?:::\w+)*)(?=$|\s|\[)", re.MULTILINE
)
SUMMARY_START = "short test summary info"
MAX_NAMED_TESTS = 10
# The tests and the check programs need neither of them
SECRETS = ("ANTHROPIC_API_KEY", "SEC_USER_AGENT")

# The tables a run may change that are not logs. After a failed check they are
# put back as they were before the run. The notes of waiting batches are put
# back on their own (put_back)
DATA_TABLES = (
    "filings",
    "listed_days",
    "answers",
    "fields",
    "companies",
    "deals",
    "deal_filings",
    "company_seats",
    "exchange_rates",
)


@dataclass
class Parts:
    """What a run works with. The tests put stand-ins and temporary folders here."""

    # The database (database/store.py). The tests put a folder of tables here
    store: object
    # Each call gives a new client for the SEC, so each day has a run of its own
    collect_client: Callable[[], SecClient]
    answer_client: Callable[[], SecClient]
    batches: BatchService
    names: NameService
    # For the fields of the rows of the page (spec 009)
    fields_client: Callable[[], SecClient]
    # Answers one request for the fields at once
    single: SingleService
    # Writes the numbers file and the page anew
    rebuild: Callable[[], None]
    # Runs the tests and the check programs. Returns the names of those that failed
    checks: Callable[[], list[str]]
    # For the SEC's list of companies, when a new name needs it (spec 012)
    deals_client: Callable[[], SecClient]
    # The file of exchange rates of the ECB (spec 025)
    rates_file: Callable[[], bytes] = rates.download
    collector_cache: Path = COLLECTOR_CACHE_FOLDER
    instructions: Path = INSTRUCTIONS_PATH
    fields_instructions: Path = FIELDS_INSTRUCTIONS_PATH
    party_check: Path = PARTY_CHECK_PATH
    # The files that rebuild writes
    built: tuple[Path, ...] = (
        report.NUMBERS_PATH,
        page_build.STORY_PATH,
        page_build.MOVED_PATH,
        page_build.FILINGS_PATH,
        page_build.PRIVACY_PATH,
        page_build.EARLIER_PATH,
    )
    # Where the copy of the tables is written (spec 014, In scope 7)
    copy_folder: Path = COPY_FOLDER
    pause: Callable[[float], None] = time.sleep


# Which days, and what is left to do for a day


def window(today: date) -> list[str]:
    """The last seven days that are over, the oldest first, none before FIRST_DAY."""
    days = [today - timedelta(days=back) for back in range(WINDOW_DAYS, 0, -1)]
    return [day.isoformat() for day in days if day.isoformat() >= FIRST_DAY]


def newest_filing_day(parts: Parts) -> date | None:
    """The newest day of which the Collector stored a filing, or None."""
    days = [row["day"] for row in parts.store.rows("filings")]
    return date.fromisoformat(max(days)) if days else None


def no_filing_day_for_too_long(today: date, parts: Parts) -> str:
    """Why the run counts as failed although nothing went wrong in it, or "".

    Without a fault the newest filing day is at most four days old, over a
    weekend with a holiday, and five when the index of a day comes late. A
    longer gap means that the run no longer finds the SEC's daily index, as on
    2026-12-07, when the SEC changed a file name (docs/schedule.md).
    """
    newest = newest_filing_day(parts)
    if newest is None:
        return ""
    days = (today - newest).days
    if days <= MAX_DAYS_WITHOUT_FILING_DAY:
        return ""
    return f"the newest filing day is {newest}, {days} days ago"


def waiting_days(parts: Parts) -> list[str]:
    """The filing days for which a batch is noted as sent and not read yet."""
    days = [
        row["filings"]
        for row in parts.store.rows("pending_batches")
        if row["model"] == MODEL
    ]
    return sorted(day for day in days if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day))


def is_collected(day: str, parts: Parts) -> bool:
    """True if the day was listed with the Collector's forms and each filing is fetched.

    A day without filings is asked for in every run: it may be a Saturday,
    or a day whose index is not out yet. The SEC's listing tells which. A day
    listed before spec 011 holds only 8-Ks and is collected again.
    """
    rows = parts.store.rows("filings", at_least={"day": day})
    of_day = [row for row in rows if row["day"] == day]
    return is_complete(day, of_day, parts.store)


def waits_for_answers(day: str, parts: Parts) -> bool:
    """True if a fetched filing of the day has no answer, or one that is asked again.

    An answer that failed for good does not count: asked again, it would cost
    the same and end the same (extraction.answer.ASKED_AGAIN).
    """
    instructions = checksum(parts.instructions.read_text())
    settled = {
        row["accession"]
        for row in parts.store.rows("answers")
        if row["model"] == MODEL
        and row["instructions"] == instructions
        and is_settled(row)
    }
    filings = day_filings(day, parts.store)
    return any(filing["accession"] not in settled for filing in filings)


def new_client(make: Callable[[], SecClient], parts: Parts) -> tuple[SecClient, int]:
    """A client for one run of a program, and the refusals it starts with.

    The name of a run holds the second it started in. A second apart, no two
    runs share a name. A client remembers a refusal of the last 24 hours, so
    only a count above the one it starts with is a refusal in this run.
    """
    parts.pause(1)
    client = make()
    return client, client.refusals


# How the note of a run starts when the SEC refused a request
REFUSED = "the SEC refused a request"


def refused_on(day: str) -> str:
    return f"{REFUSED} on {day}, so the run stopped there"


def collect(day: str, now: datetime, parts: Parts, fresh_listings: set[str]) -> str:
    """Runs the Collector for the day. Returns why the run stops here, or ""."""
    client, remembered = new_client(parts.collect_client, parts)
    listing = listing_address(day)
    collect_day(
        day,
        client,
        now.date(),
        parts.store,
        keep_listing=listing in fresh_listings,
    )
    fresh_listings.add(listing)
    return refused_on(day) if client.refusals > remembered else ""


def holds_the_batch(day: str, parts: Parts) -> bool:
    """True if every filing of the day's waiting batch is stored as fetched."""
    fetched = {filing["accession"] for filing in day_filings(day, parts.store)}
    return set(pending_note(parts.store, MODEL, day)["accessions"]) <= fetched


def answer_day(day: str, parts: Parts, read_notes: dict) -> str:
    """Runs the answer program for the day. Returns why the run stops here, or ""."""
    client, remembered = new_client(parts.answer_client, parts)
    row = answer_run(
        MODEL,
        day,
        client,
        parts.batches,
        parts.store,
        instructions_path=parts.instructions,
        collector_cache=parts.collector_cache,
        name_check=NameCheck(parts.names, client.run, parts.store),
        read_notes=read_notes,
    )
    if client.refusals > remembered:
        return refused_on(day)
    if row["note"].startswith("the batch was not sent"):
        # For example because the key is not valid. A further day would only
        # fetch its filings from the SEC for nothing.
        return f"the service took no batch on {day}, so the run stopped there"
    return ""


def handle_days(
    days: list[str], now: datetime, parts: Parts, read_notes: dict
) -> tuple[str, str]:
    """Collects and answers each day that is not complete. Returns why it stopped early.

    The answer is an outcome and a note, or two empty texts if it went
    through every day. Into `read_notes` goes the note of each batch whose
    answers were read, by its model and filings.

    First it reads the answers of every batch that waits, also when its day
    is no longer among `days`, and whatever the month has cost: the batch is
    paid for. A day whose filings were put back is collected again before.
    Only then does the budget count, for collecting a day and for sending a
    new batch.
    """
    read_days = waiting_days(parts)
    fresh_listings = set()
    for day in read_days:
        if not holds_the_batch(day, parts):
            stop = collect(day, now, parts, fresh_listings)
            if stop:
                return "", stop
            if not holds_the_batch(day, parts):
                # The next run fetches the missing ones again
                continue
        stop = answer_day(day, parts, read_notes)
        if stop:
            return "", stop

    month = f"{now:%Y-%m}"
    for day in sorted(set(days) | set(read_days)):
        if pending_note(parts.store, MODEL, day) is not None:
            # Its batch has not ended yet. The next run reads it
            continue
        spent = spent_this_month(month, parts)
        if spent >= MONTHLY_BUDGET:
            return STOPPED_BUDGET, (
                f"{month} has cost {spent:.2f} dollars, the budget is "
                f"{MONTHLY_BUDGET}. Nothing new was sent to the model from {day} on"
            )
        stop = ""
        if not is_collected(day, parts):
            stop = collect(day, now, parts, fresh_listings)
        if waits_for_answers(day, parts):
            # Also after a refusal: the answers of this day are asked for,
            # from the cuts that were fetched. Also a filing fetched after the
            # day's batch was sent is asked for here.
            answer_stop = answer_day(day, parts, read_notes)
            stop = stop or answer_stop
        if stop:
            # The next run goes on
            return "", stop
    return "", ""


# The fields of the rows of the page (spec 009)


def spent_this_month(month: str, parts: Parts) -> float:
    """Dollars of the month: the labels, the fields of the rows, the checks for names."""
    labels = spent_in_month(month, parts.store)
    return labels + fields_spent_in_month(month, parts.store)


def ask_for_fields(now: datetime, parts: Parts) -> tuple[str, str]:
    """Asks for the fields of every row that has none. Returns why the run stops, or "".

    The answer is an outcome and a note, as handle_days gives them.
    """
    month = f"{now:%Y-%m}"
    spent = spent_this_month(month, parts)
    if spent >= MONTHLY_BUDGET:
        return STOPPED_BUDGET, (
            f"{month} has cost {spent:.2f} dollars, the budget is "
            f"{MONTHLY_BUDGET}. No fields were asked for"
        )
    client, remembered = new_client(parts.fields_client, parts)
    quote_check, party_check = name_checks(
        client.run, parts.store, parts.names, parts.party_check
    )
    row = page_run(
        client,
        parts.single,
        quote_check,
        party_check,
        parts.store,
        collector_cache=parts.collector_cache,
        instructions_path=parts.fields_instructions,
        label_instructions_path=parts.instructions,
    )
    if client.refusals > remembered:
        return "", f"{REFUSED} for the fields of a row"
    if row and row["note"]:
        # The service gave no answer. The next run asks again
        return "", "the service gave no answer for the fields of a row"
    return "", ""


# The deals of the rows of the page (spec 012)


def put_into_deals(parts: Parts, refused: bool) -> tuple[dict, int, str]:
    """Puts the rows of the page into deals, without the model.

    Returns how many deals are new and how many got a new filing, the
    requests it sent to the SEC, and why the rows wait for their deals, or "".
    After a refusal in this run it sends no request: if a new name needs the
    SEC's list, nothing changes, and the next run puts the rows into deals.
    """
    clients = []

    def load_list() -> dict[str, str]:
        if refused:
            raise ListMissing("the SEC refused a request in this run")
        client, _ = new_client(parts.deals_client, parts)
        clients.append(client)
        return fetch_sec_list(client)

    try:
        done, wait = update(parts.store, load_list, parts.instructions), ""
    except (ListMissing, RunEnded):
        done = {"new_deals": 0, "joined_deals": 0}
        wait = (
            "the SEC's list of companies was not read, so new rows wait for their deals"
        )
    return done, sum(client.requests_sent for client in clients), wait


def find_seats(parts: Parts, refused: bool) -> int:
    """Fetches the seat of each company with the SEC's number that has none
    yet (spec 015, In scope 8), at most seats.MAX_REQUESTS_A_RUN. Returns the
    requests it sent.

    After a refusal in this run it sends none, and a company the SEC does not
    answer for is not on the map until a later run asks again.
    """
    store = parts.store
    if refused or not seats.wanted(
        store.rows("company_seats"), store.rows("companies")
    ):
        return 0
    client, _ = new_client(parts.deals_client, parts)
    seats.fetch(store, client, seats.MAX_REQUESTS_A_RUN)
    return client.requests_sent


# What a run may change, and how it is put back


def remember_tables(parts: Parts) -> dict[str, list[dict]]:
    """The rows of every table of DATA_TABLES, as they are before the run."""
    return {name: parts.store.rows(name) for name in DATA_TABLES}


def remember_files(parts: Parts) -> dict[Path, bytes]:
    """The files that rebuild writes, as they are before the run."""
    return {path: path.read_bytes() for path in parts.built if path.exists()}


def waiting_notes(parts: Parts) -> dict[tuple[str, str], dict]:
    """The notes of the batches that wait, by their model and filings."""
    return {
        (row["model"], row["filings"]): row
        for row in parts.store.rows("pending_batches")
    }


def put_back(
    tables: dict[str, list[dict]],
    files: dict[Path, bytes],
    notes: dict[tuple[str, str], dict],
    parts: Parts,
) -> None:
    """Puts the tables and the built files back as they were before the run.

    `notes` holds the notes of batches that were there before the run, and
    of batches whose answers the run read. They come back, so the next run
    reads those answers again and pays nothing. A note of a batch that still
    waits stays: the batch is sent and paid for. Only if the run read one
    batch of a day and sent a second one for filings that came later, the
    note of the first replaces the note of the second.
    """
    pending = waiting_notes(parts) | notes
    parts.store.replace(tables | {"pending_batches": list(pending.values())})
    for path in parts.built:
        if path not in files:
            path.unlink(missing_ok=True)
    for path, content in files.items():
        path.write_bytes(content)


# The row of the run


def shown_rows(parts: Parts) -> int:
    """The answers that the table of the page shows: "yes" or "borderline", quote found."""
    return sum(
        row["status"] == "answered"
        and row["label"] in ("yes", "borderline")
        and row["quote_check"] == "found"
        for row in parts.store.rows("answers")
    )


def log_sizes(parts: Parts) -> dict[str, int]:
    """How many rows the run logs of the Collector, the extraction and the fields hold."""
    names = ("collector_runs", "answer_runs", "field_runs")
    return {name: len(parts.store.rows(name)) for name in names}


def counts(sizes_before: dict[str, int], shown_before: int, parts: Parts) -> dict:
    """What the run did, from the rows it added to the other run logs."""
    collected, answered, with_fields = (
        parts.store.rows(name)[size:] for name, size in sizes_before.items()
    )
    runs = {row["run"] for row in answered + with_fields}
    checked_names = [
        row
        for name in ("name_checks", "field_name_checks")
        for row in parts.store.rows(name)
        if row["run"] in runs
    ]
    paid = answered + with_fields + checked_names
    return {
        "fetched": sum(int(row["fetched"]) for row in collected),
        "answered": sum(int(row["answered"]) for row in answered),
        "new_rows": shown_rows(parts) - shown_before,
        # Rows whose fields were stored in this run
        "fields": sum(int(row["answered"]) for row in with_fields),
        "failed": sum(int(row["failed"]) for row in collected + answered + with_fields),
        "sec_requests": sum(int(row["requests"]) for row in collected)
        + sum(int(row["sec_requests"]) for row in answered + with_fields),
        "cost": round(sum(float(row["cost"]) for row in paid), 4),
    }


# The forms of the columns cost_8k, cost_6k and cost_10q (spec 011)
COST_COLUMNS = {
    "8-K": "cost_8k",
    "8-K/A": "cost_8k",
    "6-K": "cost_6k",
    "6-K/A": "cost_6k",
    "10-Q": "cost_10q",
    "10-Q/A": "cost_10q",
}


def stored_answers(parts: Parts) -> set[tuple]:
    """Every stored answer and every stored row of fields, each as a tuple."""
    return {
        (name, *row.values())
        for name in ("answers", "fields")
        for row in parts.store.rows(name)
    }


def cost_by_form(answers_before: set[tuple], parts: Parts) -> dict:
    """Dollars for the labels and fields stored in this run, by the form of the filing.

    An answer for a label was asked in a batch, fields one at a time (spec 009).
    """
    forms = {row["accession"]: row["form"] for row in parts.store.rows("filings")}
    cost = dict.fromkeys(COST_COLUMNS.values(), 0.0)
    for name, batch in (("answers", True), ("fields", False)):
        for row in parts.store.rows(name):
            if (name, *row.values()) in answers_before:
                continue
            column = COST_COLUMNS.get(forms.get(row["accession"], ""))
            if column and row["tokens_in"]:
                cost[column] += answer_cost(
                    row["model"],
                    int(row["tokens_in"]),
                    int(row["tokens_out"]),
                    batch,
                )
    return {column: round(dollars, 4) for column, dollars in cost.items()}


def rests(runs: list[dict]) -> bool:
    """True if the run before failed a check, broke off, or rested itself."""
    return bool(runs) and runs[-1]["outcome"] in STOPS_THE_SCHEDULE


def daily_run(
    started_by: str, now: datetime, parts: Parts, days: list[str] | None = None
) -> dict:
    """One run. Returns the row it added to its log.

    The days are the window of the run, unless they are given: the back-fill
    of spec 011 (sources/backfill.py) gives the days from 2026-12-01 on.

    A run that finds the lock of the database taken changes nothing, adds no
    row, and ends as "busy". A StoreError means that the database could not
    be reached or refused: it ends the run.
    """
    days = window(now.date()) if days is None else days
    row = {
        "run": f"daily-{now:%Y%m%dT%H%M%SZ}",
        "started_by": started_by,
        "first_day": days[0] if days else "",
        "last_day": days[-1] if days else "",
        "fetched": 0,
        "answered": 0,
        "new_rows": 0,
        "new_deals": 0,
        "joined_deals": 0,
        "failed": 0,
        "sec_requests": 0,
        "cost": 0,
        "cost_8k": 0,
        "cost_6k": 0,
        "cost_10q": 0,
        "outcome": "",
        "note": "",
    }
    # The lock is named after the run
    if not parts.store.take_lock(row["run"]):
        row.update(
            outcome=BUSY,
            note="another program was writing to the database, so the run "
            "changed nothing",
        )
        return row
    try:
        run_holding_the_lock(started_by, now, parts, days, row)
    finally:
        parts.store.release_lock(row["run"])
    # The copy matches the database after the run, also after a put back
    export(parts.store, parts.copy_folder)
    return row


def run_holding_the_lock(
    started_by: str, now: datetime, parts: Parts, days: list[str], row: dict
) -> None:
    """The work of a run, while it holds the lock. Fills in its row."""
    runs = parts.store.rows("daily_runs")
    if started_by == BY_SCHEDULE and rests(runs):
        row.update(
            outcome=RESTING,
            note="the run before failed. A run started by hand works again",
        )
        parts.store.replace({"daily_runs": [*runs, row]})
        return

    tables, files = remember_tables(parts), remember_files(parts)
    notes = waiting_notes(parts)
    sizes_before, shown_before = log_sizes(parts), shown_rows(parts)
    answers_before = stored_answers(parts)
    try:
        outcome, note = handle_days(days, now, parts, notes)
        if not outcome and not note:
            outcome, note = ask_for_fields(now, parts)
        deals, deal_requests, wait = put_into_deals(parts, note.startswith(REFUSED))
        seat_requests = find_seats(parts, note.startswith(REFUSED) or bool(wait))
        _, no_rate = rates.fetch(parts.store, now, parts.rates_file)
        note = ". ".join(part for part in (note, wait, no_rate) if part)
        done = counts(sizes_before, shown_before, parts)
        with_fields = done.pop("fields")
        done["sec_requests"] += deal_requests + seat_requests
        row.update(done | deals, note=note)
        row.update(cost_by_form(answers_before, parts))
        if outcome:
            row["outcome"] = outcome
        elif waiting_days(parts):
            row["outcome"] = WAITING
        elif row["fetched"] or row["answered"] or with_fields:
            row["outcome"] = PUBLISHED
        else:
            row["outcome"] = NOTHING_NEW
            too_long = no_filing_day_for_too_long(now.date(), parts)
            if too_long:
                row["outcome"] = NO_FILING_DAY
                row["note"] = ". ".join(part for part in (note, too_long) if part)
        # The page reads this log, so the row is written before the page is built
        parts.store.replace({"daily_runs": [*runs, row]})
        parts.rebuild()
        # The tests build the page from the copy, so it is written before them
        export(parts.store, parts.copy_folder)
        failed = parts.checks()
        if failed:
            row.update(outcome=FAILED_CHECK, note="failed: " + ", ".join(failed))
    except Exception as error:  # noqa: BLE001, whatever broke, the data goes back
        # Only the kind of error is kept. Its text could hold a piece of a filing.
        row.update(outcome=BROKE_OFF, note=f"error: {type(error).__name__}")
        # If the logs cannot be read either, the counts stay as they are
        with contextlib.suppress(Exception):
            done = counts(sizes_before, shown_before, parts)
            del done["fields"]
            row.update(done)

    if row["outcome"] not in PASSED:
        put_back(tables, files, notes, parts)
        # The row may be in the log already, with the outcome it had before the checks
        parts.store.replace({"daily_runs": [*runs, row]})


def tell_the_workflow() -> None:
    """Tells the workflow that the run reached its end and left its files in order.

    GitHub names a file in GITHUB_OUTPUT. Without the line in it, the
    workflow commits nothing.
    """
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with Path(output).open("a") as file:
            file.write("finished=yes\n")


def exit_code(outcome: str) -> int:
    """0 for a run that did its work, 1 for one that GitHub shows as failed."""
    return 0 if outcome in (PUBLISHED, NOTHING_NEW, WAITING) else 1


def summary(row: dict) -> str:
    """The line a run prints at its end. It holds counts and no text of a filing."""
    return (
        f"Run {row['run']}, started by {row['started_by']}: {row['first_day']} to "
        f"{row['last_day']}, {row['fetched']} filings fetched, {row['answered']} "
        f"answered, {row['new_rows']} new rows for the page, {row['new_deals']} new "
        f"deals, {row['joined_deals']} deals with a new filing, {row['failed']} failed, "
        f"{row['sec_requests']} requests to the SEC, {row['cost']} dollars. "
        f"Outcome: {row['outcome']}. {row['note']}"
    )


# The parts of a real run


def rebuild(store) -> None:
    """Writes the numbers file and the pages from the tables."""
    report.NUMBERS_PATH.write_text(report.build_report(store))
    for path, page in page_build.built_pages(store):
        path.write_text(page)


def failed_tests(output: str) -> list[str]:
    """The failed tests that pytest's summary names, each once, at most ten."""
    _, _, summary_lines = output.rpartition(SUMMARY_START)
    return list(dict.fromkeys(FAILED_TEST.findall(summary_lines)))[:MAX_NAMED_TESTS]


def run_checks() -> list[str]:
    """Runs the tests and the check programs. Returns the names of those that failed.

    Their output is not printed, and they do not get the two secrets. To "the
    tests" the names of the failed tests are added (spec 022).
    """
    environment = {k: v for k, v in os.environ.items() if k not in SECRETS}
    failed = []
    for name, arguments in CHECKS:
        result = subprocess.run(
            [sys.executable, *arguments],
            cwd=PROJECT_FOLDER,
            env=environment,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0 and name == "the tests":
            tests = failed_tests(result.stdout.decode(errors="replace"))
            if tests:
                name = f"{name} ({', '.join(tests)})"
        print(f"{name}: {'ok' if result.returncode == 0 else 'FAILED'}", flush=True)
        if result.returncode != 0:
            failed.append(name)
    return failed


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or args[0] not in (BY_SCHEDULE, BY_HAND):
        print("Usage: python -m daily.run schedule|hand", file=sys.stderr)
        return 2
    try:
        check_key()
        contact_string = read_contact_string()
    except (KeyMissing, ContactStringMissing) as problem:
        print(problem, file=sys.stderr)
        return 2

    try:
        store = open_store()
        parts = Parts(
            store=store,
            collect_client=lambda: collector_client("collect", contact_string, store),
            answer_client=lambda: extraction_client("answer", contact_string, store),
            batches=BatchService(max_wait_seconds=DAILY_WAIT_SECONDS),
            names=NameService(),
            fields_client=lambda: fields_client("fields", contact_string, store),
            single=SingleService(),
            rebuild=lambda: rebuild(store),
            checks=run_checks,
            deals_client=lambda: deals_sec_client("daily", contact_string, store),
        )
        row = daily_run(args[0], datetime.now(UTC), parts)
    except StoreError as problem:
        # Only the kind of problem: the text names no key and no filing
        print(f"The database: {problem}. The run ended.", file=sys.stderr)
        return 1
    print(summary(row))
    tell_the_workflow()
    return exit_code(row["outcome"])


if __name__ == "__main__":
    sys.exit(main())
