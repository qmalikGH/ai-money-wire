"""Cut anew the 6-Ks the model found too long (spec 011, Q's decision of 2026-12-13).

The back-fill read every 6-K whole. Ten were too long for the model and have
no answer. Since 2026-12-13 a 6-K longer than the filter's limit goes through
the filter, so these ten can be read now.

For each 6-K whose answer failed as too long, this program sets the stored
row of the filing to "failed", with the reason, and deletes its stored cut
from the caches of the Collector and the answer program. The next run of
the Collector fetches it again and cuts it under the rule of today; the next
run of the answer program asks for it again. It sends no request.

The 6-Ks that were answered keep the answer they got from the whole text.

Run: .venv/bin/python -m sources.recut
"""

import sys
from pathlib import Path

from collector.files import CACHE_FOLDER as COLLECTOR_CACHE
from collector.files import DATA_FOLDER as COLLECTOR_DATA
from collector.files import (
    FILING_COLUMNS,
    LONG_FORMS,
    cut_path,
    read_rows,
    text_folder,
    write_rows,
)
from daily.run import MODEL
from extraction.files import CACHE_FOLDER as ANSWER_CACHE
from extraction.files import INSTRUCTIONS_PATH, checksum
from page.build import read_answers

TOO_LONG = "the filing is too long for the model"
REASON = "to be cut anew: a long 6-K goes through the filter (Q, 2026-12-13)"


def recut(collector_data: Path = COLLECTOR_DATA) -> list[str]:
    """Mark the too long 6-Ks for fetching again. Returns their accessions."""
    too_long = {
        row["accession"]
        for row in read_answers(MODEL, checksum(INSTRUCTIONS_PATH.read_text()))
        if row["status"] != "answered" and row["reason"] == TOO_LONG
    }
    marked = []
    for path in sorted(collector_data.glob("filings-*.csv")):
        rows = read_rows(path)
        for row in rows:
            if row["form"] in LONG_FORMS and row["accession"] in too_long:
                row.update(
                    status="failed",
                    reason=REASON,
                    documents="",
                    characters="",
                    main_characters="",
                )
                marked.append(row["accession"])
        write_rows(rows, path, FILING_COLUMNS)
    for accession in marked:
        for cache in (COLLECTOR_CACHE, ANSWER_CACHE):
            cut_path(cache, accession).unlink(missing_ok=True)
        (text_folder(COLLECTOR_CACHE) / f"{accession}.txt").unlink(missing_ok=True)
    return marked


def main() -> int:
    marked = recut()
    print(f"{len(marked)} 6-Ks marked to be fetched and cut anew.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
