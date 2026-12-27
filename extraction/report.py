"""Writes docs/extraction-numbers.md from the data of spec 004.

Usage:
    python -m extraction.report

The answers of the filing days, the filings and the logs come from the
database (spec 014), the measurement set from its files.

Needs no network and no fetched filing. The file holds no time of writing, so
running the program again without new data changes nothing (criterion 10).
"""

import sys
from collections import Counter
from pathlib import Path

from database.store import StoreError, open_store
from extraction.answer import EXAMPLES
from extraction.files import (
    DATA_FOLDER,
    INSTRUCTIONS_PATH,
    MEASUREMENT_SET_NAME,
    MODELS,
    MONTHLY_BUDGET,
    answer_cost,
    checksum,
    paid_runs,
    read_prices,
    read_rows,
    run_month,
)
from labelled_set.files import LABELS_CLAUDE_PATH, SET_PATH
from source_check.report import percent, wilson_interval

NUMBERS_PATH = Path("docs") / "extraction-numbers.md"

LABELS = ("yes", "borderline", "no")
PARTS = (
    ("part_r", "R: drawn from the source"),
    ("part_k", "K: the 8-K filings of the ledger"),
    ("part_p", "P: labelled in package 001, without the five examples"),
)
# From docs/labelled-set-numbers.md: the source in November 2026
FILINGS_PER_MONTH = 6256
FILINGS_PER_DAY = 329.3

# Spec 004, "Thresholds" and "How the model is chosen, and the budget"
T6_AT_LEAST = 20
T7_AT_MOST = 3
T8_AT_LEAST = 0.95
MONTHLY_CEILING = 25
PACKAGE_BUDGET = 60
# The last day on which a run of package 004 started. Later runs are daily
# runs (spec 008) and count towards the month, not towards that package.
PACKAGE_004_UNTIL = "20261206"


def dollars(value: float) -> str:
    return f"{value:,.2f}"


def passed(ok: bool) -> str:
    return "passed" if ok else "not passed"


# What the answers say


def answer_labels(rows: list[dict]) -> dict[str, str]:
    """The label of each answer, or "failed"."""
    return {
        row["accession"]: row["label"] if row["status"] == "answered" else "failed"
        for row in rows
    }


def label_table(accessions: list[str], reference: dict, answers: dict) -> list[str]:
    """Reference label against answer, as a table of 3 rows."""
    counts = Counter((reference[a], answers.get(a, "missing")) for a in accessions)
    columns = ["yes", "borderline", "no", "failed"]
    if any(answer == "missing" for _, answer in counts):
        columns.append("missing")
    lines = [
        "| Reference | " + " | ".join(f"Answer {c}" for c in columns) + " | All |",
        "|---" * (len(columns) + 2) + "|",
    ]
    for label in LABELS:
        cells = [str(counts[(label, column)]) for column in columns]
        total = sum(counts[(label, column)] for column in columns)
        lines.append(f"| {label} | " + " | ".join(cells) + f" | {total} |")
    return lines


def thresholds(accessions: list[str], reference: dict, rows: list[dict]) -> dict:
    """The measured numbers of T6, T7 and T8, and whether each passed."""
    answers = answer_labels(rows)
    reference_yes = [a for a in accessions if reference[a] == "yes"]
    reference_no = [a for a in accessions if reference[a] == "no"]
    t6 = sum(answers.get(a) == "yes" for a in reference_yes)
    t7 = sum(answers.get(a) == "yes" for a in reference_no)
    quoted = [
        row
        for row in rows
        if row["status"] == "answered" and row["label"] in ("yes", "borderline")
    ]
    found = sum(row["quote_check"] == "found" for row in quoted)
    t8 = found / len(quoted) if quoted else 0.0
    return {
        "t6": (t6, len(reference_yes), t6 >= T6_AT_LEAST),
        "t7": (t7, len(reference_no), t7 <= T7_AT_MOST),
        "t8": (found, len(quoted), bool(quoted) and t8 >= T8_AT_LEAST),
    }


def per_day(count: int, total: int) -> str:
    low, high = wilson_interval(count, total)
    return (
        f"{count} of {total} ({percent(count / total)}). Per filing day "
        f"{count / total * FILINGS_PER_DAY:.1f} (95 % interval "
        f"{low * FILINGS_PER_DAY:.1f} to {high * FILINGS_PER_DAY:.1f})"
    )


