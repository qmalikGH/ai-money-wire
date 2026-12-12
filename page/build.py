"""Writes the pages of AI Money Wire from the data files (spec 005).

Usage:
    python -m page.build

Reads the filings in collector/data, the answers in extraction/data and the
labels of a person in fresh_sample/data (spec 007), and writes
page/site/index.html. Writes the privacy notice of page/privacy.py into
page/site/privacy.html. It sends no request and needs no key. The pages hold no
time of writing, so building again without new data changes nothing
(criterion 1).

Every value from the data goes through html.escape, so a quote or a company
name can never add markup to the page.
"""

import re
import sys
from collections import Counter
from datetime import date, datetime
from html import escape
from pathlib import Path

from collector.files import DATA_FOLDER as COLLECTOR_DATA_FOLDER
from collector.files import read_rows
from daily.files import BY_SCHEDULE, PASSED
from daily.files import RUN_LOG_PATH as DAILY_RUN_LOG_PATH
from extraction.files import DATA_FOLDER as EXTRACTION_DATA_FOLDER
from extraction.files import INSTRUCTIONS_PATH, MODELS, RUN_LOG_NAME, read_prices
from extraction.report import (
    answer_labels,
    chosen_model,
    model_results,
    read_measurement,
    thresholds,
)
from fresh_sample.files import LABELS_Q_PATH, ROW, SAMPLE_PATH
from labelled_set.files import LABELS_CLAUDE_PATH, SET_PATH
from page.frame import (
    METHOD,
    NAME,
    NUMBERS,
    PERSON_NUMBERS,
    PERSON_RESULTS,
    RULE,
    document,
    footer_part,
    link,
)
from page.privacy import privacy_page
from source_check.coverage import primary_document_address
from source_check.crosscheck import index_page_address
from source_check.report import percent

FOLDER = Path(__file__).parent
PAGE_PATH = FOLDER / "site" / "index.html"
PRIVACY_PATH = FOLDER / "site" / "privacy.html"

# The answers the table shows, in this order within a filing day (spec 005)
SHOWN_LABELS = ("yes", "borderline")
# The columns of the accuracy table, as in docs/extraction-numbers.md
ANSWER_COLUMNS = ("yes", "borderline", "no", "failed")
REFERENCE_LABELS = ("yes", "borderline", "no")
# A run of the answer program for one filing day, not for the measurement set
FILING_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
# What the column "Person" says for a row that no person labelled
NOT_CHECKED = "not checked"


# Reading the data


def read_filings(collector_folder: Path = COLLECTOR_DATA_FOLDER) -> dict[str, dict]:
    """Every filing the Collector stored, by accession number."""
    filings = {}
    for path in sorted(Path(collector_folder).glob("filings-*.csv")):
        filings.update({row["accession"]: row for row in read_rows(path)})
    return filings


def read_answers(
    model: str, instructions: str, data_folder: Path = EXTRACTION_DATA_FOLDER
) -> list[dict]:
    """The answers of one model for the filings of the Collector.

    Only answers given with the instructions as they are now count, as in the
    report of package 004. The file of the measurement set is not read.
    """
    answers = []
    for path in sorted(Path(data_folder).glob("answers-????-??.csv")):
        answers += [
            row
            for row in read_rows(path)
            if row["model"] == model and row["instructions"] == instructions
        ]
    return answers


# What the page shows


def person_check(
    answers: list[dict],
    sample_path: Path = SAMPLE_PATH,
    labels_path: Path = LABELS_Q_PATH,
) -> dict:
    """What a person found who labelled a sample of the filings (spec 007).

    Counted as in docs/fresh-sample-numbers.md. Each filing of the sample has
    three labels: the model's answer, the person's first label, and the
    person's label after the second look. Where the two agreed at once there
    was no second look, and the first label stays. The page calls Q "a
    person" and names nobody.
    """
    model = {answer["accession"]: answer["label"] for answer in answers}
    labels = {row["accession"]: row for row in read_rows(labels_path)}
    entries = []
    for row in read_rows(sample_path):
        label = labels[row["accession"]]
        entries.append(
            {
                "accession": row["accession"],
                "day": row["day"],
                "is_row": row["group"] == ROW,
                "model": model[row["accession"]],
                "first": label["label"],
                "final": label["second_look"] or label["label"],
            }
        )
    rows = [entry for entry in entries if entry["is_row"]]
    others = [entry for entry in entries if not entry["is_row"]]
    differed = [entry for entry in entries if entry["first"] != entry["model"]]

    def same(of: list[dict], key: str) -> int:
        return sum(entry[key] == entry["model"] for entry in of)

    days = sorted(entry["day"] for entry in entries)
    return {
        # The person's label after the second look, by accession number
        "labels": {entry["accession"]: entry["final"] for entry in entries},
        "first_day": days[0],
        "last_day": days[-1],
        "filings": len(entries),
        "rows": len(rows),
        "others": len(others),
        "first_same": same(entries, "first"),
        "first_same_rows": same(rows, "first"),
        "differed": len(differed),
        "changed_to_model": same(differed, "final"),
        "final_same": same(entries, "final"),
        "final_same_rows": same(rows, "final"),
        "others_yes": sum(entry["final"] == "yes" for entry in others),
    }


