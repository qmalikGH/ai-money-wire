"""Collect the filings of one filing day (spec 003, spec 011).

Usage:
    python -m collector.collect 2026-12-01

What a run does:

1. If every filing of the day is stored as fetched already, the run sends no
   request. It only adds its row to the run log.
2. Otherwise it reads the SEC's listing of the daily index files of the
   quarter. A day without a file in the listing is a day the SEC took no
   filings, or one whose index is not out yet, so no address is guessed. The
   listing grows every day, so it is fetched anew in every run.
3. It reads the daily index of the day and lists every filing of the forms
   in FORMS once, with the CIK and the company name of the first filer
   listed: the 8-K, and since spec 011 the 6-K and the 10-Q, each with its
   amendment (/A). It notes in listed-days.csv that the day was listed with
   these forms. A day listed before spec 011 holds only 8-Ks, so it counts
   as not complete and is listed again.
   The SEC writes the daily index in several orders. The Collector reads the
   one sorted by company name, "company.YYYYMMDD.idx": since 2026-12-07 it
   is the only one the SEC puts out for a day (decided by Q on 2026-12-12).
4. It fetches each listed filing that is not stored as fetched yet: one
   request for the complete submission. It checks what came back, keeps the
   plain text of the cut in collector/cache/text and the cut itself in
   collector/cache/cuts. The cut of an 8-K or a 6-K is the main document and
   the press releases (exhibits 99). The cut of a 10-Q is the paragraphs of
   its main document that the filter of spec 011 keeps (sources/filter.py),
   and deletes the complete submission, which is much larger. A filing that fails is stored as failed, with the reason,
   and the next run for the day fetches it again.
5. It writes the rows of the day into the file of the month and adds one row
   to the run log.

The accession number is the key: a filing stored as fetched is not fetched again.
"""

import json
import re
import sys
from datetime import UTC, date, datetime
from pathlib import Path

from collector.files import (
    DATA_FOLDER,
    FILING_COLUMNS,
    FILTERED_FORMS,
    FORMS,
    LONG_FORMS,
    NO_PARAGRAPH,
    NOTHING_KEPT,
    RUN_COLUMNS,
    RUN_LOG_NAME,
    append_row,
    listed_forms,
    month_path,
    note_listed,
    read_rows,
    sec_client,
    store_cut,
    text_folder,
    write_rows,
)
from source_check.filings import readable_text, submission_address
from source_check.sec_client import (
    ContactStringMissing,
    RunEnded,
    SecClient,
    path_in_cache,
    read_contact_string,
)
from source_check.text import Document, split_submission
from sources.filter import MAX_CHARACTERS, kept_paragraphs

# A filing in one of these is not fetched again
DONE = ("fetched", NOTHING_KEPT)
# Spec 003 collects from this day on. November 2026 was counted in package 002.
FIRST_DAY = "2026-12-01"
DAILY_INDEX = "https://www.sec.gov/Archives/edgar/daily-index"

# The last part of a line of the daily index, for example
# "edgar/data/1234567/0001234567-26-000001.txt"
FILE_NAME = re.compile(r"edgar/data/(\d+)/(\d{10}-\d{2}-\d{6})\.txt")
# A line in the header of a complete submission
ACCESSION_IN_FILE = re.compile(r"^ACCESSION NUMBER:\s*(\S+)", re.MULTILINE)


def check_day(day: str, today: date) -> None:
    """Refuses a day the Collector may not collect: before 2026-12-01, or not over yet."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
        raise ValueError(f"Not a day in the form YYYY-MM-DD: {day}")
    asked = date.fromisoformat(day)
    if asked < date.fromisoformat(FIRST_DAY):
        raise ValueError(f"{day} is before {FIRST_DAY}, the first day of spec 003.")
    if asked >= today:
        raise ValueError(f"{day} is not over yet. Its daily index comes out after it.")


def quarter_folder(day: str) -> str:
    """The folder of the daily index files of the day's quarter."""
    quarter = (int(day[5:7]) - 1) // 3 + 1
    return f"{DAILY_INDEX}/{day[:4]}/QTR{quarter}/"


def listing_address(day: str) -> str:
    return quarter_folder(day) + "index.json"


def daily_index_name(day: str) -> str:
    """The name of the day's index file in the listing, sorted by company name."""
    return f"company.{day.replace('-', '')}.idx"


def daily_index_address(day: str) -> str:
    return quarter_folder(day) + daily_index_name(day)


