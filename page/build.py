"""Writes the page of AI Money Wire from the data files (spec 005).

Usage:
    python -m page.build

Reads the filings in collector/data and the answers in extraction/data, and
writes page/site/index.html. It sends no request and needs no key. The page
holds no time of writing, so building again without new data changes nothing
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
from extraction.files import DATA_FOLDER as EXTRACTION_DATA_FOLDER
from extraction.files import INSTRUCTIONS_PATH, MODELS, RUN_LOG_NAME, read_prices
from extraction.report import (
    answer_labels,
    chosen_model,
    model_results,
    read_measurement,
    thresholds,
)
from labelled_set.files import LABELS_CLAUDE_PATH, SET_PATH
from source_check.coverage import primary_document_address
from source_check.crosscheck import index_page_address
from source_check.report import percent

FOLDER = Path(__file__).parent
PAGE_PATH = FOLDER / "site" / "index.html"

NAME = "AI Money Wire"
# The public repository and its files, decided in spec 005
REPOSITORY = "https://github.com/qmalikGH/ai-money-wire"
RULE = f"{REPOSITORY}/blob/main/docs/ai-deal-rule.md"
METHOD = f"{REPOSITORY}/blob/main/docs/extraction.md"
NUMBERS = f"{REPOSITORY}/blob/main/docs/extraction-numbers.md"
# The page with the legal notice and the privacy notice. The workflow writes it
# when it publishes the page, because the legal notice is kept as a secret.
LEGAL_PAGE = "legal.html"

# The answers the table shows, in this order within a filing day (spec 005)
SHOWN_LABELS = ("yes", "borderline")
# The columns of the accuracy table, as in docs/extraction-numbers.md
ANSWER_COLUMNS = ("yes", "borderline", "no", "failed")
REFERENCE_LABELS = ("yes", "borderline", "no")
# A run of the answer program for one filing day, not for the measurement set
FILING_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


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


def table_rows(answers: list[dict], filings: dict[str, dict]) -> list[dict]:
    """The answers "yes" and "borderline" whose quote was found word for word.

    Newest filing day first, within a day "yes" before "borderline", then by
    company. An answer whose quote was not found, or names a person, is left out.
    """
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

    Counted as in the table "The filings of 2026-12-01 to 12-04" of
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


def link(address: str, text: str) -> str:
    return f'<a href="{escape(address)}">{escape(text)}</a>'


STYLE = """\
body {
  font-family: system-ui, sans-serif;
  line-height: 1.5;
  color: #1b1b1b;
  max-width: 72rem;
  margin: 0 auto;
  padding: 1rem;
}
h1 { margin-bottom: 0.25rem; }
.scroll { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; margin: 0.5rem 0 1.5rem; }
th, td {
  border-bottom: 1px solid #d0d0d0;
  padding: 0.4rem 0.6rem;
  text-align: left;
  vertical-align: top;
}
th { background: #f2f2f2; }
td.number, th.number { text-align: right; }
.label { font-weight: bold; white-space: nowrap; }
.day { white-space: nowrap; }
footer { border-top: 1px solid #d0d0d0; margin-top: 2rem; padding-top: 0.5rem; }
/* On a phone, each filing becomes a block, with the quote on a line of its own */
@media (max-width: 40rem) {
  body { padding: 0.75rem; }
  th, td { padding: 0.3rem 0.4rem; }
  table.filings, table.filings tbody, table.filings tr { display: block; }
  table.filings thead { display: none; }
  table.filings tr { border-bottom: 1px solid #d0d0d0; padding: 0.5rem 0; }
  table.filings td { display: inline; border: 0; padding: 0 0.5rem 0 0; }
  table.filings td.quote { display: block; padding: 0.25rem 0; }
}
"""


def intro_part(model_name: str) -> list[str]:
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
            "<p>Nobody checked these answers by hand. How often the model is right "
            "was measured on other filings (see below). Nothing on this page is "
            "investment advice.</p>"
        ),
    ]


def run_part(run_time: str, days: list[str]) -> list[str]:
    first, last = min(days), max(days)
    span = first if first == last else f"{first} to {last}"
    return [
        (
            f"<p>Last run: {escape(run_time)}. Filing days read: {len(days)}, "
            f"{escape(span)}. For now each run is started by hand. A daily run is "
            "planned.</p>"
        ),
    ]


def rows_part(rows: list[dict]) -> list[str]:
    lines = [
        '<h2>Filings labelled "yes" or "borderline"</h2>',
        '<div class="scroll">',
        '<table class="filings">',
        (
            "<thead><tr><th>Filing day</th><th>Company</th><th>Answer</th>"
            "<th>Quote</th><th>Filing</th></tr></thead>"
        ),
        "<tbody>",
    ]
    for row in rows:
        quote = "“" + row["quote"] + "”"
        lines.append(
            "<tr>"
            f'<td class="day">{escape(row["day"])}</td>'
            f"<td>{escape(row['company'])}</td>"
            f'<td class="label">{escape(row["label"])}</td>'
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
            "deals of the measurement set were large ones that were in the news, and "
            "how often it agrees with a person rather than with Claude. More in "
            f"{link(METHOD, 'the method')} and {link(NUMBERS, 'the numbers')}.</p>"
        ),
    ]
    return lines


def footer_part() -> list[str]:
    links = [
        link(RULE, "The rule"),
        link(NUMBERS, "The numbers"),
        link(REPOSITORY, "The code"),
        link(LEGAL_PAGE, "Legal notice"),
        link(LEGAL_PAGE + "#privacy", "Privacy"),
    ]
    return [
        "<footer>",
        "<p>" + " · ".join(links) + "</p>",
        "<p>Source of the filings: the SEC's EDGAR system.</p>",
        "</footer>",
    ]


def render(
    model_name: str,
    rows: list[dict],
    counts: list[dict],
    run_time: str,
    result: dict,
) -> str:
    lines = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{escape(NAME)}</title>",
        "<style>",
        STYLE.rstrip("\n"),
        "</style>",
        "</head>",
        "<body>",
        "<header>",
        f"<h1>{escape(NAME)}</h1>",
        "<p>AI deals in the filings of US companies, with the quote behind every row.</p>",
        "</header>",
        "<main>",
        *intro_part(model_name),
        *run_part(run_time, [count["day"] for count in counts]),
        *rows_part(rows),
        *counts_part(counts),
        *accuracy_part(result, model_name),
        "</main>",
        *footer_part(),
        "</body>",
        "</html>",
    ]
    return "\n".join(lines) + "\n"


def build_page(
    data_folder: Path = EXTRACTION_DATA_FOLDER,
    collector_folder: Path = COLLECTOR_DATA_FOLDER,
    set_path: Path = SET_PATH,
    labels_path: Path = LABELS_CLAUDE_PATH,
    instructions_path: Path = INSTRUCTIONS_PATH,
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
    return render(
        MODELS[model][1],
        table_rows(answers, filings),
        counts_per_day(answers, filings),
        last_run(read_rows(Path(data_folder) / RUN_LOG_NAME)),
        accuracy(measurement, model),
    )


def main() -> int:
    PAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    PAGE_PATH.write_text(build_page())
    print(f"written: {PAGE_PATH.relative_to(FOLDER.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