def table_rows(
    answers: list[dict], filings: dict[str, dict], person: dict[str, str] | None = None
) -> list[dict]:
    """The answers "yes" and "borderline" whose quote was found word for word.

    Newest filing day first, within a day "yes" before "borderline", then by
    company. An answer whose quote was not found, names a person or was too
    long is left out. "person" holds the labels a person gave, by accession
    number. A row without one says "not checked".
    """
    person = person or {}
    rows = []
    for answer in answers:
        if answer["status"] != "answered" or answer["label"] not in SHOWN_LABELS:
            continue
        if answer["quote_check"] != "found":
            continue
        accession = answer["accession"]
        filing = filings[accession]
        rows.append(
            {
                "accession": accession,
                "day": filing["day"],
                "company": filing["company"],
                "form": filing["form"],
                "label": answer["label"],
                "person": person.get(accession, NOT_CHECKED),
                "quote": answer["quote"],
                "quote_address": primary_document_address(
                    filing["cik"], accession, answer["document"]
                ),
                "filing_address": index_page_address(filing["cik"], accession),
            }
        )

    def order(row: dict) -> tuple:
        newest_first = -date.fromisoformat(row["day"]).toordinal()
        label = SHOWN_LABELS.index(row["label"])
        return (newest_first, label, row["company"].lower(), row["accession"])

    return sorted(rows, key=order)


def counts_per_day(answers: list[dict], filings: dict[str, dict]) -> list[dict]:
    """For each filing day: the filings with an answer, and how many got each one.

    Counted as in the table "The filings per filing day" of
    docs/extraction-numbers.md. Newest day first.
    """
    days = sorted({filings[row["accession"]]["day"] for row in answers}, reverse=True)
    counts = []
    for day in days:
        of_day = [row for row in answers if filings[row["accession"]]["day"] == day]
        labels = Counter(answer_labels(of_day).values())
        counts.append(
            {
                "day": day,
                "filings": len(of_day),
                "yes": labels["yes"],
                "borderline": labels["borderline"],
                "no": labels["no"],
                "failed": labels["failed"],
            }
        )
    return counts


def last_run(runs: list[dict]) -> str:
    """The time of the newest run for a filing day, for example "2026-12-06 19:35 UTC".

    The name of a run holds the time it started, for example
    "answer-20261206T193548Z".
    """
    times = [
        datetime.strptime(row["run"].removeprefix("answer-"), "%Y%m%dT%H%M%SZ")
        for row in runs
        if FILING_DAY.fullmatch(row["filings"])
    ]
    return max(times).strftime("%Y-%m-%d %H:%M UTC")


def accuracy(measurement: dict, model: str) -> dict:
    """Reference label against answer on the measurement set, and the quotes found.

    Counted as in the table of the model in docs/extraction-numbers.md.
    """
    rows = measurement["answers"][model]
    answers = answer_labels(rows)
    accessions = measurement["accessions"]
    reference = measurement["reference"]
    found, quoted, _ = thresholds(accessions, reference, rows)["t8"]
    return {
        "filings": len(accessions),
        "counts": Counter(
            (reference[a], answers.get(a, "missing")) for a in accessions
        ),
        "found": found,
        "quoted": quoted,
    }


# The HTML


