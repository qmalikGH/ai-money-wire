"""The numbers file of package 010, docs/earlier-numbers.md.

Usage:
    python -m earlier.report

Writes the file from files in earlier/data/: the lists that joined
(sources.csv), the merges (merges.csv), the sample and its check (sample.csv,
sample-checks.csv, quote-checks.csv) and the log of the requests to the SEC
(requests.csv); and from the merged deals, the table earlier_deals of the
database (spec 014), so it needs SUPABASE_URL. It reads nothing else and
sends nothing. Safe to run twice: it writes the same file from the same data.
"""

import csv
import sys
from collections import Counter
from pathlib import Path

from database.store import StoreError, open_store
from earlier.files import (
    CHECKS_PATH,
    LICENCE_ADDRESS,
    LISTS,
    MERGES_PATH,
    NUMBERS_PATH,
    PAGE_STARTS,
    QUOTES_PATH,
    REQUESTS_PATH,
    SAMPLE_PATH,
    SOURCES_PATH,
)
from source_check.report import percent, wilson_interval

AGREES = "agrees"
DIFFERS = "differs"
NO_FILING = "no filing found"
OUTCOMES = (AGREES, DIFFERS, NO_FILING)

# T17 of spec 010: the bands and what follows from each
BANDS = [
    (90, "90 % or more", "The page shows the earlier deals with this number."),
    (
        70,
        "70 % to 89 %",
        (
            "The page shows the earlier deals with this number. This file lists "
            "every difference."
        ),
    ),
    (
        0,
        "less than 70 %",
        "The earlier deals are not shown. Q decides how to go on.",
    ),
]

# The three things T17 compares, as the columns of sample-checks.csv name them
COMPARED = [
    ("companies_agree", "companies"),
    ("amount_agree", "amount"),
    ("date_agree", "date"),
]


def read_csv(path: Path) -> list[dict]:
    with Path(path).open(newline="") as file:
        return list(csv.DictReader(file))


def amount_text(amount_usd: str) -> str:
    """An amount in dollars as people read it: $14.2 billion, $240 million."""
    if not amount_usd:
        return "not stated"
    amount = float(amount_usd)
    if amount >= 1e9:
        number, unit = amount / 1e9, "billion"
    else:
        number, unit = amount / 1e6, "million"
    digits = f"{number:,.2f}".rstrip("0").rstrip(".")
    return f"${digits} {unit}"


def plain(value: str) -> str:
    """A value of a list in plain words: cloud_services becomes cloud services."""
    return value.replace("_", " ")


def companies_text(deal: dict) -> str:
    """Who is on which side, in the words of the list."""
    parts = []
    for column in ("provider", "buyer", "financiers"):
        if deal[column]:
            parts.append(f"{column}: {deal[column]}")
    return "; ".join(parts) or "not stated"


def what_differs(check: dict) -> list[str]:
    return [name for column, name in COMPARED if check[column] == "no"]


def t17(checks: list[dict]) -> dict:
    """The result of T17: how many deals with a filing agreed, and the band."""
    counts = Counter(check["outcome"] for check in checks)
    with_filing = counts[AGREES] + counts[DIFFERS]
    result = {
        "agrees": counts[AGREES],
        "differs": counts[DIFFERS],
        "no_filing": counts[NO_FILING],
        "with_filing": with_filing,
        "percent": round(100 * counts[AGREES] / with_filing) if with_filing else 0,
    }
    for lowest, band, follows in BANDS:
        # Compared without rounding, so 89.6 % stays in the band below 90 %
        if with_filing and 100 * counts[AGREES] >= lowest * with_filing:
            result["band"], result["follows"] = band, follows
            break
    else:
        result["band"], result["follows"] = BANDS[-1][1], BANDS[-1][2]
    result["shown"] = result["band"] != BANDS[-1][1]
    return result


def cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(cell(value) for value in row) + " |" for row in rows]
    return lines


def lists_part(sources: list[dict], deals: list[dict]) -> list[str]:
    earlier = Counter(deal["list"] for deal in deals)
    with_sec = Counter(deal["list"] for deal in deals if deal["sec_sources"])
    rows = []
    for source in sources:
        about = LISTS[source["list"]]
        rows.append(
            [
                f"[{about['name']}]({about['page']}), {about['keeper']}",
                f"[{source['licence']}]({LICENCE_ADDRESS})",
                source["read_at"][:10],
                str(source["deals"]),
                str(earlier[source["list"]]),
                str(with_sec[source["list"]]),
            ]
        )
    return [
        "## The lists",
        "",
        (
            "Each list that joined, as copied. The copy and the address it was read "
            "from are in `earlier/data/`."
        ),
        "",
        *table(
            [
                "List",
                "Licence",
                "Copied",
                "Deals in the copy",
                f"Announced before {PAGE_STARTS}",
                "Of these with a link to sec.gov",
            ],
            rows,
        ),
        "",
    ]


def merges_part(merges: list[dict], deals: list[dict]) -> list[str]:
    lines = ["## The merges", ""]
    if merges:
        lines += table(
            ["Ledger", "Tracker", "Why they are the same deal"],
            [[m["ledger_id"], m["tracker_id"], m["reason"]] for m in merges],
        )
    else:
        lines.append(
            "No deal of one list is the same deal as a deal of the other. "
            "Claude compared the rows by hand."
        )
    lines += [
        "",
        (
            f"So the table `earlier_deals` holds {len(deals)} deals: one row for "
            f"each deal announced before {PAGE_STARTS}, less {len(merges)} merges."
        ),
        "",
    ]
    return lines


