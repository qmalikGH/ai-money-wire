"""Cut anew the 6-Ks the model found too long (spec 011, Q's decision of 2026-12-13).

The back-fill read every 6-K whole. Ten were too long for the model and have
no answer. Since 2026-12-13 a 6-K longer than the filter's limit goes through
the filter, so these ten can be read now.

For each 6-K that was read whole and whose answer failed as too long, this
program sets the stored row of the filing to "failed", with the reason, and
deletes its stored cut from the caches of the Collector and the answer
program. The next run of the Collector fetches it again and cuts it under
the rule of today; the next run of the answer program asks for it again.

A 6-K cut anew keeps no answer that failed as too long: that answer was
about the whole text. A 6-K of which the filter keeps nothing gets no new
answer, so without this its old one would stay.

It sends no request, and a second run changes nothing. It reads and writes
the tables filings and answers of the database (spec 014), and holds the lock
of the database while it writes.

The 6-Ks that were answered keep the answer they got from the whole text.

Run: .venv/bin/python -m sources.recut
"""

import sys

from collector.files import CACHE_FOLDER as COLLECTOR_CACHE
from collector.files import LONG_FORMS, cut_path, text_folder
from daily.run import MODEL
from database.store import StoreError, holding_lock, open_store
from extraction.files import CACHE_FOLDER as ANSWER_CACHE
from extraction.files import INSTRUCTIONS_PATH, checksum
from page.build import read_answers

TOO_LONG = "the filing is too long for the model"
REASON = "to be cut anew: a long 6-K goes through the filter (Q, 2026-12-13)"


def recut(store) -> tuple[list[str], list[str]]:
    """Mark the too long 6-Ks for fetching again, and drop the failed answers
    of the 6-Ks cut anew. Returns the accessions of both."""
    too_long = {
        row["accession"]
        for row in read_answers(store, MODEL, checksum(INSTRUCTIONS_PATH.read_text()))
        if row["status"] != "answered" and row["reason"] == TOO_LONG
    }
    marked, cut_anew = [], set()
    filings = store.rows("filings")
    for row in filings:
        if row["form"] in LONG_FORMS and row["main_characters"]:
            cut_anew.add(row["accession"])
        elif (
            row["form"] in LONG_FORMS
            and row["status"] == "fetched"
            and row["accession"] in too_long
        ):
            row.update(
                status="failed",
                reason=REASON,
                documents="",
                characters="",
                main_characters="",
            )
            marked.append(row["accession"])
    dropped, kept = [], []
    for row in store.rows("answers"):
        if row["accession"] in cut_anew and row["reason"] == TOO_LONG:
            dropped.append(row["accession"])
        else:
            kept.append(row)
    store.replace({"filings": filings, "answers": kept})
    # Only once the rows say so, the stored cuts go
    for accession in marked:
        for cache in (COLLECTOR_CACHE, ANSWER_CACHE):
            cut_path(cache, accession).unlink(missing_ok=True)
        (text_folder(COLLECTOR_CACHE) / f"{accession}.txt").unlink(missing_ok=True)
    return marked, dropped


def main() -> int:
    try:
        store = open_store()
        with holding_lock(store, "sources.recut"):
            marked, dropped = recut(store)
    except StoreError as problem:
        print(f"{problem}. Nothing was changed.", file=sys.stderr)
        return 1
    print(f"{len(marked)} 6-Ks marked to be fetched and cut anew.")
    print(f"{len(dropped)} answers of 6-Ks cut anew dropped: they failed as too long.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
