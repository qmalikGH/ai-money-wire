"""Writes docs/fields-numbers.md from the data files of spec 009.

Usage:
    python -m fields.report
    python -m fields.report instructions

Compares the fields each model gave with the reference (T13), counts the
quotes found (T14), compares Claude Opus 5.5 with the reference (the
cross-check), and gives the numbers of the second reading (T15), of the check
of the other party's name (T16) and the cost. The cost comes from the run
log, the table field_runs, so writing the file needs SUPABASE_URL (spec 014).
It needs no fetched filing. The file holds no time of writing, so running the
program again changes nothing.

A part whose data file is not there yet says "Not measured yet".

"instructions" prints the comparison for the 14 filings set aside for writing
the instructions, and writes nothing. Their numbers are no measurement: the
instructions were written with these filings open.
"""

import sys
from collections import Counter
from pathlib import Path

from collector.files import read_rows
from database.store import StoreError, open_store
from extraction.files import MODELS, answer_cost, checksum
from fields import party_measure, second_reading
from fields.answer import ANSWERED, FOUND, WITH_A_QUOTE
from fields.files import (
    DATA_FOLDER,
    FOR_INSTRUCTIONS,
    FOR_TEST,
    INSTRUCTIONS_PATH,
    MODEL,
    PAGE_RUN,
    PARTY_CHECK_PATH,
    REFERENCE_PATH,
    SETS_ANSWERS_NAME,
    SETS_PATH,
)
from fields.values import BETWEEN_SPELLINGS, FIELDS, VALUE_COLUMNS, agrees
from source_check.crosscheck import index_page_address
from source_check.report import percent, wilson_interval

NUMBERS_PATH = Path("docs") / "fields-numbers.md"

FIELD_NAMES = {
    "other_party": "The other party",
    "who_pays": "Who pays",
    "kind": "The kind of deal",
    "amount": "The amount",
    "status": "The status",
}
# The models in the order T13 measures them: the cheapest first
ORDER = ("haiku", "sonnet", "opus")
# The model of the cross-check of the reference
CROSS_CHECK = "opus"

# Spec 009, decided before the measurement
T13_SHARE = 0.8
T14_SHARE = 0.95
T15_Q_DECIDES_FROM = 3
BUDGET_DOLLARS = 13.0

NOT_YET = "Not measured yet."


