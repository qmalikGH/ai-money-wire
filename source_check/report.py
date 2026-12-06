"""Writes docs/source-check-numbers.md from the data files of spec 001.

Usage:
    python -m source_check.report

Needs no network. The file holds no time of writing, so running the program
again without new data changes nothing (criterion 21).
"""

import math
import statistics
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from source_check.check import (
    COVERAGE_PATH,
    LABELS_CLAUDE_PATH,
    LABELS_Q_PATH,
    read_csv,
)
from source_check.coverage import (
    COVERAGE_SEARCHED_PATH,
    DAYS_AFTER_8K,
    DAYS_AFTER_OTHER,
)
from source_check.crosscheck import (
    CROSSCHECK_PATH,
    ITEM_101_SEARCHES,
    found_by_search,
)
from source_check.ledger import LEDGER_PATH, LEDGER_SOURCE_PATH, read_ledger
from source_check.length import (
    CUTS,
    GROUP_A,
    GROUP_B_SAMPLE,
    ITEM_101_DAY,
    LENGTHS_PATH,
)
from source_check.probe_runs import (
    HOSTS,
    PROBE_RUNS_PATH,
    PROBE_SCHEDULE_PATH,
    all_answered_200,
    due_times,
)
from source_check.sample import (
    GROUP_SEARCH,
    LABELLING_SET_PATH,
    SEED,
    filings_of,
    group_of,
    read_hits,
)
from source_check.sec_client import LOG_PATH, PACKAGE_FOLDER

NUMBERS_PATH = PACKAGE_FOLDER.parent / "docs" / "source-check-numbers.md"
PRICES_PATH = PACKAGE_FOLDER / "data" / "prices.csv"

# The numbers from the idea paper (spec 001, question 1)
REPORTED = {"documents": 754, "filings": 637, "A": 71, "B": 153, "C": 395, "D": 18}

VARIANTS = [
    ("Phrase in quotes, with 8-K/A", "ai_phrase", True),
    ("Phrase in quotes, without 8-K/A", "ai_phrase", False),
    ("Without quotes, with 8-K/A", "ai_words", True),
    ("Without quotes, without 8-K/A", "ai_words", False),
]

# Spec 001, "Tokens and cost": tokens are characters divided by each of these.
# The cost uses the highest estimate, that is the smallest divisor.
TOKEN_DIVISORS = (4.0, 3.3, 2.8)
COST_DIVISOR = min(TOKEN_DIVISORS)
OUTPUT_TOKENS = (300, 2000)
LONG_FILING_TOKENS = 100_000

CUT_NAMES = {
    "main": "Main document",
    "main_and_ex99": "With press releases (EX-99)",
    "main_and_all_exhibits": "With all exhibits",
}


def wilson_interval(
    successes: int, trials: int, z: float = 1.96
) -> tuple[float, float]:
    """The 95 % interval for a share, by Wilson's formula."""
    if trials == 0:
        return 0.0, 1.0
    share = successes / trials
    divisor = 1 + z**2 / trials
    centre = (share + z**2 / (2 * trials)) / divisor
    half_width = (
        z * math.sqrt(share * (1 - share) / trials + z**2 / (4 * trials**2)) / divisor
    )
    return centre - half_width, centre + half_width


def band_t1(days: int) -> str:
    if days >= 14:
        return (
            "14 or more: item 1.01 alone carries a page that updates every filing day"
        )
    if days >= 6:
        return "6 to 13: the page says 'several times a week', or the source is widened first"
    return "5 or fewer: widening the source comes before the page"


def reliable(agreements: int) -> bool:
    """Threshold T3: are Claude's labels good enough for T1 and question 2?"""
    return agreements >= 12


def band_t2(share: float) -> str:
    if share >= 0.70:
        return "70 % or more: item 1.01 is the right first net"
    if share >= 0.40:
        return (
            "40 % to under 70 %: item 1.01 stays the first net, the page states the "
            "gap, and Phase 3 follows directly after Phase 1"
        )
    return (
        "under 40 %: item 1.01 is the wrong first net, and Phase 1 starts from the "
        "form and item with the largest share"
    )


def band_t3(agreements: int) -> str:
    if reliable(agreements):
        return "12 or more: Claude's labels are used for T1 and for question 2"
    return (
        "11 or fewer: the rule is not clear enough; T1 and question 2 are not reliable"
    )