def intro_part(model_name: str, check: dict) -> list[str]:
    return [
        (
            "<p>Every 8-K and 8-K/A that US companies filed with the SEC on the filing "
            f"days below was read by a language model, {escape(model_name)}. It "
            f"labelled each filing under a {link(RULE, 'written rule')}: does the "
            "filing report an AI deal?</p>"
        ),
        "<ul>",
        (
            "<li><strong>yes</strong>: the filing states an agreement with a specific "
            "other party, money or capacity under it, and AI as its stated purpose.</li>"
        ),
        (
            "<li><strong>borderline</strong>: two of the three are stated, and the "
            "third is unclear.</li>"
        ),
        "</ul>",
        (
            '<p>The table lists every filing labelled "yes" or "borderline", with a '
            "quote that a program found word for word in the filing. The page shows "
            "what the filings say. It does not judge the deals.</p>"
        ),
        (
            f"<p>A person labelled the rows of {escape(check['first_day'])} to "
            f"{escape(check['last_day'])} by hand. The column “Person” shows that "
            "label, after a second look (see below). Where it says "
            f"“{NOT_CHECKED}”, only the model read the filing. How often the model "
            "is right was measured on other filings (see below). Nothing on this "
            "page is investment advice.</p>"
        ),
    ]


def how_runs_start(daily_runs: list[dict]) -> str:
    """One sentence on who starts the runs, from the log of the daily run.

    It changes by itself with the first run that the schedule started and
    that passed its checks (spec 008). A run that failed leaves the page alone.
    """
    if any(
        row["started_by"] == BY_SCHEDULE and row["outcome"] in PASSED
        for row in daily_runs
    ):
        return "A run starts by itself every day, without a person."
    return "For now each run is started by hand. A daily run is planned."


def run_part(run_time: str, days: list[str], starts: str) -> list[str]:
    first, last = min(days), max(days)
    span = first if first == last else f"{first} to {last}"
    return [
        (
            f"<p>Last run: {escape(run_time)}. Filing days read: {len(days)}, "
            f"{escape(span)}. {escape(starts)}</p>"
        ),
    ]


def rows_part(rows: list[dict]) -> list[str]:
    lines = [
        '<h2>Filings labelled "yes" or "borderline"</h2>',
        '<div class="scroll">',
        '<table class="filings">',
        (
            "<thead><tr><th>Filing day</th><th>Company</th><th>Model</th>"
            "<th>Person</th><th>Quote</th><th>Filing</th></tr></thead>"
        ),
        "<tbody>",
    ]
    for row in rows:
        quote = "“" + row["quote"] + "”"
        lines.append(
            "<tr>"
            f'<td class="day">{escape(row["day"])}</td>'
            f"<td>{escape(row['company'])}</td>"
            f'<td class="label model">{escape(row["label"])}</td>'
            f'<td class="label person">{escape(row["person"])}</td>'
            f'<td class="quote">{link(row["quote_address"], quote)}</td>'
            f"<td>{link(row['filing_address'], row['form'])}</td>"
            "</tr>"
        )
    lines += ["</tbody>", "</table>", "</div>"]
    if not rows:
        lines.append('<p>No filing has been labelled "yes" or "borderline" yet.</p>')
    return lines


def counts_part(counts: list[dict]) -> list[str]:
    lines = [
        "<h2>Filings read per filing day</h2>",
        '<div class="scroll">',
        "<table>",
        (
            '<thead><tr><th>Filing day</th><th class="number">Filings</th>'
            '<th class="number">yes</th><th class="number">borderline</th>'
            '<th class="number">no</th><th class="number">Failed</th></tr></thead>'
        ),
        "<tbody>",
    ]
    for count in counts:
        cells = "".join(
            f'<td class="number">{count[key]}</td>'
            for key in ("filings", "yes", "borderline", "no", "failed")
        )
        lines.append(f'<tr><td class="day">{escape(count["day"])}</td>{cells}</tr>')
    lines += ["</tbody>", "</table>", "</div>"]
    return lines


def accuracy_part(result: dict, model_name: str) -> list[str]:
    counts = result["counts"]
    columns = list(ANSWER_COLUMNS)
    if any(answer == "missing" for _, answer in counts):
        columns.append("missing")
    header = "".join(f'<th class="number">Answer {c}</th>' for c in columns)
    lines = [
        "<h2>How often the model is right</h2>",
        (
            f"<p>Before it read new filings, {escape(model_name)} labelled the "
            f"{result['filings']} filings of a measurement set. Claude had labelled "
            "them before, under the same rule: that is the reference. The table "
            "compares the two.</p>"
        ),
        '<div class="scroll">',
        "<table>",
        (
            f"<thead><tr><th>Reference</th>{header}"
            '<th class="number">All</th></tr></thead>'
        ),
        "<tbody>",
    ]
    for label in REFERENCE_LABELS:
        cells = "".join(
            f'<td class="number">{counts[(label, column)]}</td>' for column in columns
        )
        total = sum(counts[(label, column)] for column in columns)
        lines.append(f'<tr><td>{label}</td>{cells}<td class="number">{total}</td></tr>')
    share = percent(result["found"] / result["quoted"]) if result["quoted"] else "-"
    lines += [
        "</tbody>",
        "</table>",
        "</div>",
        (
            f'<p>Quotes of a "yes" or "borderline" found word for word: '
            f"{result['found']} of {result['quoted']} ({share}).</p>"
        ),
        (
            "<p>Not measured: how well the model does on small deals, because most "
            "deals of the measurement set were large ones that were in the news. "
            "The reference is Claude's reading of the rule, not a person's. More in "
            f"{link(METHOD, 'the method')} and {link(NUMBERS, 'the numbers')}.</p>"
        ),
    ]
    return lines