def month_cost(model: str, rows: list[dict], prices: dict) -> tuple[float, float]:
    """One month of the source: the mean cost of an answer times the filings of a month.

    Returns the cost with the Batch API and without it.
    """
    without_batch = [
        answer_cost(model, int(r["tokens_in"]), int(r["tokens_out"]), False, prices)
        for r in rows
    ]
    mean = sum(without_batch) / len(without_batch) if without_batch else 0.0
    return mean * FILINGS_PER_MONTH / 2, mean * FILINGS_PER_MONTH


def tokens_and_cost(model: str, rows: list[dict], prices: dict) -> list[str]:
    tokens_in = sum(int(r["tokens_in"]) for r in rows)
    tokens_out = sum(int(r["tokens_out"]) for r in rows)
    cost = sum(
        answer_cost(model, int(r["tokens_in"]), int(r["tokens_out"]), True, prices)
        for r in rows
    )
    with_batch, without_batch = month_cost(model, rows, prices)
    count = len(rows) or 1
    return [
        f"- Tokens in: {tokens_in:,}, {tokens_in / count:,.0f} per answer",
        f"- Tokens out, thinking included: {tokens_out:,}, {tokens_out / count:,.0f} per answer",
        f"- Cost of these answers with the Batch API: {dollars(cost)} dollars",
        (
            f"- One month of the source ({FILINGS_PER_MONTH:,} filings): "
            f"{dollars(with_batch)} dollars with the Batch API, "
            f"{dollars(without_batch)} without it"
        ),
    ]


# The parts of the file


def model_part(
    model: str,
    rows: list[dict],
    accessions: list[str],
    parts: dict[str, list[str]],
    reference: dict,
    prices: dict,
) -> list[str]:
    """The section of one model on the measurement set."""
    answers = answer_labels(rows)
    failed = Counter(row["reason"] for row in rows if row["status"] == "failed")
    result = thresholds(accessions, reference, rows)
    lines = [
        f"## {MODELS[model][1]} on the measurement set",
        "",
        f"Answers: {len(rows)} of {len(accessions)} filings. Failed: "
        + (
            "none"
            if not failed
            else ", ".join(f"{n} ({reason})" for reason, n in sorted(failed.items()))
        )
        + ".",
        "",
        *label_table(accessions, reference, answers),
        "",
        "### Thresholds",
        "",
        "| | Measured number | Band | Result |",
        "|---|---|---|---|",
        (
            f'| T6 | {result["t6"][0]} of the {result["t6"][1]} reference "yes" '
            f'answered "yes" | {T6_AT_LEAST} or more | {passed(result["t6"][2])} |'
        ),
        (
            f'| T7 | {result["t7"][0]} of the {result["t7"][1]} reference "no" '
            f'answered "yes" | {T7_AT_MOST} or fewer | {passed(result["t7"][2])} |'
        ),
        (
            f'| T8 | {result["t8"][0]} of {result["t8"][1]} quotes of a "yes" or '
            f'"borderline" found word for word'
            + (
                f" ({percent(result['t8'][0] / result['t8'][1])})"
                if result["t8"][1]
                else ""
            )
            + f" | {percent(T8_AT_LEAST)} or more | {passed(result['t8'][2])} |"
        ),
        "",
        "### Each part",
        "",
    ]
    for part, name in PARTS:
        lines += [
            f"Part {name}:",
            "",
            *label_table(parts[part], reference, answers),
            "",
        ]

    part_r = parts["part_r"]
    right = sum(reference[a] == "yes" and answers.get(a) == "yes" for a in part_r)
    wrong = sum(reference[a] != "yes" and answers.get(a) == "yes" for a in part_r)
    lines += [
        '### Right and wrong "yes" per filing day, from part R',
        "",
        f'- Right "yes", reference and answer "yes": {per_day(right, len(part_r))}',
        f'- Wrong "yes", another reference label: {per_day(wrong, len(part_r))}',
        "",
        "### Tokens and cost",
        "",
        *tokens_and_cost(model, rows, prices),
        "",
    ]
    return lines


def result_of(
    model: str, rows: list[dict], accessions: list[str], reference: dict, prices: dict
) -> dict:
    """Whether a model passes T6, T7 and T8, and what one month of it costs."""
    result = thresholds(accessions, reference, rows)
    return {
        "passed": all(ok for _, _, ok in result.values()),
        "month": month_cost(model, rows, prices)[0],
    }


def chosen_model(results: dict[str, dict]) -> str | None:
    """Spec 004: the cheapest model that passes, if one month costs at most the ceiling."""
    passing = [model for model, result in results.items() if result["passed"]]
    if not passing:
        return None
    cheapest = min(passing, key=lambda model: results[model]["month"])
    return cheapest if results[cheapest]["month"] <= MONTHLY_CEILING else None


