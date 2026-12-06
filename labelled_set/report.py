"""Writes docs/labelled-set-numbers.md from the data files of spec 002.

Usage:
    python -m labelled_set.report

Needs no network and no fetched filing. The file holds no time of writing, so
running the program again without new data changes nothing (criterion 10).
"""

import statistics
import sys
from collections import Counter
from pathlib import Path

from labelled_set.files import (
    CUT_PATH,
    LABELS_CLAUDE_PATH,
    LABELS_Q_PATH,
    SET_PATH,
    SOURCE_PATH,
    read_rows,
)
from source_check.report import (
    COST_DIVISOR,
    cost_of_one,
    ninetieth_percentile,
    percent,
    wilson_interval,
)

NUMBERS_PATH = Path("docs") / "labelled-set-numbers.md"
PRICES_PATH = Path("source_check") / "data" / "prices.csv"
LABELS_001_PATH = Path("source_check") / "data" / "labels_claude.csv"

LABELS = ("yes", "borderline", "no")
OUTPUT_TOKENS = 300
T5_NEEDED = 16


def in_part(labelled_set: list[dict], part: str) -> list[str]:
    """The accession numbers of one part: part_r, part_k, part_p or for_q."""
    return [row["accession"] for row in labelled_set if row[part] == "yes"]


def count_labels(accessions: list[str], labels: dict[str, str]) -> Counter:
    return Counter(labels[accession] for accession in accessions)


def share_with_interval(count: int, total: int) -> str:
    low, high = wilson_interval(count, total)
    return f"{count} of {total}, {percent(count / total)} (95 % interval {percent(low)} to {percent(high)})"


def source_part(source: list[dict]) -> list[str]:
    per_day = Counter(row["day"] for row in source)
    per_form = Counter(row["form"] for row in source)
    lines = [
        "## The source in November 2026 (criterion 4)",
        "",
        (
            "Every filing of type 8-K and 8-K/A in the SEC's daily index from "
            "2026-11-01 to 2026-11-30."
        ),
        "",
        f"- Filings: {len(source):,}",
        f"- Of type 8-K: {per_form['8-K']:,}. Of type 8-K/A: {per_form['8-K/A']:,}",
        f"- Filing days: {len(per_day)}",
        f"- Mean per filing day: {len(source) / len(per_day):,.1f}",
        "",
        "| Filing day | Filings |",
        "|---|---|",
    ]
    for day in sorted(per_day):
        lines.append(f"| {day} | {per_day[day]} |")
    return lines


def set_part(labelled_set: list[dict], ai_words: dict[str, bool]) -> list[str]:
    for_q = [row for row in labelled_set if row["for_q"] == "yes"]
    from_k = sum(row["part_k"] == "yes" for row in for_q)
    rest = [row for row in for_q if row["part_k"] == "no"]
    with_word = sum(ai_words[row["accession"]] for row in rest)
    in_two = sum(
        [row["part_r"], row["part_k"], row["part_p"]].count("yes") > 1
        for row in labelled_set
    )
    return [
        "## The labelled set",
        "",
        "| Part | Filings |",
        "|---|---|",
        f"| R: drawn from the source | {len(in_part(labelled_set, 'part_r'))} |",
        f"| K: the 8-K filings of the ledger of package 001 | {len(in_part(labelled_set, 'part_k'))} |",
        f"| P: labelled in package 001 | {len(in_part(labelled_set, 'part_p'))} |",
        f"| In more than one part, labelled once | {in_two} |",
        f"| The set | {len(labelled_set)} |",
        "",
        (
            f"Q's {len(for_q)}: {from_k} from part K, {with_word} from part R with an "
            f"AI word, {len(rest) - with_word} from part R without one."
        ),
    ]


def part_r_part(
    labelled_set: list[dict], labels: dict[str, str], source: list[dict]
) -> list[str]:
    part_r = in_part(labelled_set, "part_r")
    count = count_labels(part_r, labels)
    yes, either = count["yes"], count["yes"] + count["borderline"]
    per_day = len(source) / len({row["day"] for row in source})
    low, high = wilson_interval(yes, len(part_r))
    share = yes / len(part_r)
    return [
        "## Part R (criterion 8)",
        "",
        f"- yes: {count['yes']}, borderline: {count['borderline']}, no: {count['no']}",
        f"- Share of yes: {share_with_interval(yes, len(part_r))}",
        f"- Share of yes or borderline: {share_with_interval(either, len(part_r))}",
        (
            f"- Expected yes per filing day: {share * per_day:.1f} (95 % interval "
            f"{low * per_day:.1f} to {high * per_day:.1f}), the share of yes times "
            f"{per_day:,.1f} filings per filing day"
        ),
    ]


def part_k_part(labelled_set: list[dict], labels: dict[str, str]) -> list[str]:
    part_k = in_part(labelled_set, "part_k")
    count = count_labels(part_k, labels)
    return [
        "## Part K (criterion 8)",
        "",
        (
            f"Of {len(part_k)} filings: yes {count['yes']}, borderline "
            f"{count['borderline']}, no {count['no']}."
        ),
    ]


def part_p_part(
    labelled_set: list[dict], labels: dict[str, str], labels_001: dict[str, str]
) -> list[str]:
    part_p = in_part(labelled_set, "part_p")
    count = count_labels(part_p, labels)
    pairs = Counter((labels_001[a], labels[a]) for a in part_p)
    differ = sum(n for (old, new), n in pairs.items() if old != new)
    lines = [
        "## Part P (criterion 8)",
        "",
        (
            f"Of {len(part_p)} filings under the rule of version 2: yes {count['yes']}, "
            f"borderline {count['borderline']}, no {count['no']}. "
            f"{differ} of {len(part_p)} labels differ from package 001."
        ),
        "",
        "| Package 001 | " + " | ".join(f"Now {label}" for label in LABELS) + " |",
        "|---|---|---|---|",
    ]
    for old in LABELS:
        cells = " | ".join(str(pairs[(old, new)]) for new in LABELS)
        lines.append(f"| {old} | {cells} |")
    return lines


