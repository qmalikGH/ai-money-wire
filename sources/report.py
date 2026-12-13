"""The numbers file of package 011, docs/sources-numbers.md.

Usage:
    python -m sources.report

Writes the file from files in this repository: T18 (sources/data/t18.csv),
the filings and answers of the back-fill (collector/data, extraction/data),
the cost of each form in the rows of the back-fill in daily/data/runs.csv,
the count of November 2026 (sources/data/november.csv), Claude's reading of
the new rows (sources/data/reading-list.csv, sources/data/claude-labels.csv)
and the requests to the SEC. It sends nothing. Safe to run twice.
"""

import csv
import statistics
import sys
from collections import Counter
from pathlib import Path

from collector.files import DATA_FOLDER as COLLECTOR_DATA_FOLDER
from collector.files import NOTHING_KEPT
from daily.files import RUN_LOG_PATH as DAILY_RUN_LOG_PATH
from daily.run import MODEL
from extraction.files import INSTRUCTIONS_PATH, answer_cost, checksum
from fields.files import DATA_FOLDER as FIELDS_DATA_FOLDER
from page.build import read_answers, read_filings
from sources.files import (
    CLAUDE_LABELS_PATH,
    NOVEMBER_PATH,
    REQUESTS_PATH,
    T18_PATH,
)
from sources.filter import MAX_CHARACTERS
from sources.reading import GROUP_NO, GROUP_SHOWN, READING_PATH
from sources.t18 import band as t18_band

NUMBERS_PATH = Path("docs/sources-numbers.md")
FIRST_DAY = "2026-12-01"
FORMS = ("8-K", "6-K", "10-Q")
NEW_FORMS = ("6-K", "10-Q")
COST_COLUMN = {"8-K": "cost_8k", "6-K": "cost_6k", "10-Q": "cost_10q"}
LABELS = ("yes", "borderline", "no", "failed")