def listed_filings(day: str, index_text: str) -> list[dict]:
    """Every filing of FORMS in the daily index of the day, once each, by accession number.

    A line of the daily index holds the company name, the form, the CIK, the
    day and the file name, for example
    "EXAMPLE CORP   8-K   1234567   20261201   edgar/data/1234567/0001234567-26-000001.txt".
    The company name may hold spaces, so a line is read from its end.
    A filing with several filers has one line per filer. The first one is kept.
    The form "NT 10-Q", the notice that a 10-Q comes late, ends in "10-Q" too:
    it is a form of its own and is left out.
    """
    filings = {}
    for line in index_text.splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[-4] not in FORMS:
            continue
        if parts[-5] == "NT":
            continue
        if parts[-2] != day.replace("-", ""):
            continue
        found = FILE_NAME.fullmatch(parts[-1])
        if not found:
            raise ValueError(f"A line of the daily index of {day} has no file name.")
        cik, accession = found.groups()
        filings.setdefault(
            accession,
            {
                "day": day,
                "accession": accession,
                "form": parts[-4],
                "cik": cik,
                "company": " ".join(parts[:-4]),
            },
        )
    if not filings:
        raise ValueError(f"The daily index of {day} lists none of the forms.")
    return [filings[accession] for accession in sorted(filings)]


def list_day(
    client: SecClient, day: str, keep_listing: bool = False
) -> tuple[list[dict], str]:
    """The filings of the day from its daily index. If there are none, the reason.

    The daily run collects several days one after the other. It fetches the
    listing for the first of them and keeps it for the others (spec 008).
    """
    address = listing_address(day)
    if not keep_listing:
        # A copy from an earlier run may be older than the day.
        path_in_cache(address, client.cache_folder).unlink(missing_ok=True)
    listing = client.fetch(address)
    if listing.status != 200:
        return [], f"listing of the daily index: status {listing.status}"
    try:
        names = {item["name"] for item in json.loads(listing.body)["directory"]["item"]}
    except (ValueError, KeyError, TypeError):
        return [], "the listing of the daily index cannot be read"
    if daily_index_name(day) not in names:
        return (
            [],
            "the SEC has no daily index for this day: no filing day, or not out yet",
        )

    index = client.fetch(daily_index_address(day))
    if index.status != 200:
        return [], f"daily index: status {index.status}"
    try:
        return listed_filings(day, index.body.decode("latin-1")), ""
    except ValueError as problem:
        return [], str(problem)


def main_types(form: str) -> tuple[str, str]:
    """The types a main document of the form can have: the form and its amendment."""
    base = form.removesuffix("/A")
    return base, base + "/A"


def cut(docs: list[Document], form: str) -> list[Document]:
    """The cut of a filing of the form.

    A 10-Q: its main document, reduced to the paragraphs the filter keeps.
    Any other form: the main document and the press releases (exhibits 99).
    A 6-K whose cut is longer than the filter's limit, mostly the statements
    of a half year: that cut, reduced to the paragraphs the filter keeps.
    """
    main = main_types(form)
    if form in FILTERED_FORMS:
        first = [d for d in docs if d.type in main][:1]
        return [Document(d.type, d.file_name, kept_paragraphs(d.text)) for d in first]
    read = [d for d in docs if d.type in main or d.type.startswith("EX-99")]
    if is_long(read, form):
        return filtered(read)
    return read


def is_long(read: list[Document], form: str) -> bool:
    """True for a 6-K whose cut is longer than the filter's limit."""
    return form in LONG_FORMS and sum(len(d.text) for d in read) > MAX_CHARACTERS


def filtered(docs: list[Document]) -> list[Document]:
    """Each document reduced to the paragraphs the filter keeps, in their order,
    all of them together at most at the filter's limit."""
    left = MAX_CHARACTERS
    reduced = []
    for doc in docs:
        text = kept_paragraphs(doc.text, left)
        left -= len(text)
        reduced.append(Document(doc.type, doc.file_name, text))
    return reduced


def main_characters(docs: list[Document], form: str) -> int:
    """The characters before the filter: of a 10-Q its main document, of a long
    6-K its cut. 0 for a filing that does not go through the filter."""
    main = main_types(form)
    if form in FILTERED_FORMS:
        return next((len(d.text) for d in docs if d.type in main), 0)
    read = [d for d in docs if d.type in main or d.type.startswith("EX-99")]
    return sum(len(d.text) for d in read) if is_long(read, form) else 0


def check_submission(
    accession: str, submission: str, form: str = "8-K"
) -> tuple[list[Document], str, int]:
    """The cut of a complete submission, what is wrong with it, and the characters
    of its main document. No reason: it passed."""
    found = ACCESSION_IN_FILE.search(submission)
    if not found or found.group(1) != accession:
        return [], "the accession number in the file is not the one asked for", 0
    docs = split_submission(submission)
    whole = main_characters(docs, form)
    docs = cut(docs, form)
    if not any(d.type in main_types(form) for d in docs):
        return (
            docs,
            "no main document of type {} or {}".format(*main_types(form)),
            whole,
        )
    if sum(len(d.text) for d in docs) == 0:
        if whole:
            return docs, NO_PARAGRAPH, whole
        return docs, "the cut holds no text", whole
    return docs, "", whole