def t17_part(result: dict) -> list[str]:
    low, high = wilson_interval(result["agrees"], result["with_filing"])
    return [
        "## T17: does the sample agree with the filings",
        "",
        (
            "A deal of the sample agrees when a filing at the SEC names the same "
            "companies, the same amount as the list (rounded as the list rounds it) "
            "and a date within 30 days of the list's. A deal for which no filing is "
            "found counts apart."
        ),
        "",
        *table(
            ["Outcome", "Deals"],
            [
                ["agrees", str(result["agrees"])],
                ["differs", str(result["differs"])],
                ["no filing found", str(result["no_filing"])],
            ],
        ),
        "",
        (
            f"**{result['agrees']} of the {result['with_filing']} deals with a filing "
            f"agreed: {result['percent']} %.** That is in the band "
            f"{result['band']}. {result['follows']}"
        ),
        "",
        (
            "20 deals show a gross problem of a list, not an exact share. The 95 % "
            f"interval of the share, by Wilson's formula as in package 001: "
            f"{percent(low)} to {percent(high)}."
        ),
        "",
    ]


def differences_part(checks: list[dict], deals: dict[str, dict]) -> list[str]:
    rows = []
    for check in checks:
        if check["outcome"] != DIFFERS:
            continue
        deal = deals[check["deal"]]
        rows.append(
            [
                check["order"],
                check["deal"],
                amount_text(deal["amount_usd"]),
                ", ".join(what_differs(check)),
                check["note"],
            ]
        )
    lines = ["## Every difference", ""]
    if rows:
        lines += table(["#", "Deal", "Amount in the list", "Differs", "Why"], rows)
    else:
        lines.append("No deal of the sample differs from its filing.")
    return [*lines, ""]


def sample_part(
    checks: list[dict], deals: dict[str, dict], quotes: dict[str, dict]
) -> list[str]:
    rows = []
    for check in checks:
        deal = deals[check["deal"]]
        filing = ""
        if check["accession"]:
            filing = f"[{check['form']} of {check['filed']}]({check['address']})"
        quote = quotes.get(check["deal"], {}).get("quote_found", "")
        rows.append(
            [
                check["order"],
                check["deal"],
                deal["list"],
                deal["announced"],
                amount_text(deal["amount_usd"]),
                check["outcome"],
                filing,
                quote,
            ]
        )
    return [
        "## The sample",
        "",
        (
            "The 20 deals drawn with the seed of the spec, in the order they were "
            "drawn. The quote of each filing, the three comparisons and the notes are "
            "in `earlier/data/sample-checks.csv`. A program found each quote word for "
            "word in its filing (`earlier/data/quote-checks.csv`)."
        ),
        "",
        *table(
            [
                "#",
                "Deal",
                "List",
                "Announced",
                "Amount in the list",
                "Outcome",
                "Filing",
                "Quote found",
            ],
            rows,
        ),
        "",
    ]


def requests_part(requests: list[dict]) -> list[str]:
    statuses = Counter(request["status"] for request in requests)
    hosts = Counter(request["host"] for request in requests)
    return [
        "## Requests to the SEC",
        "",
        f"{len(requests)} requests, at most 100 allowed. "
        + ", ".join(f"{count} to {host}" for host, count in sorted(hosts.items()))
        + ". Status: "
        + ", ".join(f"{count} × {status}" for status, count in sorted(statuses.items()))
        + ". The model was not asked.",
        "",
    ]


def numbers_text(
    store,
    sources_path: Path = SOURCES_PATH,
    merges_path: Path = MERGES_PATH,
    sample_path: Path = SAMPLE_PATH,
    checks_path: Path = CHECKS_PATH,
    quotes_path: Path = QUOTES_PATH,
    requests_path: Path = REQUESTS_PATH,
) -> str:
    deals = store.rows("earlier_deals")
    checks = read_csv(checks_path)
    sampled = [row["deal"] for row in read_csv(sample_path)]
    if [check["deal"] for check in checks] != sampled:
        raise SystemExit("sample-checks.csv does not hold the sample in its order.")
    by_deal = {deal["deal"]: deal for deal in deals}
    quotes = {row["deal"]: row for row in read_csv(quotes_path)}
    lines = [
        "# The numbers of the earlier deals",
        "",
        (
            "Written by `python -m earlier.report` from the files in `earlier/data/` "
            "and the table `earlier_deals`. "
            "Do not edit it by hand. Spec: `specs/010-earlier-deals-from-public-lists.md`. "
            "What the numbers mean: `docs/earlier.md`."
        ),
        "",
        *lists_part(read_csv(sources_path), deals),
        *merges_part(read_csv(merges_path), deals),
        *t17_part(t17(checks)),
        *differences_part(checks, by_deal),
        *sample_part(checks, by_deal, quotes),
        *requests_part(read_csv(requests_path)),
    ]
    return "\n".join(lines).rstrip("\n") + "\n"


def main() -> int:
    try:
        text = numbers_text(open_store())
    except StoreError as problem:
        print(f"{problem}. Nothing was written.", file=sys.stderr)
        return 1
    NUMBERS_PATH.write_text(text)
    print(f"written: {NUMBERS_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