def choice_part(results: dict[str, dict]) -> list[str]:
    passing = [model for model, result in results.items() if result["passed"]]
    lines = ["## The choice of the model", ""]
    if not passing:
        lines.append(
            "No measured model passes T6, T7 and T8. No filing of December is "
            'answered, and Q decides the next step (spec 004, "Thresholds").'
        )
        return lines + [""]
    cheapest = min(passing, key=lambda model: results[model]["month"])
    cost = results[cheapest]["month"]
    names = ", ".join(MODELS[model][1] for model in passing)
    lines.append(f"Models that pass T6, T7 and T8: {names}.")
    if chosen_model(results):
        lines.append(
            f"The cheapest of them is {MODELS[cheapest][1]}, at {dollars(cost)} dollars "
            f"a month with the Batch API, at most {MONTHLY_CEILING}. It is the chosen model."
        )
    else:
        lines.append(
            f"The cheapest of them is {MODELS[cheapest][1]}, at {dollars(cost)} dollars "
            f"a month with the Batch API, more than {MONTHLY_CEILING}. Q decides."
        )
    return lines + [""]


def days_part(rows: list[dict], days: dict[str, str], prices: dict) -> list[str]:
    """The answers for the filings the Collector stored, one row per filing day."""
    lines = ["## The filings per filing day", ""]
    collected = [row for row in rows if row["accession"] in days]
    if not collected:
        return lines + ["No answers yet.", ""]
    filing_days = sorted({days[row["accession"]] for row in collected})
    for model in MODELS:
        of_model = [row for row in collected if row["model"] == model]
        if not of_model:
            continue
        lines += [
            f"Answered by {MODELS[model][1]}.",
            "",
            "| Filing day | Filings | yes | borderline | no | Failed | Quotes found |",
            "|---|---|---|---|---|---|---|",
        ]
        for day in filing_days:
            of_day = [row for row in of_model if days[row["accession"]] == day]
            labels = Counter(answer_labels(of_day).values())
            quoted = [row for row in of_day if row["quote_check"]]
            found = sum(row["quote_check"] == "found" for row in quoted)
            lines.append(
                f"| {day} | {len(of_day)} | {labels['yes']} | {labels['borderline']} "
                f"| {labels['no']} | {labels['failed']} | {found} of {len(quoted)} |"
            )
        lines += ["", *tokens_and_cost(model, of_model, prices), ""]
    return lines


def run_day(run: str) -> str:
    """The day a run started, as in its name. "answer-20261206T184622Z" gives "20261206"."""
    return run.rsplit("-", 1)[-1][:8]


def runs_part(runs: list[dict]) -> list[str]:
    """What every run of package 004 cost, from the run log, the trial included."""
    runs = [row for row in runs if run_day(row["run"]) <= PACKAGE_004_UNTIL]
    total = sum(float(row["cost"]) for row in runs)
    lines = [
        "## Cost of the package",
        "",
        (
            "The runs of package 004, from the run log, at the prices of the Batch "
            "API. It holds the runs of the trial, whose answers are not kept."
        ),
        "",
        "| Run | Model | Filings | Answered | Failed | Dollars |",
        "|---|---|---|---|---|---|",
    ]
    for row in runs:
        lines.append(
            f"| {row['run']} | {row['model']} | {row['filings']} | {row['answered']} "
            f"| {row['failed']} | {dollars(float(row['cost']))} |"
        )
    lines += [
        "",
        (
            f"Total: {dollars(total)} dollars. Budget: {PACKAGE_BUDGET} dollars "
            f"({'within' if total <= PACKAGE_BUDGET else 'above'} the budget)."
        ),
        "",
    ]
    return lines


def months_part(runs: list[dict], name_checks: list[dict]) -> list[str]:
    """What each month cost: the answers and the checks for names (spec 008)."""
    lines = [
        "## Cost per month",
        "",
        (
            "Every run of the run log, by the month it started in, and every check "
            f"for names. At {MONTHLY_BUDGET} dollars in a month the daily run sends "
            "nothing more to the model (spec 008). A batch that was read again, "
            "after a run was put back, is paid for once: each reading counts as a "
            "run, and only the first one in the dollars (spec 023)."
        ),
        "",
        "| Month | Runs | Answered | Failed | Answers, dollars | Checks for names | Checks, dollars | Total, dollars |",
        "|---|---|---|---|---|---|---|---|",
    ]
    paid = paid_runs(runs)
    months = sorted({run_month(row["run"]) for row in runs + name_checks})
    for month in months:
        of_month = [row for row in runs if run_month(row["run"]) == month]
        checks = [row for row in name_checks if run_month(row["run"]) == month]
        answers_cost = sum(
            float(row["cost"]) for row in paid if run_month(row["run"]) == month
        )
        checks_cost = sum(float(row["cost"]) for row in checks)
        lines.append(
            f"| {month} | {len(of_month)} "
            f"| {sum(int(row['answered']) for row in of_month)} "
            f"| {sum(int(row['failed']) for row in of_month)} "
            f"| {dollars(answers_cost)} | {len(checks)} | {dollars(checks_cost)} "
            f"| {dollars(answers_cost + checks_cost)} |"
        )
    return lines + [""]