def is_complete(day: str, stored_of_day: list[dict], data_folder: Path) -> bool:
    """True if the day was listed with the forms of FORMS and each filing is fetched."""
    if listed_forms(day, data_folder) != " ".join(FORMS):
        return False
    return bool(stored_of_day) and all(r["status"] in DONE for r in stored_of_day)


def failed_row(filing: dict, reason: str) -> dict:
    return {
        **filing,
        "status": "failed",
        "reason": reason,
        "documents": "",
        "characters": "",
        "main_characters": "",
    }


def fetch_filing(client: SecClient, filing: dict) -> dict:
    """The stored row of one filing: fetched, or failed with the reason."""
    accession = filing["accession"]
    address = submission_address(filing["cik"], accession)
    response = client.fetch(address)
    if response.status != 200:
        reason = "no answer" if response.status is None else f"status {response.status}"
        return failed_row(filing, reason)

    docs, reason, whole = check_submission(
        accession, response.body.decode("utf-8", errors="replace"), filing["form"]
    )
    # The complete submission holds every exhibit and picture, often megabytes.
    # Only the plain text of the cut is kept.
    path_in_cache(address, client.cache_folder).unlink(missing_ok=True)
    if reason == NO_PARAGRAPH:
        # Fetched for good: fetched again, the filing would give the same
        return {
            **filing,
            "status": NOTHING_KEPT,
            "reason": reason,
            "documents": " ".join(d.type for d in docs),
            "characters": 0,
            "main_characters": whole,
        }
    if reason:
        return failed_row(filing, reason)

    folder = text_folder(client.cache_folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{accession}.txt").write_text(readable_text(accession, docs))
    # The answer program reads the cut from here and does not fetch it again.
    store_cut(client.cache_folder, accession, docs)
    return {
        **filing,
        "status": "fetched",
        "reason": "",
        "documents": " ".join(d.type for d in docs),
        "characters": sum(len(d.text) for d in docs),
        # Only for a filing that went through the filter: how long it was before
        "main_characters": whole or "",
    }


def log_run(
    client: SecClient,
    day: str,
    data_folder: Path,
    note: str,
    listed: int = 0,
    fetched: int = 0,
    failed: int = 0,
) -> dict:
    """Adds the run's row to the run log, and returns it."""
    row = {
        "run": client.run,
        "day": day,
        "listed": listed,
        "fetched": fetched,
        "failed": failed,
        "requests": client.requests_sent,
        "note": note,
    }
    append_row(row, Path(data_folder) / RUN_LOG_NAME, RUN_COLUMNS)
    return row


def collect_day(
    day: str,
    client: SecClient,
    today: date,
    data_folder: Path = DATA_FOLDER,
    keep_listing: bool = False,
) -> dict:
    """Collects one day. Returns the row it added to the run log."""
    check_day(day, today)
    path = month_path(day, data_folder)
    stored = read_rows(path)
    stored_of_day = [row for row in stored if row["day"] == day]

    if is_complete(day, stored_of_day, data_folder):
        return log_run(
            client,
            day,
            data_folder,
            "day complete, nothing to fetch",
            len(stored_of_day),
        )

    listed, problem = list_day(client, day, keep_listing)
    if problem:
        return log_run(client, day, data_folder, problem)
    note_listed(day, data_folder)

    fetched_before = {
        row["accession"]: row for row in stored_of_day if row["status"] in DONE
    }
    rows = []
    for filing in listed:
        if filing["accession"] in fetched_before:
            rows.append(fetched_before[filing["accession"]])
            continue
        try:
            rows.append(fetch_filing(client, filing))
        except RunEnded as stop:
            # From here on, the client sends nothing. The rest is fetched next run.
            rows.append(failed_row(filing, f"not fetched: {stop}"))

    other_days = [row for row in stored if row["day"] != day]
    all_rows = sorted(other_days + rows, key=lambda row: (row["day"], row["accession"]))
    write_rows(all_rows, path, FILING_COLUMNS)

    fetched = sum(
        row["status"] == "fetched" and row["accession"] not in fetched_before
        for row in rows
    )
    failed = sum(row["status"] == "failed" for row in rows)
    note = "all fetched" if not failed else "the next run fetches the failed ones again"
    return log_run(client, day, data_folder, note, len(listed), fetched, failed)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("Usage: python -m collector.collect YYYY-MM-DD", file=sys.stderr)
        return 2
    day = args[0]
    today = datetime.now(UTC).date()
    try:
        check_day(day, today)
        contact_string = read_contact_string()
    except (ValueError, ContactStringMissing) as problem:
        print(problem, file=sys.stderr)
        return 2

    run = collect_day(day, sec_client("collect", contact_string), today)
    print(
        f"Run {run['run']}: {day}, {run['listed']} listed, {run['fetched']} newly "
        f"fetched, {run['failed']} failed, {run['requests']} requests. {run['note']}"
    )
    return 0 if run["listed"] and not run["failed"] else 1


if __name__ == "__main__":
    sys.exit(main())