def band_t4(share: float) -> str:
    if share >= 0.90:
        return "90 % or more: the scheduled run stays on GitHub Actions"
    if share >= 0.50:
        return (
            "50 % to under 90 %: GitHub Actions, with a second try later on the "
            "same day"
        )
    return "under 50 %: the scheduled run needs another home"


def percent(value: float) -> str:
    return f"{100 * value:.1f} %"


def access_part(log: list[dict]) -> list[str]:
    counts = Counter((row["host"], row["status"]) for row in log)
    lines = [
        "## Access",
        "",
        (
            f"Requests from cloud sessions: {len(log)}, in "
            f"{len({row['run'] for row in log})} runs. "
            f"{sum(row['status'] == '200' for row in log)} of them got status 200."
        ),
        "",
        "| Host | Status | Requests |",
        "|---|---|---|",
    ]
    for (host, status), count in sorted(counts.items()):
        lines.append(f"| {host} | {status} | {count} |")
    lines += [
        "",
        "The runs of the probe on GitHub are in the last part of this file.",
    ]
    return lines


def counts_part(hits: list[dict]) -> list[str]:
    lines = [
        "## Counts (question 1)",
        "",
        "Full-text search, form 8-K, filed from 2026-11-01 to 2026-11-30.",
        "",
        "| Variant | Documents | Filings | Group A | Group B | Group C | Group D |",
        "|---|---|---|---|---|---|---|",
        "| Reported | {documents} | {filings} | {A} | {B} | {C} | {D} |".format(
            **REPORTED
        ),
    ]
    for label, search, with_amendments in VARIANTS:
        documents = [
            row
            for row in hits
            if row["search"] == search and (with_amendments or row["form"] == "8-K")
        ]
        filings = filings_of(documents, search)
        groups = Counter(group_of(row["items"]) for row in filings.values())
        lines.append(
            f"| {label} | {len(documents)} | {len(filings)} | {groups['A']} | "
            f"{groups['B']} | {groups['C']} | {groups['D']} |"
        )

    with_101 = filings_with_item_101(hits)
    heading = sum("item_101_heading" in found for found in with_101.values())
    number = sum("item_101_number" in found for found in with_101.values())
    lines += [
        "",
        'The groups are made from the variant "Phrase in quotes, with 8-K/A".',
        "",
        (
            f"All 8-K filings with item 1.01, filed in November 2026: {len(with_101)}. "
            f'The search for "Entry into a Material Definitive Agreement" found {heading} '
            f'of them, the search for "Item 1.01" found {number}.'
        ),
    ]
    return lines


def filings_with_item_101(hits: list[dict]) -> dict[str, set[str]]:
    """Every 8-K filing with item 1.01 of the month, and the searches that found it."""
    with_101 = {}
    for row in hits:
        if row["search"] in ITEM_101_SEARCHES and "1.01" in row["items"].split():
            with_101.setdefault(row["accession"], set()).add(row["search"])
    return with_101


def crosscheck_part(rows: list[dict], hits: list[dict]) -> list[str]:
    day = rows[0]["day"]
    on_pages = {r["accession"] for r in rows if r["item_101_on_index_page"] == "yes"}
    # Taken from the search itself, so that a filing the search dates to this
    # day, but the daily index does not list, shows up as a difference as well
    by_search = found_by_search(hits, day)
    missed = sorted(on_pages - by_search)
    wrong = sorted(by_search - on_pages)
    missed_share = len(missed) / len(on_pages) if on_pages else 0.0
    verdict = (
        "more than one in ten: the count for the month is a lower bound"
        if missed_share > 0.1
        else "not more than one in ten: the count for the month stands"
    )
    return [
        "## Cross-check of one day (criterion 10)",
        "",
        (
            f"Day: {day}, drawn with the seed {SEED}. 8-K and 8-K/A filings that day "
            f"in the daily index: {len(rows)}."
        ),
        "",
        "| Filings with item 1.01 | Count |",
        "|---|---|",
        f"| On their own index pages | {len(on_pages)} |",
        f"| Found by the search | {len(by_search)} |",
        "",
        f"Missed by the search: {', '.join(missed) or 'none'}.",
        (
            f"Found by the search, but no item 1.01 on the index page: "
            f"{', '.join(wrong) or 'none'}."
        ),
        (
            f"Share missed: {len(missed)} of {len(on_pages)} ({percent(missed_share)}), "
            f"{verdict}."
        ),
    ]