def threshold_t13(rows: int) -> int:
    """The smallest number of rows that is 80 % or more: 57 of 71."""
    return -(-rows * 4 // 5)


def interval(count: int, total: int) -> str:
    low, high = wilson_interval(count, total)
    # Wilson's formula can give a bound a hair outside 0 to 1
    return f"{percent(max(low, 0.0))} to {percent(min(high, 1.0))}"


def link(accession: str, cik: str) -> str:
    return f"[{accession}]({index_page_address(cik, accession)})"


# What a field holds, as one cell of a table


def in_a_cell(text: str) -> str:
    """A text that cannot break a table of Markdown."""
    return text.replace("|", "/").replace("\n", " ")


def value_shown(field: str, row: dict) -> str:
    """The value of a field, for example "exact 3000000 USD"."""
    cells = [row[column] for column in VALUE_COLUMNS[field]]
    return in_a_cell(" ".join(cell for cell in cells if cell))


def reference_shown(field: str, row: dict) -> str:
    if field == "other_party":
        spellings = row["other_party"].split(BETWEEN_SPELLINGS)
        return in_a_cell(" or ".join(spellings))
    return value_shown(field, row)


def answer_shown(field: str, row: dict | None) -> str:
    """The value a model gave, or why there is none."""
    if row is None:
        return "no answer"
    if row["state"] != ANSWERED:
        return in_a_cell(f"failed: {row['reason']}")
    shown = value_shown(field, row)
    if shown:
        return shown
    return f"not stored, quote: {row[f'{field}_check']}"


# The comparison


def answers_of(
    answers: list[dict], model: str, instructions: str, accessions: list[str]
) -> dict[str, dict]:
    """The answers of one model with one version of the instructions, by filing."""
    wanted = set(accessions)
    return {
        row["accession"]: row
        for row in answers
        if row["model"] == model
        and row["instructions"] == instructions
        and row["accession"] in wanted
    }


def agreeing(field: str, reference: list[dict], answers: dict[str, dict]) -> list[str]:
    """The filings where the answer's value of the field is the reference's."""
    return [
        row["accession"]
        for row in reference
        if row["accession"] in answers
        and answers[row["accession"]]["state"] == ANSWERED
        and agrees(field, answers[row["accession"]], row)
    ]


def quote_checks(answers: dict[str, dict]) -> Counter:
    """How often each result of the quote check came, over all fields."""
    return Counter(
        row[f"{field}_check"]
        for row in answers.values()
        for field in FIELDS
        if row[f"{field}_check"]
    )


def quotes_found(answers: dict[str, dict]) -> tuple[int, int]:
    """T14: the quotes found word for word, and the quotes the model gave."""
    checks = quote_checks(answers)
    return checks[FOUND], sum(checks[check] for check in WITH_A_QUOTE)


def passes_t14(answers: dict[str, dict]) -> bool:
    found, given = quotes_found(answers)
    return given > 0 and found / given >= T14_SHARE


def fields_passed(reference: list[dict], answers: dict[str, dict]) -> list[str]:
    need = threshold_t13(len(reference))
    return [
        field for field in FIELDS if len(agreeing(field, reference, answers)) >= need
    ]


def chosen_model(reference: list[dict], measured: dict[str, dict]) -> str:
    """The model that answers the fields, by the rule of T13.

    The cheapest that passes T14 and passes T13 with all five fields. If none
    does, the one with the most fields that pass, and of two with the same
    number the cheaper.
    """
    models = [model for model in ORDER if model in measured]
    for model in models:
        passed = fields_passed(reference, measured[model])
        if passes_t14(measured[model]) and len(passed) == len(FIELDS):
            return model
    if not models:
        return ""
    return max(models, key=lambda m: len(fields_passed(reference, measured[m])))


def next_to_measure(reference: list[dict], measured: dict[str, dict]) -> str:
    """The model the rule of T13 waits for, or "" once it can decide.

    It can decide when a model passes everything and every cheaper model is
    measured, or when every model is measured. Claude Opus 5.5 may be
    measured before Claude Sonnet 5.5: its answers are the cross-check too.
    """
    for model in ORDER:
        if model not in measured:
            return model
        passed = fields_passed(reference, measured[model])
        if passes_t14(measured[model]) and len(passed) == len(FIELDS):
            return ""
    return ""


# The parts of the file


def sets_part(sets: list[dict], reference: list[dict]) -> list[str]:
    uses = Counter(row["use"] for row in sets)
    labels = Counter((row["use"], row["label"]) for row in sets)
    lines = [
        "## The filings",
        "",
        (
            f"The reference holds the fields of {len(reference)} filings, recorded "
            "by Claude from their text before a model was asked "
            "(`fields/data/reference.csv`). "
            f"{uses[FOR_INSTRUCTIONS]} of them, drawn by a seed, were set aside for "
            f"writing the instructions. The other {uses[FOR_TEST]} are the test "
            "set: every number of T13 and T14 below counts only these."
        ),
        "",
        '| Use | Filings | Labelled "yes" | Labelled "borderline" |',
        "|---|---|---|---|",
    ]
    for use in (FOR_INSTRUCTIONS, FOR_TEST):
        lines.append(
            f"| {use} | {uses[use]} | {labels[(use, 'yes')]} "
            f"| {labels[(use, 'borderline')]} |"
        )
    lines.append("")
    return lines


def agreement_table(reference: list[dict], answers: dict[str, dict]) -> list[str]:
    rows = len(reference)
    need = threshold_t13(rows)
    lines = [
        "| Field | Rows that agree | Share | 95 % interval | Band of T13 | What follows |",
        "|---|---|---|---|---|---|",
    ]
    for field in FIELDS:
        count = len(agreeing(field, reference, answers))
        if count >= need:
            band, follows = f"{need} or more", "The field is shown on the page"
        else:
            band, follows = f"{need - 1} or fewer", "The field is not shown. Q decides"
        lines.append(
            f"| {FIELD_NAMES[field]} | {count} of {rows} | {percent(count / rows)} "
            f"| {interval(count, rows)} | {band} | {follows} |"
        )
    lines.append("")
    return lines


def quotes_lines(answers: dict[str, dict]) -> list[str]:
    found, given = quotes_found(answers)
    checks = quote_checks(answers)
    if not given:
        return ["The model gave no quote.", ""]
    share = found / given
    if share >= T14_SHARE:
        band = "95 % or more: the model can be chosen"
    else:
        band = "less than 95 %: the next model is measured"
    others = ", ".join(
        f"{checks[check]} {check}" for check in WITH_A_QUOTE if check != FOUND
    )
    return [
        (
            f"T14: the model gave {given} quotes for fields of the test set. "
            f"{found} stand word for word in the document they name "
            f"({percent(share)}, 95 % interval {interval(found, given)}). "
            f"Band: {band}. The others: {others}. A quote of more than 30 words "
            "counts as not found."
        ),
        "",
    ]


def differing_table(
    reference: list[dict], answers: dict[str, dict], ciks: dict[str, str]
) -> list[str]:
    lines = [
        "| Filing | Field | The reference | The model |",
        "|---|---|---|---|",
    ]
    for row in reference:
        accession = row["accession"]
        answer = answers.get(accession)
        for field in FIELDS:
            if accession in agreeing(field, [row], answers):
                continue
            lines.append(
                f"| {link(accession, ciks[accession])} | {FIELD_NAMES[field]} "
                f"| {reference_shown(field, row)} | {answer_shown(field, answer)} |"
            )
    lines.append("")
    return lines


def model_part(
    model: str, reference: list[dict], answers: dict[str, dict], ciks: dict[str, str]
) -> list[str]:
    name = MODELS[model][1]
    states = Counter(row["state"] for row in answers.values())
    missing = len(reference) - len(answers)
    lines = [
        f"## {name} on the test set",
        "",
        (
            f"{states[ANSWERED]} of {len(reference)} filings answered, "
            f"{len(answers) - states[ANSWERED]} failed, {missing} not asked. "
            "A failed answer agrees with nothing. A value whose quote was not "
            "found is not stored and agrees with nothing either."
        ),
        "",
        *agreement_table(reference, answers),
        *quotes_lines(answers),
        f"### Where {name} and the reference differ",
        "",
        *differing_table(reference, answers, ciks),
    ]
    return lines


def choice_part(reference: list[dict], measured: dict[str, dict]) -> list[str]:
    lines = ["## The model for the fields", ""]
    if not measured:
        return [*lines, NOT_YET, ""]
    lines += [
        "| Model | Fields that pass T13 | T14 |",
        "|---|---|---|",
    ]
    for model in ORDER:
        if model not in measured:
            continue
        passed = fields_passed(reference, measured[model])
        t14 = "passes" if passes_t14(measured[model]) else "fails"
        lines.append(f"| {MODELS[model][1]} | {len(passed)} of {len(FIELDS)} | {t14} |")
    rule = (
        "The rule of T13: the cheapest model that passes T14 and passes T13 "
        "with all five fields answers the fields. If none does, the one with "
        "the most fields that pass."
    )
    waiting = next_to_measure(reference, measured)
    if waiting:
        return [
            *lines,
            "",
            (
                f"{rule} It cannot decide yet: {MODELS[waiting][1]} is not "
                f"measured. Until then the programs ask {MODELS[MODEL][1]} "
                "(`fields/files.py`)."
            ),
            "",
        ]
    chosen = chosen_model(reference, measured)
    lines += [
        "",
        (
            f"{rule} That is {MODELS[chosen][1]}. The programs ask "
            f"{MODELS[MODEL][1]} (`fields/files.py`)."
        ),
        "",
    ]
    return lines


def cross_check_part(reference: list[dict], measured: dict[str, dict]) -> list[str]:
    name = MODELS[CROSS_CHECK][1]
    lines = ["## The cross-check of the reference", ""]
    if CROSS_CHECK not in measured:
        return [*lines, NOT_YET, ""]
    second = measured[CROSS_CHECK]
    # While the rule of T13 waits, the model the programs ask is counted
    decided = not next_to_measure(reference, measured)
    chosen = chosen_model(reference, measured) if decided else MODEL
    if chosen not in measured:
        chosen = CROSS_CHECK
    lines += [
        (
            f"No person checked the reference. In a person's place, {name} recorded "
            f"the fields of the {len(reference)} filings of the test set without "
            "seeing the reference. Its answers are the ones in the part "
            f'"{name} on the test set" above, which also lists every field where the '
            "two differ. They did not change the reference. Claude wrote the "
            f"reference, and {name} is a Claude model too: a mistake that both make "
            "stays hidden."
        ),
        "",
        (
            f"The last two columns count T13 of {MODELS[chosen][1]} once more, only "
            f"on the rows where {name} gives the reference's value."
            + (
                ""
                if chosen != CROSS_CHECK
                else f" Here that is {name} itself, so they can only say 100 %."
            )
        ),
        "",
        (
            f"| Field | {name} gives the reference's value | Share "
            f"| {MODELS[chosen][1]} agrees on these rows | Share |"
        ),
        "|---|---|---|---|---|",
    ]
    for field in FIELDS:
        both = agreeing(field, reference, second)
        on_these = [row for row in reference if row["accession"] in set(both)]
        count = len(agreeing(field, on_these, measured[chosen]))
        share = percent(count / len(both)) if both else "none"
        lines.append(
            f"| {FIELD_NAMES[field]} | {len(both)} of {len(reference)} "
            f"| {percent(len(both) / len(reference))} | {count} of {len(both)} "
            f"| {share} |"
        )
    lines.append("")
    return lines


def second_reading_part(data_folder: Path) -> list[str]:
    lines = ["## T15: the missed deals", ""]
    listed = read_rows(data_folder / second_reading.LIST_NAME)
    if not listed:
        return [*lines, NOT_YET, ""]
    words = Counter(row["ai_word"] for row in listed)
    lines += [
        (
            f"Claude Haiku 5.5 answered {len(listed)} filings of 2026-12-01 to "
            f'2026-12-11 with "no". The text of {words["yes"]} holds one of the AI '
            f"words of package 002, the text of {words['no']} holds none, and "
            f"{words['not fetched']} could not be fetched."
        ),
        "",
    ]
    estimates = read_rows(data_folder / second_reading.ESTIMATE_NAME)
    if not estimates:
        return [*lines, "The cost of a second reading is not estimated yet.", ""]
    lines += [
        "| Model | Filings | Tokens in | Estimate in dollars |",
        "|---|---|---|---|",
    ]
    for row in estimates:
        lines.append(
            f"| {MODELS[row['model']][1]} | {row['filings']} | {row['tokens_in']} "
            f"| {float(row['dollars']):.2f} |"
        )
    reader = second_reading.reader(estimates)
    lines.append("")
    if not reader:
        return [
            *lines,
            (
                f"Every estimate is above {second_reading.AT_MOST_DOLLARS:.0f} "
                "dollars. Nothing was sent. Q decides."
            ),
            "",
        ]
    answers = read_rows(data_folder / second_reading.ANSWERS_NAME)
    if not answers:
        return [*lines, f"{MODELS[reader][1]} reads. It has not answered yet.", ""]
    labels = Counter(
        row["label"] if row["status"] == "answered" else "failed" for row in answers
    )
    lines += [
        (
            f"{MODELS[answers[0]['model']][1]} read {len(answers)} filings a second "
            f"time, with the instructions of the first request: {labels['yes']} "
            f'"yes", {labels["borderline"]} "borderline", {labels["no"]} "no", '
            f"{labels['failed']} failed. The filings it calls "
            '"borderline" go to nobody.'
        ),
        "",
    ]
    ciks = {row["accession"]: row["cik"] for row in listed}
    by_q = {
        row["accession"]: row["label"]
        for row in read_rows(data_folder / second_reading.LABELS_NAME)
    }
    said_yes = [row for row in answers if row["label"] == "yes"]
    if said_yes:
        lines += [
            "| Filing | The second reading | Q's label |",
            "|---|---|---|",
        ]
        for row in said_yes:
            accession = row["accession"]
            lines.append(
                f"| {link(accession, ciks[accession])} | yes "
                f"| {by_q.get(accession, 'not labelled yet')} |"
            )
        lines.append("")
    result = missed_deals(data_folder)
    if result is None:
        return [*lines, "Q has not labelled each of them yet. No band before that.", ""]
    missed = result["missed"]
    if missed == 0:
        band, follows = "0", "No missed deal found"
    elif missed < T15_Q_DECIDES_FROM:
        band = f"1 to {T15_Q_DECIDES_FROM - 1}"
        follows = (
            'The page gives the share of deals missed. "History and the ledger" is next'
        )
    else:
        band = f"{T15_Q_DECIDES_FROM} or more"
        follows = (
            "Q decides whether the instructions of the first request are changed "
            'before "History and the ledger"'
        )
    lines += [
        "| | Measured number | Band | What follows |",
        "|---|---|---|---|",
        (
            f'| T15 | {missed} labelled "yes" by Q, of the {result["said_yes"]} '
            f'filings the second reading called "yes" | {band} | {follows} |'
        ),
        "",
    ]
    return lines


def party_check_part(data_folder: Path, instructions_path: Path) -> list[str]:
    lines = ["## T16: no person in a field", ""]
    results = read_rows(data_folder / party_measure.RESULTS_NAME)
    if not results:
        return [*lines, NOT_YET, ""]
    instructions = checksum(Path(instructions_path).read_text())
    set_c = [row for row in results if row["set"] == "C"]
    set_d = [row for row in results if row["set"] == "D"]
    reported_c = sum(row["verdict"] != "no person" for row in set_c)
    reported_d = sum(row["verdict"] != "no person" for row in set_d)
    if reported_c < len(set_c):
        band = "It misses a person in set C"
        follows = "The name of the other party is not stored and not shown. Q decides"
    elif reported_d > party_measure.SET_D_AT_MOST:
        band = "All of set C, more than 3 of set D"
        follows = "The check is safe but costs names. Q decides whether to accept that"
    else:
        band = "All of set C, at most 3 of set D"
        follows = "The name of the other party is stored when the check passed it"
    same = "the same" if results[0]["instructions"] == instructions else "NOT the same"
    lines += [
        (
            "Before the name of the other party is stored, a program asks Claude "
            "Haiku 5.5 whether it is the name of a person. Asked on "
            f"{results[0]['asked_on']} with the instructions of the checksum "
            f"`{results[0]['instructions']}`, {same} as `fields/name_check.md` now. "
            'An answer that is not a clear "no person" counts as a report.'
        ),
        "",
        "| Set | Names | Reported as a person |",
        "|---|---|---|",
        f"| C: invented people as the other party | {len(set_c)} | {reported_c} |",
        (
            f"| D: the other parties of the reference, all companies | {len(set_d)} "
            f"| {reported_d} |"
        ),
        "",
        "| | Band | What follows |",
        "|---|---|---|",
        f"| T16 | {band} | {follows} |",
        "",
    ]
    return lines


def measurement_runs(store) -> list[dict]:
    """The runs of this package, from the table field_runs. The fields of the
    rows of the page are not among them: the daily run counts those in its
    own budget."""
    return [row for row in store.rows("field_runs") if row["filings"] != PAGE_RUN]


def party_check_cost(results: list[dict]) -> float:
    """Dollars for the verdicts of T16. The names were asked one by one, not in a batch."""
    return sum(
        answer_cost("haiku", int(row["tokens_in"]), int(row["tokens_out"]), False)
        for row in results
    )


def package_cost(store, data_folder: Path = DATA_FOLDER) -> float:
    """Dollars this package cost: its measurement runs and the verdicts of T16."""
    results = read_rows(Path(data_folder) / party_measure.RESULTS_NAME)
    runs = measurement_runs(store)
    return sum(float(row["cost"]) for row in runs) + party_check_cost(results)


def cost_part(store, data_folder: Path) -> list[str]:
    lines = ["## The cost", ""]
    runs = measurement_runs(store)
    results = read_rows(data_folder / party_measure.RESULTS_NAME)
    if not runs and not results:
        return [*lines, NOT_YET, ""]
    lines += [
        "| Run | Model | Answered | Failed | Tokens in | Tokens out | Dollars |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in runs:
        lines.append(
            f"| {row['filings']} | {MODELS[row['model']][1]} | {row['answered']} "
            f"| {row['failed']} | {row['tokens_in']} | {row['tokens_out']} "
            f"| {float(row['cost']):.4f} |"
        )
    if results:
        tokens_in = sum(int(row["tokens_in"]) for row in results)
        tokens_out = sum(int(row["tokens_out"]) for row in results)
        dollars = party_check_cost(results)
        lines.append(
            f"| the sets of T16 | {MODELS['haiku'][1]} | {len(results)} | 0 "
            f"| {tokens_in} | {tokens_out} | {dollars:.4f} |"
        )
    total = package_cost(store, data_folder)
    within = "within" if total <= BUDGET_DOLLARS else "ABOVE"
    lines += [
        "",
        (
            f"In all {total:.2f} dollars, {within} the {BUDGET_DOLLARS:.0f} dollars "
            "of this package. Counting tokens for the estimate of T15 cost nothing. "
            "The fields of the rows of the page are counted in the budget of the "
            "daily run."
        ),
        "",
    ]
    return lines


# What the page shows of the measurement


def party_check_is_safe(data_folder: Path = DATA_FOLDER) -> bool:
    """T16: the check reported every invented person of set C."""
    results = read_rows(Path(data_folder) / party_measure.RESULTS_NAME)
    set_c = [row for row in results if row["set"] == "C"]
    return bool(set_c) and all(row["verdict"] != "no person" for row in set_c)


def field_numbers(
    data_folder: Path = DATA_FOLDER,
    sets_path: Path = SETS_PATH,
    reference_path: Path = REFERENCE_PATH,
    instructions_path: Path = INSTRUCTIONS_PATH,
    model: str = MODEL,
) -> dict | None:
    """The accuracy of each field for the model that answers the rows of the page.

    None while that model has no answers for the test set. "shown" says
    whether the page shows the field: it passed T13, and for the name of the
    other party the check of T16 is safe too. "second" is the count of the
    cross-check, None while it is not measured.
    """
    data_folder = Path(data_folder)
    reference = rows_of_use(read_rows(sets_path), read_rows(reference_path), FOR_TEST)
    measured = measured_models(
        read_rows(data_folder / SETS_ANSWERS_NAME),
        checksum(Path(instructions_path).read_text()),
        [row["accession"] for row in reference],
    )
    if model not in measured:
        return None
    need = threshold_t13(len(reference))
    found, given = quotes_found(measured[model])
    fields = {}
    for field in FIELDS:
        count = len(agreeing(field, reference, measured[model]))
        shown = count >= need
        if field == "other_party":
            shown = shown and party_check_is_safe(data_folder)
        second = None
        if CROSS_CHECK in measured:
            second = len(agreeing(field, reference, measured[CROSS_CHECK]))
        fields[field] = {"agree": count, "second": second, "shown": shown}
    return {
        "model": model,
        "rows": len(reference),
        "need": need,
        "fields": fields,
        "quotes_found": found,
        "quotes_given": given,
    }


def missed_deals(data_folder: Path = DATA_FOLDER) -> dict | None:
    """The result of T15, or None while Q has not labelled each "yes" of the second reading.

    "missed" counts the filings that the first request answered "no", the
    second reading "yes", and Q "yes".
    """
    data_folder = Path(data_folder)
    answers = read_rows(data_folder / second_reading.ANSWERS_NAME)
    if not answers:
        return None
    by_q = {
        row["accession"]: row["label"]
        for row in read_rows(data_folder / second_reading.LABELS_NAME)
    }
    said_yes = [row["accession"] for row in answers if row["label"] == "yes"]
    if any(accession not in by_q for accession in said_yes):
        return None
    return {
        "reader": answers[0]["model"],
        "read": len(answers),
        "said_yes": len(said_yes),
        "missed": sum(by_q[accession] == "yes" for accession in said_yes),
    }


def measured_models(
    answers: list[dict], instructions: str, accessions: list[str]
) -> dict[str, dict]:
    """For each model that answered with these instructions: its answers by filing."""
    measured = {}
    for model in ORDER:
        of_model = answers_of(answers, model, instructions, accessions)
        if of_model:
            measured[model] = of_model
    return measured


def rows_of_use(sets: list[dict], reference: list[dict], use: str) -> list[dict]:
    wanted = {row["accession"] for row in sets if row["use"] == use}
    return [row for row in reference if row["accession"] in wanted]


def build_report(
    store,
    data_folder: Path = DATA_FOLDER,
    sets_path: Path = SETS_PATH,
    reference_path: Path = REFERENCE_PATH,
    instructions_path: Path = INSTRUCTIONS_PATH,
    party_check_path: Path = PARTY_CHECK_PATH,
) -> str:
    data_folder = Path(data_folder)
    sets = read_rows(sets_path)
    ciks = {row["accession"]: row["cik"] for row in sets}
    reference = rows_of_use(sets, read_rows(reference_path), FOR_TEST)
    instructions = checksum(Path(instructions_path).read_text())
    measured = measured_models(
        read_rows(data_folder / SETS_ANSWERS_NAME),
        instructions,
        [row["accession"] for row in reference],
    )
    lines = [
        "# The fields: the numbers",
        "",
        (
            "Written by `python -m fields.report` from the files in `fields/data/` "
            "and the run log in the table `field_runs`. "
            "Do not edit this file by hand. What the numbers mean is in "
            "`docs/fields-and-quality.md`, what each field means in `docs/fields.md`."
        ),
        "",
        *sets_part(sets, read_rows(reference_path)),
        (
            "The answers counted here were given with the instructions of the "
            f"checksum `{instructions}` (`fields/instructions.md`). A field agrees "
            "when the model's value is the reference's value (T13): for the other "
            "party after lower case, without punctuation and without words such as "
            '"Inc." and "Corp.", one of the spellings the reference lists; for the '
            "amount the same kind, number and unit."
        ),
        "",
    ]
    if not measured:
        lines += ["## The test set", "", NOT_YET, ""]
    for model, answers in measured.items():
        lines += model_part(model, reference, answers, ciks)
    lines += [
        *choice_part(reference, measured),
        *cross_check_part(reference, measured),
        *second_reading_part(data_folder),
        *party_check_part(data_folder, party_check_path),
        *cost_part(store, data_folder),
    ]
    return "\n".join(lines).rstrip("\n") + "\n"


def instructions_comparison(
    data_folder: Path = DATA_FOLDER,
    sets_path: Path = SETS_PATH,
    reference_path: Path = REFERENCE_PATH,
) -> str:
    """The comparison for the filings set aside for writing the instructions.

    One block for each version of the instructions that a model answered with.
    """
    sets = read_rows(sets_path)
    ciks = {row["accession"]: row["cik"] for row in sets}
    reference = rows_of_use(sets, read_rows(reference_path), FOR_INSTRUCTIONS)
    accessions = [row["accession"] for row in reference]
    answers = [
        row
        for row in read_rows(Path(data_folder) / SETS_ANSWERS_NAME)
        if row["accession"] in set(accessions)
    ]
    lines = []
    versions = dict.fromkeys((row["model"], row["instructions"]) for row in answers)
    for model, version in versions:
        of_version = answers_of(answers, model, version, accessions)
        lines += [
            f"## {MODELS[model][1]}, instructions `{version}`",
            "",
            *agreement_table(reference, of_version),
            *quotes_lines(of_version),
            *differing_table(reference, of_version, ciks),
        ]
    return "\n".join(lines) or "No answer for these filings yet."


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args == ["instructions"]:
        print(instructions_comparison())
        return 0
    if args:
        print(__doc__)
        return 2
    try:
        text = build_report(open_store())
    except StoreError as problem:
        print(f"{problem}. Nothing was written.", file=sys.stderr)
        return 1
    NUMBERS_PATH.write_text(text)
    print(f"{NUMBERS_PATH} written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
