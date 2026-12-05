"""Question 3 of spec 001: the filings that could report each deal of the ledger.

Usage:
    python -m source_check.coverage

For every party with a CIK in data/ledger_parties.csv, the program reads the
list of the company's filings at data.sec.gov/submissions. That list holds the
recent filings. Older ones are on further pages, which are fetched only where a
deal's window reaches back before the recent list.

The candidates of a deal are the filings of its parties in these forms and
windows, counted from the ledger's date of the deal ("announced"):

- 8-K and 8-K/A: from 30 days before to 30 days after (outcomes 1 and 2)
- 10-Q, 10-K, 6-K, 20-F and 40-F: from 30 days before to 120 days after
  (outcome 3). The spec sets only the end of this window. Its start is the same
  as for an 8-K, so that a ledger date a few days late does not hide a filing.
- the prospectuses of a public offering of shares, S-1, S-1/A, F-1, F-1/A and
  424B4, in the same window as the forms above (outcome 3). Q decided on
  2026-12-05 that they count as "another form". Of these, only the one a party
  filed last in the window is a candidate, because a later prospectus of an
  offering replaces the earlier ones. Prospectuses for debt (424B2, 424B3,
  424B5) and free writing prospectuses (FWP) are not searched.

Every candidate is fetched once. Forms that carry their content in exhibits
(8-K, 8-K/A, 6-K, 40-F) are fetched as the complete submission. The long
reports (10-Q, 10-K, 20-F) and the prospectuses are fetched as their main
document only, which also lists the exhibits. The plain text of each candidate goes to
source_check/cache/text/coverage/<accession>.txt, for reading.

Writes data/coverage_searched.csv: one row per deal, party and candidate. A
party without a CIK, or without any candidate, has one row with no accession
number. Together, the rows are the written search steps of outcome 4.
"""

import csv
import json
import sys
from datetime import date, timedelta

from source_check.filings import readable_text, submission_address
from source_check.ledger import parties, read_ledger
from source_check.parties import NO_CIK, read_ledger_parties
from source_check.sec_client import (
    CACHE_FOLDER,
    PACKAGE_FOLDER,
    ContactStringMissing,
    SecClient,
    path_in_cache,
    read_contact_string,
)
from source_check.text import Document, html_to_text, split_submission

COVERAGE_SEARCHED_PATH = PACKAGE_FOLDER / "data" / "coverage_searched.csv"
TEXT_FOLDER = CACHE_FOLDER / "text" / "coverage"

EIGHT_K_FORMS = ("8-K", "8-K/A")
OTHER_FORMS = ("10-Q", "10-K", "6-K", "20-F", "40-F")
PROSPECTUS_FORMS = ("S-1", "S-1/A", "F-1", "F-1/A", "424B4")
WHOLE_SUBMISSION_FORMS = ("8-K", "8-K/A", "6-K", "40-F")
DAYS_BEFORE = 30
DAYS_AFTER_8K = 30
DAYS_AFTER_OTHER = 120

SEARCHED_COLUMNS = [
    "deal",
    "announced",
    "party",
    "cik",
    "accession",
    "form",
    "filed",
    "items",
    "days_from_announced",
    "primary_document",
]


def window(form: str, announced: date) -> tuple[date, date] | None:
    """The first and last filing day of a candidate of this form, or None."""
    if form in EIGHT_K_FORMS:
        return announced - timedelta(DAYS_BEFORE), announced + timedelta(DAYS_AFTER_8K)
    if form in OTHER_FORMS or form in PROSPECTUS_FORMS:
        return (
            announced - timedelta(DAYS_BEFORE),
            announced + timedelta(DAYS_AFTER_OTHER),
        )
    return None


def is_candidate(filing: dict, announced: date) -> bool:
    days = window(filing["form"], announced)
    return (
        days is not None and days[0] <= date.fromisoformat(filing["filed"]) <= days[1]
    )


def last_prospectus_only(filings: list[dict]) -> list[dict]:
    """The filings without the prospectuses, and the prospectus filed last."""
    others = [f for f in filings if f["form"] not in PROSPECTUS_FORMS]
    prospectuses = [f for f in filings if f["form"] in PROSPECTUS_FORMS]
    if not prospectuses:
        return others
    return others + [max(prospectuses, key=lambda f: (f["filed"], f["accession"]))]


def submissions_address(cik: str) -> str:
    return f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json"


def older_page_address(name: str) -> str:
    return f"https://data.sec.gov/submissions/{name}"


def primary_document_address(cik: str, accession: str, document: str) -> str:
    folder = accession.replace("-", "")
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{document}"