def labels_part(
    labelling: list[dict], labels: list[dict], filing_days: int, is_reliable: bool
) -> list[str]:
    by_accession = {row["accession"]: row for row in labelling}
    lines = ["## Labels (question 2)", ""]
    if not is_reliable:
        lines += [
            (
                "Not reliable: Q and Claude gave the same label to 11 or fewer of "
                "Q's 15 filings (threshold T3). The shares below and the band of T1 "
                "are reported as not reliable."
            ),
            "",
        ]
    lines += [
        (
            "| Group | Labelled | yes | borderline | no | Share yes | 95 % interval | "
            "Share yes or borderline | 95 % interval |"
        ),
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for group in ("A", "B"):
        rows = [r for r in labels if by_accession[r["accession"]]["group"] == group]
        count = Counter(r["label"] for r in rows)
        yes, either = count["yes"], count["yes"] + count["borderline"]
        low, high = wilson_interval(yes, len(rows))
        low_e, high_e = wilson_interval(either, len(rows))
        lines.append(
            f"| {group} | {len(rows)} | {yes} | {count['borderline']} | {count['no']} | "
            f"{percent(yes / len(rows))} | {percent(low)} to {percent(high)} | "
            f"{percent(either / len(rows))} | {percent(low_e)} to {percent(high_e)} |"
        )

    days_yes = days_with(labels, by_accession, {"yes"})
    days_either = days_with(labels, by_accession, {"yes", "borderline"})
    lines += [
        "",
        f"Filing days with at least one 'yes' in group A: {days_yes} of {filing_days}.",
        f"Threshold T1: {band_t1(days_yes)}.",
        (
            f"Filing days with at least one 'yes' or 'borderline' in group A: "
            f"{days_either} of {filing_days}."
        ),
    ]
    return lines


def days_with(labels: list[dict], by_accession: dict, wanted: set[str]) -> int:
    return len(
        {
            by_accession[r["accession"]]["filed"]
            for r in labels
            if r["label"] in wanted and by_accession[r["accession"]]["group"] == "A"
        }
    )


def agreements(labels: list[dict], q_labels: list[dict]) -> int:
    """How many of Q's filings got the same label from Q and from Claude."""
    claude = {row["accession"]: row["label"] for row in labels}
    return sum(claude[row["accession"]] == row["label"] for row in q_labels)


def agreement_part(labels: list[dict], q_labels: list[dict] | None) -> list[str]:
    lines = ["## Agreement with Q (threshold T3)", ""]
    if q_labels is None:
        return lines + ["Q's labels are not in yet."]
    same = agreements(labels, q_labels)
    low, high = wilson_interval(same, len(q_labels))
    return lines + [
        (
            f"Same label from Q and Claude: {same} of {len(q_labels)} "
            f"(95 % interval {percent(low)} to {percent(high)})."
        ),
        f"Threshold T3: {band_t3(same)}.",
    ]


def ninetieth_percentile(values: list[int]) -> int:
    """By nearest rank: nine of ten values are this large or smaller."""
    ordered = sorted(values)
    return ordered[math.ceil(0.9 * len(ordered)) - 1]


def cost_of_one(characters: int, output_tokens: int, price: dict) -> float:
    """Dollars to read one filing, with tokens at the highest estimate."""
    input_tokens = characters / COST_DIVISOR
    input_price = float(price["input_usd_per_million_tokens"])
    output_price = float(price["output_usd_per_million_tokens"])
    # Haiku 5.5 costs more for a prompt above 100,000 tokens, input and output
    long_from = price["long_prompt_above_tokens"]
    if long_from and input_tokens > int(long_from):
        input_price = float(price["input_usd_per_million_tokens_long"])
        output_price = float(price["output_usd_per_million_tokens_long"])
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000


def three_estimates(characters: float) -> str:
    return " / ".join(f"{characters / divisor:,.0f}" for divisor in TOKEN_DIVISORS)


def costs(rows: list[dict], cut: str, output_tokens: int, price: dict) -> list[float]:
    return [cost_of_one(int(row[cut]), output_tokens, price) for row in rows]


def length_part(
    rows: list[dict], prices: list[dict], day: str, month_count: int
) -> list[str]:
    sets = {
        "Group A": [r for r in rows if r["set"] == GROUP_A],
        "Group B, sample": [r for r in rows if r["set"] == GROUP_B_SAMPLE],
        f"Item 1.01 on {day}": [r for r in rows if r["set"] == ITEM_101_DAY],
    }
    return (
        [
            "## Length and cost (question 5)",
            "",
            (
                "Characters of plain text per filing. Group A and the sample of "
                "group B are the labelled filings. The third set is every 8-K filing "
                f"with item 1.01 of {day}, the day of the cross-check."
            ),
            "",
        ]
        + characters_table(sets)
        + [""]
        + tokens_table(sets)
        + [""]
        + prices_table(prices)
        + [""]
        + cost_table(
            prices, sets["Group A"], sets[f"Item 1.01 on {day}"], day, month_count
        )
    )


def characters_table(sets: dict[str, list[dict]]) -> list[str]:
    lines = [
        "| Filings | Cut | Count | Median | 90th percentile | Maximum |",
        "|---|---|---|---|---|---|",
    ]
    for label, rows in sets.items():
        for cut in CUTS:
            values = [int(row[cut]) for row in rows]
            lines.append(
                f"| {label} | {CUT_NAMES[cut]} | {len(values)} | "
                f"{statistics.median(values):,.0f} | "
                f"{ninetieth_percentile(values):,} | {max(values):,} |"
            )
    return lines


def tokens_table(sets: dict[str, list[dict]]) -> list[str]:
    divisors = " / ".join(str(divisor) for divisor in TOKEN_DIVISORS)
    lines = [
        (
            f"Tokens, estimated as characters divided by {divisors}. Each cell gives "
            "the three estimates in this order."
        ),
        "",
        (
            "| Filings | Cut | Median | 90th percentile | Maximum | "
            f"Filings above {LONG_FILING_TOKENS:,} tokens |"
        ),
        "|---|---|---|---|---|---|",
    ]
    for label, rows in sets.items():
        for cut in CUTS:
            values = [int(row[cut]) for row in rows]
            above = " / ".join(
                str(sum(value / divisor > LONG_FILING_TOKENS for value in values))
                for divisor in TOKEN_DIVISORS
            )
            lines.append(
                f"| {label} | {CUT_NAMES[cut]} | "
                f"{three_estimates(statistics.median(values))} | "
                f"{three_estimates(ninetieth_percentile(values))} | "
                f"{three_estimates(max(values))} | {above} |"
            )
    return lines


def prices_table(prices: list[dict]) -> list[str]:
    lines = [
        "Prices in dollars per million tokens:",
        "",
        "| Model | Input | Output | Prompts above | Input above | Output above | As of |",
        "|---|---|---|---|---|---|---|",
    ]
    for price in prices:
        above = price["long_prompt_above_tokens"]
        above = f"{int(above):,} tokens" if above else "-"
        lines.append(
            f"| {price['model']} | {price['input_usd_per_million_tokens']} | "
            f"{price['output_usd_per_million_tokens']} | {above} | "
            f"{price['input_usd_per_million_tokens_long'] or '-'} | "
            f"{price['output_usd_per_million_tokens_long'] or '-'} | {price['as_of']} |"
        )
    return lines


def cost_table(
    prices: list[dict],
    group_a: list[dict],
    day_rows: list[dict],
    day: str,
    month_count: int,
) -> list[str]:
    columns = [
        f"{volume} filings, {output:,} out"
        for volume in (len(group_a), month_count)
        for output in OUTPUT_TOKENS
    ]
    lines = [
        (
            "Cost of one month in dollars, with tokens at the highest estimate "
            f"(characters / {COST_DIVISOR}). {len(group_a)} filings: the sum over the "
            f"filings of group A. {month_count} filings: all 8-K filings with item "
            f"1.01 of the month, as the mean of the {len(day_rows)} filings of {day} "
            f"times {month_count}. Each filing is priced on its own, so a long filing "
            "is priced at the higher Haiku price. Only the text of the filings "
            "counts: no instructions to the model, no caching, and no discount for "
            "the Batch API."
        ),
        "",
        "| Model | Cut | " + " | ".join(columns) + " |",
        "|---|---|" + "---|" * len(columns),
    ]
    for price in prices:
        for cut in CUTS:
            cells = [sum(costs(group_a, cut, out, price)) for out in OUTPUT_TOKENS]
            cells += [
                month_count * statistics.mean(costs(day_rows, cut, out, price))
                for out in OUTPUT_TOKENS
            ]
            lines.append(
                f"| {price['model']} | {CUT_NAMES[cut]} | "
                + " | ".join(f"{cell:,.2f}" for cell in cells)
                + " |"
            )
    return lines


OUTCOME_NAMES = {
    "1": "1: an 8-K with item 1.01 reports the deal",
    "2": "2: an 8-K without item 1.01 reports it",
    "3": "3: another form reports it",
    "4": "4: a party files with the SEC, no filing found",
    "5": "5: no party files with the SEC",
}


def coverage_part(
    deals: list[dict], source: dict, searched: list[dict], coverage: list[dict]
) -> list[str]:
    read_day = date.fromisoformat(source["read_at"][:10])
    count = Counter(row["outcome"] for row in coverage)
    total = len(coverage)
    lines = [
        "## Coverage of the ledger (question 3)",
        "",
        (
            f"Ledger: {source['address']}, read on {read_day}. The file states the "
            f"licence {source['licence']} and the update day {source['updated']}. "
            f"Deals: {source['deals']}, announced from "
            f"{min(d['announced'] for d in deals)} to "
            f"{max(d['announced'] for d in deals)}."
        ),
        "",
        "| Outcome | Deals | Share |",
        "|---|---|---|",
    ]
    for outcome, name in OUTCOME_NAMES.items():
        lines.append(
            f"| {name} | {count[outcome]} | {percent(count[outcome] / total)} |"
        )

    share = count["1"] / total
    up_to_4 = sum(count[outcome] for outcome in "1234")
    reported = [row for row in coverage if row["outcome"] in ("1", "2", "3")]
    lines += [
        "",
        f"Threshold T2, outcome 1 of all deals: {percent(share)}. Band: {band_t2(share)}.",
        (
            f"Outcome 1 among the deals with outcome 1 to 4: {count['1']} of {up_to_4} "
            f"({percent(count['1'] / up_to_4)})."
        ),
        (
            f'Deals with outcome 1 to 3 marked "party not named": '
            f"{sum(row['party_not_named'] == 'yes' for row in reported)} of "
            f"{len(reported)}."
        ),
        "",
        "Where the reporting filing carries the deal, for outcomes 1 to 3:",
        "",
        "| Outcome | Form | Item under which the deal stands | Deals |",
        "|---|---|---|---|",
    ]
    places = Counter(
        (row["outcome"], row["form"], row["item_of_the_deal"] or "-")
        for row in reported
    )
    for (outcome, form, item), number in sorted(places.items()):
        lines.append(f"| {outcome} | {form} | {item} | {number} |")

    with_candidates = {row["deal"] for row in searched if row["accession"]}
    outcome_4 = [row["deal"] for row in coverage if row["outcome"] == "4"]
    by_id = {deal["id"]: deal for deal in deals}
    cited_sec = [deal for deal in deals if deal["sources"]]
    cited_count = Counter(
        row["outcome"] for row in coverage if by_id[row["deal"]]["sources"]
    )
    open_8k = [d for d in deals if is_open(d, DAYS_AFTER_8K, read_day)]
    open_other = [d for d in deals if is_open(d, DAYS_AFTER_OTHER, read_day)]
    outcome_by_deal = {row["deal"]: row["outcome"] for row in coverage}
    lines += [
        "",
        (
            f"Deals with outcome 4 where no party filed any of the forms searched in "
            f"the window: {sum(deal not in with_candidates for deal in outcome_4)} of "
            f"{len(outcome_4)}."
        ),
        (
            f"Deals whose ledger entry cites a document at sec.gov: {len(cited_sec)}. "
            "Their outcomes: "
            + ", ".join(f"{o}: {cited_count[o]}" for o in sorted(OUTCOME_NAMES))
            + "."
        ),
        (
            f"Windows still open on the day the ledger was read: the 30 days for an "
            f"8-K for {len(open_8k)} deals, the 120 days for other forms for "
            f"{len(open_other)} deals. Of the latter, "
            f"{sum(outcome_by_deal[d['id']] == '4' for d in open_other)} have "
            "outcome 4 so far."
        ),
    ]
    return lines


def is_open(deal: dict, days_after: int, read_day: date) -> bool:
    return date.fromisoformat(deal["announced"]) + timedelta(days_after) > read_day


def status_table(rows: list[dict]) -> list[str]:
    statuses = Counter((host, row[host] or "-") for row in rows for host in HOSTS)
    lines = ["| Host | Status | Runs |", "|---|---|---|"]
    for (host, status), count in sorted(statuses.items()):
        lines.append(f"| {host} | {status} | {count} |")
    return lines


def probe_part(runs: list[dict] | None, schedule: list[dict] | None) -> list[str]:
    # The last part of the file, so that adding it moves no line above it
    lines = [
        "## The probe on GitHub (question 4)",
        "",
        (
            "Each run sent one request to each of the three SEC hosts. A push of "
            "the workflow file to a branch other than main started a test run. "
            "Threshold T4 counts only the runs that the schedule on main started "
            "(criterion 7)."
        ),
        "",
    ]
    if runs is None or schedule is None:
        return lines + ["The runs are counted when the probe has ended."]

    tests = [row for row in runs if row["event"] == "push"]
    scheduled = [row for row in runs if row["event"] == "schedule"]
    due = due_times(schedule)
    lines += [
        (
            f"Test runs started by a push: {len(tests)}. All three hosts answered "
            f"200 in {sum(all_answered_200(row) for row in tests)} of them."
        ),
        "",
        *status_table(tests),
        "",
        (
            f"Times at which the schedule on main was due to start the probe: "
            f"{len(due)}, from the cron lines in force from "
            f"{min(row['in_force_from'] for row in schedule)} to {max(row['in_force_until'] for row in schedule)}."
        ),
        "",
        "| Due at | Cron line |",
        "|---|---|",
        *(f"| {row['due_at']} | `{row['cron']}` |" for row in due),
        "",
        f"Runs started by the schedule: {len(scheduled)}.",
    ]
    if not scheduled:
        return lines + [
            "",
            "Threshold T4 is not measured: the schedule started none of the runs.",
        ]

    conclusions = Counter(row["conclusion"] for row in scheduled)
    green = sum(all_answered_200(row) for row in scheduled)
    share = green / len(scheduled)
    return lines + [
        (
            f"The first at {scheduled[0]['started_at']}, the last at "
            f"{scheduled[-1]['started_at']}. Conclusions on GitHub: "
            + ", ".join(
                f"{name} {count}" for name, count in sorted(conclusions.items())
            )
            + "."
        ),
        "",
        *status_table(scheduled),
        "",
        (
            f"All three hosts answered 200 in {green} of {len(scheduled)} runs "
            f"({percent(share)})."
        ),
        f"Threshold T4: {band_t4(share)}.",
    ]


def build_report() -> str:
    hits = read_hits()
    parts = [
        [
            "# Source check: the numbers",
            "",
            (
                "Written by `python -m source_check.report` from the files in "
                "`source_check/data/`. Not edited by hand."
            ),
        ],
        access_part(read_csv(LOG_PATH)),
        counts_part(hits),
        crosscheck_part(read_csv(CROSSCHECK_PATH), hits),
    ]
    if LABELS_CLAUDE_PATH.exists():
        labelling = read_csv(LABELLING_SET_PATH)
        labels = read_csv(LABELS_CLAUDE_PATH)
        q_labels = read_csv(LABELS_Q_PATH) if LABELS_Q_PATH.exists() else None
        filing_days = len(
            {row["filed"] for row in filings_of(hits, GROUP_SEARCH).values()}
        )
        # Until Q's labels are in, nothing is known about T3 yet
        is_reliable = q_labels is None or reliable(agreements(labels, q_labels))
        parts += [
            labels_part(labelling, labels, filing_days, is_reliable),
            agreement_part(labels, q_labels),
        ]
    if COVERAGE_PATH.exists():
        parts.append(
            coverage_part(
                read_ledger(LEDGER_PATH),
                read_csv(LEDGER_SOURCE_PATH)[0],
                read_csv(COVERAGE_SEARCHED_PATH),
                read_csv(COVERAGE_PATH),
            )
        )
    if LENGTHS_PATH.exists():
        parts.append(
            length_part(
                read_csv(LENGTHS_PATH),
                read_csv(PRICES_PATH),
                read_csv(CROSSCHECK_PATH)[0]["day"],
                len(filings_with_item_101(hits)),
            )
        )
    parts.append(
        probe_part(
            read_csv(PROBE_RUNS_PATH) if PROBE_RUNS_PATH.exists() else None,
            read_csv(PROBE_SCHEDULE_PATH) if PROBE_SCHEDULE_PATH.exists() else None,
        )
    )
    return "\n\n".join("\n".join(part) for part in parts) + "\n"


def write_report(path: Path = NUMBERS_PATH) -> None:
    path.write_text(build_report())


def main() -> int:
    write_report()
    print(f"Wrote {NUMBERS_PATH.relative_to(PACKAGE_FOLDER.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
