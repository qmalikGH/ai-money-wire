"""The back-fill of spec 011: the 6-K and the 10-Q from 2026-12-01 on.

Usage:
    python -m sources.backfill LAST_DAY

It runs the daily run (daily/run.py) once, by hand, for every day from
2026-12-01 to LAST_DAY, in place of its window of seven days. A day listed
before spec 011 holds only 8-Ks, so the Collector lists it again and fetches
its 6-Ks and 10-Qs. The 8-Ks of the day are answered already and are not
asked again. The new filings are answered in one batch per day, and the
fields of the new rows of the page are asked for, as in every daily run.
The run's row in the table daily_runs gives the cost of each form. Like the
daily run, it reads and writes the tables of the database (spec 014).

Unlike a daily run, it does not rebuild the numbers file and the page and
runs no check: the page of spec 011 is built after the back-fill, and Claude
runs the checks then. So nothing that was paid for is put back.
"""

import sys
from datetime import UTC, date, datetime, timedelta

from collector.files import sec_client as collector_client
from daily.run import MODEL, Parts, daily_run, summary
from database.store import StoreError, open_store
from deals.files import sec_client as deals_sec_client
from extraction.files import sec_client as extraction_client
from extraction.names import NameService
from extraction.service import DAILY_WAIT_SECONDS, BatchService, KeyMissing, check_key
from fields.answer import SingleService
from fields.files import sec_client as fields_client
from source_check.sec_client import ContactStringMissing, read_contact_string

FIRST_DAY = "2026-12-01"


def days_until(last_day: str) -> list[str]:
    """Every day from FIRST_DAY to last_day, the oldest first."""
    first, last = date.fromisoformat(FIRST_DAY), date.fromisoformat(last_day)
    return [
        (first + timedelta(days=n)).isoformat() for n in range((last - first).days + 1)
    ]


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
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
            rebuild=lambda: None,
            checks=list,
            deals_client=lambda: deals_sec_client("daily", contact_string, store),
        )
        row = daily_run("hand", datetime.now(UTC), parts, days_until(argv[0]))
    except StoreError as problem:
        print(f"The database: {problem}. The run ended.", file=sys.stderr)
        return 1
    print(summary(row))
    print(
        f"By form ({MODEL} labels and fields): 8-K {row['cost_8k']}, "
        f"6-K {row['cost_6k']}, 10-Q {row['cost_10q']} dollars"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