def filings_in(columns: dict) -> list[dict]:
    """The rows of one list of filings, which the SEC stores column by column."""
    return [
        {
            "accession": accession,
            "filed": filed,
            "form": form,
            "items": items,
            "primary_document": document,
        }
        for accession, filed, form, items, document in zip(
            columns["accessionNumber"],
            columns["filingDate"],
            columns["form"],
            columns["items"],
            columns["primaryDocument"],
        )
    ]


def fetch_json(client: SecClient, address: str) -> dict:
    response = client.fetch(address)
    if response.status != 200:
        raise RuntimeError(f"{address}: status {response.status}")
    return json.loads(response.body)


def company_filings(client: SecClient, cik: str, earliest: date) -> list[dict]:
    """The company's filings, with the older pages that reach back to `earliest`."""
    data = fetch_json(client, submissions_address(cik))
    filings = filings_in(data["filings"]["recent"])
    for page in data["filings"]["files"]:
        if date.fromisoformat(page["filingTo"]) >= earliest:
            filings += filings_in(fetch_json(client, older_page_address(page["name"])))
    return filings


def candidate_address(row: dict) -> str:
    if row["form"] in WHOLE_SUBMISSION_FORMS:
        return submission_address(row["cik"], row["accession"])
    return primary_document_address(
        row["cik"], row["accession"], row["primary_document"]
    )


def to_documents(row: dict, body: bytes) -> list[Document]:
    text = body.decode("utf-8", errors="replace")
    if row["form"] in WHOLE_SUBMISSION_FORMS:
        return split_submission(text)
    if row["primary_document"].lower().endswith((".htm", ".html")):
        text = html_to_text(text)
    return [Document(row["form"], row["primary_document"], text)]


def cached_candidate(row: dict) -> list[Document] | None:
    """The documents of a candidate from the cache, or None if not fetched."""
    path = path_in_cache(candidate_address(row))
    if not path.exists():
        return None
    return to_documents(row, path.read_bytes())


def searched_rows(
    deals: list[dict], ciks: dict[str, str], filings: dict[str, list[dict]]
) -> list[dict]:
    rows = []
    for deal in deals:
        announced = date.fromisoformat(deal["announced"])
        for party in parties(deal):
            cik = ciks[party]
            found = last_prospectus_only(
                [f for f in filings.get(cik, []) if is_candidate(f, announced)]
            )
            base = {
                "deal": deal["id"],
                "announced": deal["announced"],
                "party": party,
                "cik": cik,
            }
            if not found:
                rows.append(base | dict.fromkeys(SEARCHED_COLUMNS[4:], ""))
            for filing in sorted(found, key=lambda f: (f["filed"], f["accession"])):
                rows.append(
                    base
                    | filing
                    | {
                        "days_from_announced": (
                            date.fromisoformat(filing["filed"]) - announced
                        ).days
                    }
                )
    return rows


def main() -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2

    client = SecClient("coverage", contact_string)
    deals = read_ledger()
    ciks = {row["party"]: row["cik"] for row in read_ledger_parties()}

    # The earliest day any window of a company starts
    earliest = {}
    for deal in deals:
        start = date.fromisoformat(deal["announced"]) - timedelta(DAYS_BEFORE)
        for party in parties(deal):
            if ciks[party] != NO_CIK:
                earliest[ciks[party]] = min(earliest.get(ciks[party], start), start)

    filings = {
        cik: company_filings(client, cik, day) for cik, day in sorted(earliest.items())
    }
    rows = searched_rows(deals, ciks, filings)
    to_fetch = {row["accession"] for row in rows if row["accession"]}
    print(
        f"{len(filings)} companies, {client.requests_sent} requests for their lists, "
        f"{len(to_fetch)} candidate filings to fetch",
        flush=True,
    )

    TEXT_FOLDER.mkdir(parents=True, exist_ok=True)
    fetched = set()
    for row in rows:
        if not row["accession"] or row["accession"] in fetched:
            continue
        fetched.add(row["accession"])
        response = client.fetch(candidate_address(row))
        if response.status != 200:
            raise RuntimeError(f"{row['accession']}: status {response.status}")
        text = readable_text(row["accession"], to_documents(row, response.body))
        (TEXT_FOLDER / f"{row['accession']}.txt").write_text(text)

    with COVERAGE_SEARCHED_PATH.open("w", newline="") as file:
        writer = csv.DictWriter(file, SEARCHED_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(
        f"Run {client.run}: {len(deals)} deals, {len(filings)} companies, "
        f"{len(fetched)} candidate filings, {client.requests_sent} requests"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