def length_part(
    labelled_set: list[dict],
    characters: dict[str, int],
    prices: list[dict],
    month_count: int,
) -> list[str]:
    values = [characters[a] for a in in_part(labelled_set, "part_r")]
    lines = [
        "## Length and cost (criterion 9)",
        "",
        (
            f"Characters of plain text in the cut (main document and exhibits 99) "
            f"of the {len(values)} filings of part R. Tokens as characters divided "
            f"by {COST_DIVISOR}."
        ),
        "",
        "| | Median | 90th percentile | Maximum |",
        "|---|---|---|---|",
        (
            f"| Characters | {statistics.median(values):,.0f} | "
            f"{ninetieth_percentile(values):,} | {max(values):,} |"
        ),
        (
            f"| Tokens | {statistics.median(values) / COST_DIVISOR:,.0f} | "
            f"{ninetieth_percentile(values) / COST_DIVISOR:,.0f} | "
            f"{max(values) / COST_DIVISOR:,.0f} |"
        ),
        "",
        (
            f"Cost of one month in dollars: the mean cost of a filing of part R times "
            f"the {month_count:,} filings of the source in November 2026, with "
            f"{OUTPUT_TOKENS} tokens out per filing, at the prices in "
            f"`{PRICES_PATH.as_posix()}`. Each filing is priced on its own, so a long "
            "filing is priced at the higher Haiku price. Only the text of the "
            "filings counts: no instructions to the model, no caching, and no "
            "discount for the Batch API."
        ),
        "",
        "| Model | Prices as of | Mean per filing | One month |",
        "|---|---|---|---|",
    ]
    for price in prices:
        mean = statistics.mean(
            cost_of_one(value, OUTPUT_TOKENS, price) for value in values
        )
        lines.append(
            f"| {price['model']} | {price['as_of']} | {mean:.4f} | "
            f"{mean * month_count:,.2f} |"
        )
    return lines


def band_t5(same: int) -> str:
    if same >= T5_NEEDED:
        return "16 or more: Claude's labels are the reference of the labelled set"
    return (
        "15 or fewer: the rule is still not clear enough. Q decides between a third "
        "round and a reference that holds only labels Q has checked"
    )


def same_labels(accessions: list[str], labels: dict, q_labels: dict) -> int:
    return sum(labels[a] == q_labels[a] for a in accessions)


def agreement_part(
    labelled_set: list[dict],
    labels: dict[str, str],
    q_labels: dict[str, str] | None,
    ai_words: dict[str, bool],
) -> list[str]:
    lines = ["## Agreement with Q (threshold T5, criterion 7)", ""]
    if q_labels is None:
        return lines + ["Q's labels are not in yet."]
    for_q = [row for row in labelled_set if row["for_q"] == "yes"]
    # T5 counts the filings of Q's 30 that come from part K or hold an AI word
    of_t5 = [
        row["accession"]
        for row in for_q
        if row["part_k"] == "yes" or ai_words[row["accession"]]
    ]
    others = [row["accession"] for row in for_q if row["accession"] not in of_t5]
    same = same_labels(of_t5, labels, q_labels)
    same_others = same_labels(others, labels, q_labels)
    return lines + [
        (
            f"- From part K or with an AI word: {same} of {len(of_t5)} with the "
            "same label from Q and Claude"
        ),
        f"- The other filings: {same_others} of {len(others)}",
        f"- All of Q's filings: {same + same_others} of {len(for_q)}",
        "",
        f"Threshold T5: {band_t5(same)}.",
    ]


def build_report() -> str:
    source = read_rows(SOURCE_PATH)
    labelled_set = read_rows(SET_PATH)
    labels = {row["accession"]: row["label"] for row in read_rows(LABELS_CLAUDE_PATH)}
    labels_001 = {row["accession"]: row["label"] for row in read_rows(LABELS_001_PATH)}
    cut = read_rows(CUT_PATH)
    characters = {row["accession"]: int(row["characters"]) for row in cut}
    ai_words = {row["accession"]: row["ai_word"] == "yes" for row in cut}
    q_labels = None
    if LABELS_Q_PATH.exists():
        q_labels = {row["accession"]: row["label"] for row in read_rows(LABELS_Q_PATH)}

    parts = [
        [
            "# Labelled set: the numbers",
            "",
            (
                "Written by `python -m labelled_set.report` from the files in "
                "`labelled_set/data/`. Do not edit this file by hand. What the "
                "numbers mean is in `docs/labelled-set.md`."
            ),
        ],
        source_part(source),
        set_part(labelled_set, ai_words),
        part_r_part(labelled_set, labels, source),
        part_k_part(labelled_set, labels),
        part_p_part(labelled_set, labels, labels_001),
        length_part(labelled_set, characters, read_rows(PRICES_PATH), len(source)),
        agreement_part(labelled_set, labels, q_labels, ai_words),
    ]
    return "\n\n".join("\n".join(part) for part in parts) + "\n"


def write_report(path: Path = NUMBERS_PATH) -> None:
    path.write_text(build_report())


def main() -> int:
    write_report()
    print(f"written: {NUMBERS_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