def read_csv(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    with Path(path).open(newline="") as file:
        return list(csv.DictReader(file))


def table(header: list[str], rows: list[list]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return lines + [""]


def base(form: str) -> str:
    return form.removesuffix("/A")


def dollars(value: float) -> str:
    return f"{value:.2f}"


def backfill_runs(daily_runs: list[dict]) -> list[dict]:
    """The rows of the back-fill in the daily run's log: they start at 2026-12-01."""
    return [row for row in daily_runs if row["first_day"] == FIRST_DAY]


# T18


def t18_part(rows: list[dict]) -> list[str]:
    kept = sum(row["quote_kept"] == "yes" for row in rows)
    lines = [
        "## T18: does the filter keep the deals",
        "",
        (
            "The filter ran on the main document of each 10-Q of package 001 that "
            "holds one of its 7 quotes from a 10-Q. A quote counts as kept if it "
            "stands word for word in the kept paragraphs."
        ),
        "",
        *table(
            [
                "Deal of the ledger",
                "Filing",
                "Characters of the main document",
                "Characters kept",
                "Quote kept",
            ],
            [
                [
                    row["deal"],
                    row["accession"],
                    f"{int(row['main_characters']):,}",
                    f"{int(row['kept_characters']):,}",
                    row["quote_kept"],
                ]
                for row in rows
            ],
        ),
        f'**T18: {kept} of {len(rows)} quotes kept, band "{t18_band(kept)}".**',
        "",
    ]
    if kept >= 6:
        lines += ["What follows: the run reads 10-Qs through the filter.", ""]
    else:
        lines += ["What follows: the run reads no 10-Q. Q decides how to go on.", ""]
    return lines


# The back-fill


def backfill_part(filings: list[dict], answers: dict[str, dict], last_day: str):
    lines = [
        "## The back-fill",
        "",
        (
            f"Every filing of the forms below from {FIRST_DAY} to {last_day}, as "
            "the Collector stored it, and the model's answer. An amendment counts "
            "with its form. The 8-Ks were collected and answered before spec 011. "
            "Nothing kept: a 10-Q, or a 6-K longer than the filter's limit, of "
            "which the filter kept no paragraph, so the model was not asked."
        ),
        "",
    ]
    rows = []
    for form in FORMS:
        of_form = [f for f in filings if base(f["form"]) == form]
        fetched = sum(f["status"] == "fetched" for f in of_form)
        nothing_kept = sum(f["status"] == NOTHING_KEPT for f in of_form)
        labels = Counter()
        for filing in of_form:
            if filing["status"] != "fetched":
                continue
            answer = answers.get(filing["accession"])
            if answer is None:
                labels["no answer"] += 1
            elif answer["status"] != "answered":
                labels["failed"] += 1
            else:
                labels[answer["label"]] += 1
        rows.append(
            [form, len(of_form), fetched, nothing_kept]
            + [len(of_form) - fetched - nothing_kept]
            + [labels[label] for label in LABELS]
            + [labels["no answer"]]
        )
    lines += table(
        [
            "Form",
            "Filings",
            "Fetched",
            "Nothing kept",
            "Failed",
            "yes",
            "borderline",
            "no",
            "Answer failed",
            "No answer",
        ],
        rows,
    )
    return lines


def filter_part(filings: list[dict]) -> list[str]:
    tens = [
        f for f in filings if base(f["form"]) == "10-Q" and f["status"] == "fetched"
    ]
    if not tens:
        return []
    whole = [int(f["main_characters"]) for f in tens]
    kept = [int(f["characters"]) for f in tens]
    at_limit = sum(k > MAX_CHARACTERS - 1_000 for k in kept)
    return [
        "## What the filter kept of the 10-Qs",
        "",
        *table(
            [
                "10-Qs fetched",
                "Median characters of the main document",
                "Median characters kept",
                "Kept of all characters",
                f"Within 1,000 characters of the limit of {MAX_CHARACTERS:,}",
            ],
            [
                [
                    len(tens),
                    f"{statistics.median(whole):,.0f}",
                    f"{statistics.median(kept):,.0f}",
                    f"{100 * sum(kept) / sum(whole):.1f} %",
                    at_limit,
                ]
            ],
        ),
    ]


# T19


def t19_part(
    filings: list[dict],
    answers: dict[str, dict],
    runs: list[dict],
    november: list[dict],
) -> list[str]:
    answered = Counter(base(f["form"]) for f in filings if f["accession"] in answers)
    cost = {
        form: sum(float(row[COST_COLUMN[form]] or 0) for row in runs) for form in FORMS
    }
    in_november = {form: sum(int(row[form]) for row in november) for form in FORMS}
    per_filing = {
        form: cost[form] / answered[form] if answered[form] else 0.0 for form in FORMS
    }
    month = {form: per_filing[form] * in_november[form] for form in NEW_FORMS}
    lines = [
        "## T19: the running cost",
        "",
        (
            "The cost of each form in the back-fill, labels and fields together, "
            "from the rows of the back-fill in `daily/data/runs.csv`, per filing "
            "with an answer. Times the filings of the form in November 2026, the "
            "busiest month known, from the SEC's daily indexes "
            "(`sources/data/november.csv`). The checks for names are not split by "
            "form and are not in it."
        ),
        "",
        *table(
            [
                "Form",
                "Answered in the back-fill",
                "Dollars in the back-fill",
                "Dollars per filing",
                "Filings in November 2026",
                "Dollars for such a month",
            ],
            [
                [
                    form,
                    answered[form],
                    dollars(cost[form]),
                    f"{per_filing[form]:.5f}",
                    f"{in_november[form]:,}",
                    dollars(month[form]),
                ]
                for form in NEW_FORMS
            ],
        ),
        (
            f"**T19: the 6-K and the 10-Q in a month like November 2026: about "
            f"{dollars(sum(month.values()))} dollars.**"
        ),
        "",
        (
            "T19 decides nothing (spec 011): both forms join the daily run. After "
            "January 2027, the first calendar month with the new forms, Claude "
            "reads the cost of each form in the daily run's log and tells Q."
        ),
        "",
        f"November 2026 had {len(november)} filing days.",
        "",
    ]
    return lines


# Long 6-Ks, decided by Q after T19


def cost_by_accession(rows: list[dict], batch: bool) -> Counter:
    """Dollars of each filing from the tokens of its answers."""
    cost = Counter()
    for row in rows:
        if row["tokens_in"]:
            cost[row["accession"]] += answer_cost(
                row["model"], int(row["tokens_in"]), int(row["tokens_out"]), batch
            )
    return cost


def long_6k_part(
    filings: list[dict], answer_rows: list[dict], field_rows: list[dict], november
) -> list[str]:
    cost = cost_by_accession(answer_rows, batch=True)
    cost.update(cost_by_accession(field_rows, batch=False))
    sixes = [
        f for f in filings if base(f["form"]) == "6-K" and f["status"] == "fetched"
    ]
    read_whole = [
        f
        for f in sixes
        if not f["main_characters"] and int(f["characters"]) > MAX_CHARACTERS
    ]
    spent = sum(cost[f["accession"]] for f in sixes)
    spent_long = sum(cost[f["accession"]] for f in read_whole)
    with_filter = (
        spent
        - spent_long
        + sum(
            cost[f["accession"]] * MAX_CHARACTERS / int(f["characters"])
            for f in read_whole
        )
    )
    per_filing = with_filter / len(sixes) if sixes else 0.0
    in_november = sum(int(row["6-K"]) for row in november)
    month = per_filing * in_november
    tens = [f for f in filings if base(f["form"]) == "10-Q" and f["accession"] in cost]
    ten_month = (
        sum(cost[f["accession"]] for f in tens)
        / len(tens)
        * sum(int(row["10-Q"]) for row in november)
        if tens
        else 0.0
    )
    return [
        "## After T19: long 6-Ks through the filter",
        "",
        (
            "Q decided on 2026-12-13: a 6-K whose cut holds more than "
            f"{MAX_CHARACTERS:,} characters goes through the filter of the 10-Q. "
            f"The back-fill read {len(read_whole)} such 6-Ks whole, for "
            f"{dollars(spent_long)} of the {dollars(spent)} dollars of the "
            f"{len(sixes)} 6-Ks it fetched (labels and fields, from the tokens in "
            "`extraction/data` and `fields/data`). An estimate with the filter: a "
            "long 6-K costs at most its cost times "
            f"{MAX_CHARACTERS:,} / its characters. Then a 6-K costs about "
            f"{per_filing:.5f} dollars, {dollars(month)} dollars in a month like "
            "November 2026. The 10-Q as in T19, per filing from the tokens: "
            f"{dollars(ten_month)} dollars."
        ),
        "",
        (
            "**After T19: the 6-K with long 6-Ks through the filter and the 10-Q "
            "in a month like November 2026: about "
            f"{dollars(month + ten_month)} dollars.**"
        ),
        "",
    ]


# Claude's reading


def reading_part(reading: list[dict], claude: dict[str, dict]) -> list[str]:
    lines = [
        "## Claude reads the new rows",
        "",
        (
            "Claude labelled every 6-K and 10-Q of the back-fill that the model "
            'labelled "yes" or "borderline", and 20 drawn answers "no" whose cut '
            "holds an AI word, under the rule in `docs/ai-deal-rule.md`. No "
            "threshold: the model was measured on 8-Ks only."
        ),
        "",
    ]
    for group in (GROUP_SHOWN, GROUP_NO):
        rows = [row for row in reading if row["group"] == group]
        same = sum(
            claude.get(r["accession"], {}).get("label") == r["model_label"]
            for r in rows
        )
        lines += [
            f"### {group[0].upper()}{group[1:]}",
            "",
            f"Claude gives the model's label to {same} of {len(rows)}.",
            "",
            *table(
                [
                    "Filing",
                    "Form",
                    "Filing day",
                    "Company",
                    "Model",
                    "Claude",
                    "Claude's note",
                ],
                [
                    [
                        r["accession"],
                        r["form"],
                        r["day"],
                        r["company"],
                        r["model_label"],
                        claude.get(r["accession"], {}).get("label", "not labelled"),
                        claude.get(r["accession"], {}).get("note", ""),
                    ]
                    for r in rows
                ],
            ),
        ]
    return lines


# Requests


def requests_part(requests: list[dict], runs: list[dict]) -> list[str]:
    statuses = Counter(row["status"] for row in requests)
    backfill = sum(int(row["sec_requests"]) for row in runs)
    return [
        "## The requests to the SEC",
        "",
        (
            f"T18 and the count of November: {len(requests)} requests, "
            f"status {', '.join(f'{s}: {n}' for s, n in sorted(statuses.items()))}, "
            "logged in `sources/data/requests.csv`. The back-fill: "
            f"{backfill} requests, logged in `collector/data` and `extraction/data`. "
            f"In all {len(requests) + backfill} of the 4,000 the spec allows."
        ),
        "",
    ]


def field_rows() -> list[dict]:
    """The answers of the second request, every month."""
    return [
        row
        for path in sorted(FIELDS_DATA_FOLDER.glob("fields-*.csv"))
        for row in read_csv(path)
    ]


def numbers_text() -> str:
    all_filings = read_filings(COLLECTOR_DATA_FOLDER)
    runs = backfill_runs(read_csv(DAILY_RUN_LOG_PATH))
    last_day = max((row["last_day"] for row in runs), default=FIRST_DAY)
    filings = sorted(
        (f for f in all_filings.values() if FIRST_DAY <= f["day"] <= last_day),
        key=lambda f: (f["day"], f["accession"]),
    )
    answers = {
        row["accession"]: row
        for row in read_answers(MODEL, checksum(INSTRUCTIONS_PATH.read_text()))
    }
    claude = {row["accession"]: row for row in read_csv(CLAUDE_LABELS_PATH)}
    lines = [
        "# The numbers of the 6-K and the 10-Q",
        "",
        (
            "Written by `python -m sources.report` from files in this repository. "
            "Do not edit it by hand. Spec: `specs/011-more-sources.md`. What the "
            "numbers mean: `docs/sources.md`."
        ),
        "",
        *t18_part(read_csv(T18_PATH)),
        *backfill_part(filings, answers, last_day),
        *filter_part(filings),
        *t19_part(filings, answers, runs, read_csv(NOVEMBER_PATH)),
        *long_6k_part(
            filings,
            list(answers.values()),
            field_rows(),
            read_csv(NOVEMBER_PATH),
        ),
        *reading_part(read_csv(READING_PATH), claude),
        *requests_part(read_csv(REQUESTS_PATH), runs),
    ]
    return "\n".join(lines).rstrip("\n") + "\n"


def main() -> int:
    NUMBERS_PATH.write_text(numbers_text())
    print(f"written: {NUMBERS_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