def read_measurement(
    data_folder: Path = DATA_FOLDER,
    set_path: Path = SET_PATH,
    labels_path: Path = LABELS_CLAUDE_PATH,
    instructions_path: Path = INSTRUCTIONS_PATH,
) -> dict:
    """The measurement set, its parts, the reference labels, and the answers per model.

    Only answers given with the instructions as they are now count.
    """
    instructions = checksum(Path(instructions_path).read_text())
    labelled_set = [
        row for row in read_rows(set_path) if row["accession"] not in EXAMPLES
    ]
    answers = [
        row
        for row in read_rows(Path(data_folder) / MEASUREMENT_SET_NAME)
        if row["instructions"] == instructions
    ]
    return {
        "instructions": instructions,
        "accessions": [row["accession"] for row in labelled_set],
        "parts": {
            part: [row["accession"] for row in labelled_set if row[part] == "yes"]
            for part, _ in PARTS
        },
        "reference": {
            row["accession"]: row["label"]
            for row in read_rows(labels_path)
            if row["accession"] not in EXAMPLES
        },
        "answers": {
            model: [row for row in answers if row["model"] == model]
            for model in MODELS
            if any(row["model"] == model for row in answers)
        },
    }


def model_results(measurement: dict, prices: dict) -> dict[str, dict]:
    """The result of each measured model, for the choice."""
    return {
        model: result_of(
            model, rows, measurement["accessions"], measurement["reference"], prices
        )
        for model, rows in measurement["answers"].items()
    }


def build_report(
    store,
    data_folder: Path = DATA_FOLDER,
    set_path: Path = SET_PATH,
    labels_path: Path = LABELS_CLAUDE_PATH,
    instructions_path: Path = INSTRUCTIONS_PATH,
) -> str:
    prices = read_prices()
    measurement = read_measurement(
        data_folder, set_path, labels_path, instructions_path
    )
    instructions = measurement["instructions"]
    accessions = measurement["accessions"]
    parts = measurement["parts"]
    reference = measurement["reference"]

    lines = [
        "# Extraction of one field: the numbers",
        "",
        (
            "Written by `python -m extraction.report` from the files in "
            "`extraction/data/`. Do not edit this file by hand. What the numbers mean "
            "is in `docs/extraction.md`."
        ),
        "",
        "## The measurement set",
        "",
        (
            f"The labelled set of package 002 without the five examples of the rule: "
            f"{len(accessions)} filings. Instructions with the checksum `{instructions}`."
        ),
        "",
        "| Part | yes | borderline | no |",
        "|---|---|---|---|",
    ]
    for part, name in PARTS:
        counts = Counter(reference[a] for a in parts[part])
        lines.append(
            f"| {name} | {counts['yes']} | {counts['borderline']} | {counts['no']} |"
        )
    counts = Counter(reference[a] for a in accessions)
    lines += [
        (
            f"| The set, each filing once | {counts['yes']} | {counts['borderline']} "
            f"| {counts['no']} |"
        ),
        "",
    ]

    for model, rows in measurement["answers"].items():
        lines += model_part(model, rows, accessions, parts, reference, prices)
    lines += choice_part(model_results(measurement, prices))

    days = {row["accession"]: row["day"] for row in store.rows("filings")}
    answers = store.rows("answers")
    lines += days_part(
        [row for row in answers if row["instructions"] == instructions], days, prices
    )
    runs = store.rows("answer_runs")
    lines += runs_part(runs)
    lines += months_part(runs, store.rows("name_checks"))
    return "\n".join(lines).rstrip("\n") + "\n"


def main() -> int:
    try:
        text = build_report(open_store())
    except StoreError as problem:
        print(f"Nothing written: {problem}", file=sys.stderr)
        return 1
    NUMBERS_PATH.write_text(text)
    print(f"written: {NUMBERS_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
