"""Writes docs/source-check-numbers.md from the data files of spec 001.

Usage:
    python -m source_check.report

Needs no network. The file holds no time of writing, so running the program
again without new data changes nothing (criterion 21).
"""

import math
from collections import Counter
from pathlib import Path

from source_check.check import LABELS_CLAUDE_PATH, LABELS_Q_PATH, read_csv
from source_check.crosscheck import (
    CROSSCHECK_PATH,
    ITEM_101_SEARCHES,
    found_by_search,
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

# The numbers from the idea paper (spec 001, question 1)
REPORTED = {"documents": 754, "filings": 637, "A": 71, "B": 153, "C": 395, "D": 18}

VARIANTS = [
    ("Phrase in quotes, with 8-K/A", "ai_phrase", True),
    ("Phrase in quotes, without 8-K/A", "ai_phrase", False),
    ("Without quotes, with 8-K/A", "ai_words", True),
    ("Without quotes, without 8-K/A", "ai_words", False),
]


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


def band_t3(agreements: int) -> str:
    if reliable(agreements):
        return "12 or more: Claude's labels are used for T1 and for question 2"
    return (
        "11 or fewer: the rule is not clear enough; T1 and question 2 are not reliable"
    )


def percent(value: float) -> str:
    return f"{100 * value:.1f} %"


def access_part(log: list[dict]) -> list[str]:
    counts = Counter((row["host"], row["status"]) for row in log)
    lines = [
        "## Access",
        "",
        (
            f"Requests from cloud sessions: {len(log)}, in "
            f"{len({row['run'] for row in log})} runs."
        ),
        "",
        "| Host | Status | Requests |",
        "|---|---|---|",
    ]
    for (host, status), count in sorted(counts.items()):
        lines.append(f"| {host} | {status} | {count} |")
    lines += ["", "The scheduled runs of the probe on GitHub are counted in step 3."]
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

    with_101 = {}
    for row in hits:
        if row["search"] in ITEM_101_SEARCHES and "1.01" in row["items"].split():
            with_101.setdefault(row["accession"], set()).add(row["search"])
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
    return "\n\n".join("\n".join(part) for part in parts) + "\n"


def write_report(path: Path = NUMBERS_PATH) -> None:
    path.write_text(build_report())


def main() -> int:
    write_report()
    print(f"Wrote {NUMBERS_PATH.relative_to(PACKAGE_FOLDER.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