def person_part(check: dict) -> list[str]:
    """What a person found, with the numbers of both readings side by side."""
    span = f"{escape(check['first_day'])} to {escape(check['last_day'])}"
    return [
        "<h2>What a person found</h2>",
        (
            f"<p>A person labelled {check['filings']} filings of {span} under the "
            "same rule, without seeing the model's answers: the "
            f"{check['rows']} rows of the table above and {check['others']} filings "
            "that the model answered “no”.</p>"
        ),
        (
            "<p>On the first reading the person gave the model's label to "
            f"{check['first_same_rows']} of the {check['rows']} rows, and to "
            f"{check['first_same']} of all {check['filings']} filings. The person "
            f"then looked again at the {check['differed']} filings where the two "
            "differed, with the model's quote in front, and changed "
            f"{check['changed_to_model']} labels to the model's. After this second "
            f"look the two agree on {check['final_same_rows']} of the "
            f"{check['rows']} rows, and on {check['final_same']} of all "
            f"{check['filings']} filings.</p>"
        ),
        (
            f"<p>Of the {check['others']} filings that the model answered “no”, "
            f"the person labelled {check['others_yes'] or 'none'} as “yes”.</p>"
        ),
        (
            "<p>Not measured: whether the second look found what the person had "
            "overlooked or drew the person towards the model, and what a second "
            f"person would find. More in {link(PERSON_RESULTS, 'the results of the check')} "
            f"and {link(PERSON_NUMBERS, 'its numbers')}.</p>"
        ),
    ]


def render(
    model_name: str,
    rows: list[dict],
    counts: list[dict],
    run_time: str,
    result: dict,
    check: dict,
    starts: str,
) -> str:
    body = [
        "<header>",
        f"<h1>{escape(NAME)}</h1>",
        "<p>AI deals in the filings of US companies, with the quote behind every row.</p>",
        "</header>",
        "<main>",
        *intro_part(model_name, check),
        *run_part(run_time, [count["day"] for count in counts], starts),
        *rows_part(rows),
        *counts_part(counts),
        *accuracy_part(result, model_name),
        *person_part(check),
        "</main>",
        *footer_part(),
    ]
    return document(NAME, body)


def build_page(
    data_folder: Path = EXTRACTION_DATA_FOLDER,
    collector_folder: Path = COLLECTOR_DATA_FOLDER,
    set_path: Path = SET_PATH,
    labels_path: Path = LABELS_CLAUDE_PATH,
    instructions_path: Path = INSTRUCTIONS_PATH,
    sample_path: Path = SAMPLE_PATH,
    labels_q_path: Path = LABELS_Q_PATH,
    daily_run_log: Path = DAILY_RUN_LOG_PATH,
) -> str:
    measurement = read_measurement(
        data_folder, set_path, labels_path, instructions_path
    )
    model = chosen_model(model_results(measurement, read_prices()))
    if model is None:
        raise SystemExit(
            "No model is chosen (spec 004), so the page has nothing to show."
        )
    answers = read_answers(model, measurement["instructions"], data_folder)
    filings = read_filings(collector_folder)
    check = person_check(answers, sample_path, labels_q_path)
    return render(
        MODELS[model][1],
        table_rows(answers, filings, check["labels"]),
        counts_per_day(answers, filings),
        last_run(read_rows(Path(data_folder) / RUN_LOG_NAME)),
        accuracy(measurement, model),
        check,
        how_runs_start(read_rows(daily_run_log)),
    )


def main() -> int:
    PAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    for path, page in [(PAGE_PATH, build_page()), (PRIVACY_PATH, privacy_page())]:
        path.write_text(page)
        print(f"written: {path.relative_to(FOLDER.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
