"""Fetch the filings of the reference, so that their fields can be recorded.

Usage:
    python -m fields.fetch

For each filing of fields/data/sets.csv it fetches the complete submission
from the SEC, one request per filing, and keeps the cut: the main document
and the press releases (exhibits 99), as plain text. The cut goes to
fields/cache, which git ignores, once as the documents a program reads and
once as one text file per filing for reading. Nothing of a filing's text is
written to fields/data.

Run twice, it fetches nothing again: a cut that is in the cache is kept.
Its request log is the table sec_requests, so it needs SUPABASE_URL (spec 014).
"""

import sys

from collector.files import read_rows, text_folder
from database.store import StoreError, open_store
from extraction.answer import cut_of
from fields.files import CACHE_FOLDER, SETS_PATH, sec_client
from source_check.filings import readable_text
from source_check.sec_client import ContactStringMissing, read_contact_string


def main() -> int:
    try:
        contact_string = read_contact_string()
        store = open_store()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2
    except StoreError as problem:
        print(problem, file=sys.stderr)
        return 1

    client = sec_client("fields-fetch", contact_string, store)
    folder = text_folder(CACHE_FOLDER)
    folder.mkdir(parents=True, exist_ok=True)
    failed = []
    filings = read_rows(SETS_PATH)
    for filing in filings:
        docs, reason = cut_of(client, filing)
        if reason:
            failed.append(f"{filing['accession']}: {reason}")
            continue
        (folder / f"{filing['accession']}.txt").write_text(
            readable_text(filing["accession"], docs)
        )

    print(
        f"Run {client.run}: {len(filings)} filings, {client.requests_sent} requests "
        f"to the SEC, {len(failed)} failed"
    )
    for line in failed:
        print(line)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
