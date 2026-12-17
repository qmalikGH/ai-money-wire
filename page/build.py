"""Writes the pages of AI Money Wire from the data files (spec 005).

Usage:
    python -m page.build

Reads the filings, the answers, the fields of each row, the deals and the
logs from the database (spec 014), and the measurements from the files of
the packages: the labels of a person in fresh_sample/data (spec 007) and the
measurement of the fields in fields/data (spec 009). Writes the start page of
page/story.py into page/site/index.html (spec 018), the report of
page/dashboard.py into page/site/report.html, and the page of all filings
into page/site/filings.html. Writes the privacy notice of
page/privacy.py into page/site/privacy.html, and the page "Earlier deals" of
page/earlier.py into page/site/earlier.html (spec 010). The top of the page
of all filings, with the map of the deals, comes from page/overview.py and
page/map.py (spec 013). It needs
SUPABASE_URL and no key for the model. The pages hold no time of writing, so
building again without new data changes nothing (criterion 1). A test builds
the pages from the copy of the tables in data/ and compares them with the
committed ones.

Every value from the data goes through html.escape, so a quote or a company
name can never add markup to the page.
"""

import re
import sys
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from html import escape
from pathlib import Path

from collector.files import read_rows
from daily.files import BY_SCHEDULE, PASSED
from database.store import StoreError, open_store
from earlier.files import CHECKS_PATH as EARLIER_CHECKS
from earlier.files import PAGE_STARTS
from earlier.report import read_csv
from earlier.report import t17 as earlier_t17
from extraction.answer import READ_IN_PART
from extraction.files import DATA_FOLDER as EXTRACTION_DATA_FOLDER
from extraction.files import INSTRUCTIONS_PATH, MODELS, read_prices
from extraction.report import (
    answer_labels,
    chosen_model,
    model_results,
    read_measurement,
    thresholds,
)
from fields import report as fields_report
from fields.answer import ANSWERED
from fields.files import DATA_FOLDER as FIELDS_DATA_FOLDER
from fields.sets import FIRST_DAY, LAST_DAY
from fields.values import AMOUNT_NONE, FIELDS, NOT_STATED
from fresh_sample.files import LABELS_Q_PATH, ROW, SAMPLE_PATH
from labelled_set.files import LABELS_CLAUDE_PATH, SET_PATH
from page import overview as overview_part
from page.corrections import corrected
from page.dashboard import dashboard_page
from page.details import Details
from page.earlier import earlier_page
from page.frame import (
    DEALS_RESULTS,
    EARLIER_PAGE,
    FIELDS_MEANING,
    FIELDS_NUMBERS,
    FIELDS_RESULTS,
    FILINGS_PAGE,
    FILTER,
    HOME_PAGE,
    METHOD,
    NAME,
    NUMBERS,
    PERSON_NUMBERS,
    PERSON_RESULTS,
    REPORT_PAGE,
    RULE,
    SOURCES_RESULTS,
    card,
    document,
    footer_part,
    header_part,
    link,
)
from page.map import build_map, company_names, deal_facts, earlier_facts
from page.privacy import privacy_page
from page.story import story_page
from page.story_data import story_data
from source_check.coverage import primary_document_address
from source_check.crosscheck import index_page_address
from source_check.report import percent

FOLDER = Path(__file__).parent
STORY_PATH = FOLDER / "site" / HOME_PAGE
# The report that Q asked for on 2026-12-14
DASHBOARD_PATH = FOLDER / "site" / REPORT_PAGE
FILINGS_PATH = FOLDER / "site" / FILINGS_PAGE
PRIVACY_PATH = FOLDER / "site" / "privacy.html"
EARLIER_PATH = FOLDER / "site" / EARLIER_PAGE

# The answers the table shows, in this order within a filing day (spec 005)
SHOWN_LABELS = ("yes", "borderline")
# The forms the page counts, each with its amendment (spec 011)
FORMS_READ = ("8-K", "6-K", "10-Q")
# The columns of the accuracy table, as in docs/extraction-numbers.md
ANSWER_COLUMNS = ("yes", "borderline", "no", "failed")
REFERENCE_LABELS = ("yes", "borderline", "no")
# A run of the answer program for one filing day, not for the measurement set
FILING_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
# What the column "Person" says for a row that no person labelled
NOT_CHECKED = "not checked"

# The fields of a row (spec 009), as the page names them
FIELD_NAMES = {
    "other_party": "Other party",
    "who_pays": "Who pays",
    "kind": "Kind",
    "amount": "Amount",
    "status": "Status",
}
# A field whose value was not stored: its quote was not found or names a person
NOT_CONFIRMED = "not confirmed"
# A row whose fields were not asked for yet, or whose answer failed
NO_FIELDS = "not recorded yet"


# Reading the data


def read_filings(store) -> dict[str, dict]:
    """Every filing the Collector stored, by accession number."""
    return {row["accession"]: row for row in store.rows("filings")}


def read_answers(store, model: str, instructions: str) -> list[dict]:
    """The answers of one model for the filings of the Collector.

    Only answers given with the instructions as they are now count, as in the
    report of package 004. The file of the measurement set is not read.
    """
    return [
        row
        for row in store.rows("answers")
        if row["model"] == model and row["instructions"] == instructions
    ]


def read_fields(store) -> dict[str, dict]:
    """The stored fields of the rows of the page, by accession number.

    Only an answer that did not fail. A row without one is shown without fields.
    A value that was checked against its filing and found wrong is corrected
    (page/corrections.csv).
    """
    return {
        row["accession"]: row
        for row in corrected(store.rows("fields"))
        if row["state"] == ANSWERED
    }


def read_deals(store) -> tuple[dict, dict]:
    """The deal of every filing, and the companies of every deal (spec 012)."""
    deal_of = {row["accession"]: row["deal"] for row in store.rows("deal_filings")}
    names = {row["deal"]: row["companies"] for row in store.rows("deals")}
    return deal_of, names


# What the page shows


def amount_text(stored: dict) -> str:
    """The amount as a visitor reads it, for example "up to 220,000,000 USD"."""
    if stored["amount_stated"] == AMOUNT_NONE:
        return "none stated"
    number = f"{Decimal(stored['amount']):,}"
    start = "up to " if stored["amount_stated"] == "up to" else ""
    return f"{start}{number} {stored['amount_unit']}"


def who_pays_text(stored: dict, company: str, other_party: str) -> str:
    """Who pays and who receives, with the filer's name as the SEC gives it."""
    if stored["who_pays"] == "the filer":
        return f"{company} pays, {other_party} receives"
    if stored["who_pays"] == "the other party":
        return f"{other_party} pays, {company} receives"
    if stored["who_pays"] == "both":
        return "both pay"
    return NOT_STATED


def field_lines(stored: dict, filing: dict, shown: tuple[str, ...]) -> list[dict]:
    """One line for each field that the page shows: its name, value, quote and link.

    A field whose value was not stored says "not confirmed" and has no quote.
    """
    other_party = "the other party"
    named = stored["other_party"] not in ("", NOT_STATED)
    if "other_party" in shown and named:
        other_party = stored["other_party"]
    values = {
        "other_party": stored["other_party"],
        "who_pays": who_pays_text(stored, filing["company"], other_party),
        "kind": stored["kind"],
        "amount": amount_text(stored) if stored["amount_stated"] else "",
        "status": stored["status"],
    }
    lines = []
    for field in FIELDS:
        if field not in shown:
            continue
        key = "amount_stated" if field == "amount" else field
        confirmed = bool(stored[key])
        quote = stored[f"{field}_quote"] if confirmed else ""
        lines.append(
            {
                "name": FIELD_NAMES[field],
                "value": values[field] if confirmed else NOT_CONFIRMED,
                "quote": quote,
                "quote_address": primary_document_address(
                    filing["cik"], filing["accession"], stored[f"{field}_document"]
                )
                if quote
                else "",
            }
        )
    return lines


def read_in_part(answers: list[dict], fields: dict[str, dict]) -> int:
    """The filings that were too long for the model and were read in part."""
    rows = [*answers, *fields.values()]
    return len({row["accession"] for row in rows if row.get("reason") == READ_IN_PART})


def missed_deals(answers: list[dict], filings: dict[str, dict], data_folder: Path):
    """The result of T15 with the rows "yes" of its days, or None before it is there."""
    result = fields_report.missed_deals(data_folder)
    if result is None:
        return None
    rows_yes = sum(
        answer["status"] == "answered"
        and answer["label"] == "yes"
        and FIRST_DAY <= filings[answer["accession"]]["day"] <= LAST_DAY
        for answer in answers
    )
    return result | {"rows_yes": rows_yes, "first_day": FIRST_DAY, "last_day": LAST_DAY}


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
    answers: list[dict],
    filings: dict[str, dict],
    person: dict[str, str] | None = None,
    fields: dict[str, dict] | None = None,
    shown: tuple[str, ...] = (),
) -> list[dict]:
    """The answers "yes" and "borderline" whose quote was found word for word.

    Newest filing day first, within a day "yes" before "borderline", then by
    company. An answer whose quote was not found, names a person or was too
    long is left out. "person" holds the labels a person gave, by accession
    number. A row without one says "not checked". "fields" holds the stored
    fields by accession number, and "shown" the fields that passed their
    threshold. A row without stored fields has None in their place.
    """
    person = person or {}
    fields = fields or {}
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
                "fields": field_lines(fields[accession], filing, shown)
                if accession in fields
                else None,
            }
        )

    def order(row: dict) -> tuple:
        newest_first = -date.fromisoformat(row["day"]).toordinal()
        label = SHOWN_LABELS.index(row["label"])
        return (newest_first, label, row["company"].lower(), row["accession"])

    return sorted(rows, key=order)


def deal_groups(rows: list[dict], deal_of: dict, names: dict) -> list[dict]:
    """The rows of the table under their deals (spec 012).

    A deal stands where its first row stands in the order of the rows, and
    its filings keep that order. A row that has no deal yet stands as a deal
    of its own, named by its company.
    """
    groups: dict[str, dict] = {}
    for row in rows:
        deal = deal_of.get(row["accession"], row["accession"])
        if deal not in groups:
            groups[deal] = {
                "deal": deal,
                "companies": names.get(deal, row["company"]),
                "rows": [],
            }
        groups[deal]["rows"].append(row)
    return list(groups.values())


def deal_heading(group: dict) -> str:
    """The text of the row of a deal: its companies and how many filings it has."""
    count = len(group["rows"])
    return f"{group['companies']} · {count} filing{'s' if count > 1 else ''}"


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
            "<p>Every 8-K, 6-K and 10-Q that companies filed with the SEC on the "
            "filing days below, each with its amendments, was read by a language "
            f"model, {escape(model_name)}. These are the current reports of US "
            "companies (8-K) and of foreign companies (6-K), and the quarterly "
            "reports (10-Q). Of a 10-Q it read only the paragraphs that name an agreement "
            "and an amount or an AI word, the ones a "
            f"{link(FILTER, 'filter')} keeps. It labelled each filing under a "
            f"{link(RULE, 'written rule')}: does the filing report an AI deal?</p>"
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


def earlier_part() -> list[str]:
    """The link to the deals from before the page starts (spec 010)."""
    return [
        (
            f"<p>Deals announced before {escape(PAGE_STARTS)} come from public "
            f"lists, not from the filings: see {link(EARLIER_PAGE, 'Earlier deals')}. "
            "Only a sample of them was checked against the filings.</p>"
        )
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


def fields_cell(lines: list[dict] | None) -> str:
    """The cell with the fields of a row: each value, and the quotes to open."""
    if lines is None:
        return f'<td class="fields">{escape(NO_FIELDS)}</td>'
    values = "".join(
        f"<li>{escape(line['name'])}: {escape(line['value'])}</li>" for line in lines
    )
    quotes = "".join(
        f"<li>{escape(line['name'])}: "
        f"{link(line['quote_address'], '“' + line['quote'] + '”')}</li>"
        for line in lines
        if line["quote"]
    )
    cell = f"<ul>{values}</ul>"
    if quotes:
        cell += f"<details><summary>Quotes</summary><ul>{quotes}</ul></details>"
    return f'<td class="fields">{cell}</td>'


def row_line(row: dict, with_fields: bool) -> str:
    """The line of one filing in the table."""
    quote = "“" + row["quote"] + "”"
    return (
        "<tr>"
        f'<td class="day">{escape(row["day"])}</td>'
        f"<td>{escape(row['company'])}</td>"
        f'<td class="label model">{escape(row["label"])}</td>'
        f'<td class="label person">{escape(row["person"])}</td>'
        f'<td class="quote">{link(row["quote_address"], quote)}</td>'
        f"<td>{link(row['filing_address'], row['form'])}</td>"
        f"{fields_cell(row['fields']) if with_fields else ''}"
        "</tr>"
    )


def rows_part(groups: list[dict], with_fields: bool = False) -> list[str]:
    """The table of the deals, each with its filings under it (spec 012).

    With the column "Deal" once the fields are measured.
    """
    deal = "<th>Deal</th>" if with_fields else ""
    rows = [row for group in groups for row in group["rows"]]
    columns = 7 if with_fields else 6
    lines = [
        '<h2>Deals in filings labelled "yes" or "borderline"</h2>',
        (
            f"<p>The {len(rows)} filings make {len(groups)} deals. Filings that "
            "report the same deal stand under it, and each company has one name "
            f"on this site: {link(DEALS_RESULTS, 'how deals and names are made')}.</p>"
        ),
        '<div class="scroll">',
        '<table class="filings">',
        (
            "<thead><tr><th>Filing day</th><th>Company</th><th>Model</th>"
            f"<th>Person</th><th>Quote</th><th>Filing</th>{deal}</tr></thead>"
        ),
        "<tbody>",
    ]
    for group in groups:
        lines.append(
            f'<tr class="deal" id="deal-{escape(group["deal"])}">'
            f'<th colspan="{columns}">{escape(deal_heading(group))}</th></tr>'
        )
        for row in group["rows"]:
            lines.append(row_line(row, with_fields))
    lines += ["</tbody>", "</table>", "</div>"]
    if not rows:
        lines.append('<p>No filing has been labelled "yes" or "borderline" yet.</p>')
    return lines


def forms_read(answers: list[dict], filings: dict[str, dict]) -> dict[str, int]:
    """The filings with an answer, by form. An amendment counts with its form."""
    forms = Counter(
        filings[row["accession"]]["form"].removesuffix("/A") for row in answers
    )
    return {form: forms[form] for form in FORMS_READ}


def forms_line(forms: dict[str, int]) -> str:
    """For example "Of the 3,000 filings read, 2,000 are 8-Ks, 800 6-Ks and 200 10-Qs."."""
    total = sum(forms.values())
    return (
        f"<p>Of the {total:,} filings read, {forms['8-K']:,} are 8-Ks, "
        f"{forms['6-K']:,} 6-Ks and {forms['10-Q']:,} 10-Qs, each with its "
        "amendments.</p>"
    )


def counts_part(counts: list[dict], forms: dict[str, int] | None = None) -> list[str]:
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
    if forms is not None:
        lines.append(forms_line(forms))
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
            "<p>All filings of the measurement set are 8-Ks. On 6-Ks and 10-Qs the "
            "model was not measured. Claude read the 6-Ks and 10-Qs that it labelled "
            '"yes" or "borderline" in December 2026: see '
            f"{link(SOURCES_RESULTS, 'what the 6-K and the 10-Q added')}.</p>"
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


def fields_part(numbers: dict, in_part: int) -> list[str]:
    """What the column "Deal" holds, and how often each field is right (spec 009)."""
    model_name = MODELS[numbers["model"]][1]
    second_name = MODELS[fields_report.CROSS_CHECK][1]
    rows = numbers["rows"]
    with_second = all(
        field["second"] is not None for field in numbers["fields"].values()
    )
    second_header = (
        f'<th class="number">{escape(second_name)}</th>' if with_second else ""
    )
    lines = [
        "<h2>The fields of a deal, and how often they are right</h2>",
        (
            f"<p>For each row, {escape(model_name)} also recorded five fields of the "
            "agreement that earns the filing its label: the other party, who pays, "
            "the kind of deal, the amount and the status "
            f"({link(FIELDS_MEANING, 'what each field means')}). They are in the "
            "column “Deal”. Each field has a quote of its own, which a program found "
            f"word for word in the filing. “{NOT_STATED}” means that the filing does "
            f"not say. “{NOT_CONFIRMED}” means that the model gave a value, but its "
            "quote was not found in the filing or names a person, so the value is "
            f"left out. “{NO_FIELDS}” means that the fields of the row are not "
            "stored yet.</p>"
        ),
        (
            f"<p>To measure them, the model recorded the fields of {rows} filings "
            "whose fields Claude had recorded by hand before: that is the "
            "reference. Some of them are rows of this page. "
            "No person checked the reference."
            + (
                f" In a person's place a second model, {escape(second_name)}, "
                f"recorded the same {rows} filings without seeing it."
                if with_second
                else ""
            )
            + f" The table says for how many of the {rows} filings the value is the "
            "value of the reference.</p>"
        ),
        '<div class="scroll">',
        "<table>",
        (
            f'<thead><tr><th>Field</th><th class="number">{escape(model_name)}</th>'
            f"{second_header}<th>On the page</th></tr></thead>"
        ),
        "<tbody>",
    ]
    for field in FIELDS:
        counted = numbers["fields"][field]
        second = (
            f'<td class="number">{counted["second"]} of {rows}</td>'
            if with_second
            else ""
        )
        lines.append(
            f"<tr><td>{escape(FIELD_NAMES[field])}</td>"
            f'<td class="number">{counted["agree"]} of {rows}</td>{second}'
            f"<td>{'shown' if counted['shown'] else 'not shown'}</td></tr>"
        )
    found, given = numbers["quotes_found"], numbers["quotes_given"]
    share = percent(found / given) if given else "-"
    too_long = (
        "No filing was too long for the model."
        if in_part == 0
        else f"Filings too long for the model, of which it read the first part: {in_part}."
    )
    lines += [
        "</tbody>",
        "</table>",
        "</div>",
        (
            f"<p>A field is shown when the model gives the value of the reference "
            f"for {numbers['need']} or more of the {rows} filings. Quotes of a field "
            f"found word for word: {found} of {given} ({share}). {too_long}</p>"
        ),
        (
            "<p>Not measured: whether a person would record the same values as the "
            "reference. Claude wrote the reference, and both models are Claude "
            "models, so a mistake that all of them make stays hidden. More in "
            f"{link(FIELDS_RESULTS, 'the results for the fields')} and "
            f"{link(FIELDS_NUMBERS, 'their numbers')}.</p>"
        ),
    ]
    return lines


def missed_part(missed: dict) -> list[str]:
    """The result of the second reading of the answers "no" (spec 009, T15)."""
    span = f"{escape(missed['first_day'])} to {escape(missed['last_day'])}"
    said_yes, count = missed["said_yes"], missed["missed"]
    sentences = [
        (
            f"A stronger model, {escape(MODELS[missed['reader']][1])}, read a second "
            f"time the {missed['read']} filings of {span} that the model answered “no” "
            "and whose text holds a word for AI. It answered “yes” for "
            f"{said_yes or 'none'} of them."
        )
    ]
    if said_yes:
        sentences.append(
            f"A person labelled these {said_yes} by hand, and labelled "
            f"{count or 'none'} of them “yes”."
        )
    if count:
        total = count + missed["rows_yes"]
        result = (
            f"Deals the model missed: {count}, out of {total} "
            f"({percent(count / total)}). The {total} are these {count} and the "
            f"{missed['rows_yes']} rows of the same days that the model labelled “yes”."
        )
    else:
        result = "No missed deal was found."
    return [
        "<h2>Deals the model may have missed</h2>",
        f"<p>{' '.join(sentences)}</p>",
        f"<p>{result}</p>",
        (
            "<p>Not measured: a deal in a filing without a word for AI, and a deal "
            f"that both models miss. More in {link(FIELDS_NUMBERS, 'the numbers of the fields')}."
            "</p>"
        ),
    ]


def render(
    model_name: str,
    groups: list[dict],
    counts: list[dict],
    run_time: str,
    result: dict,
    check: dict,
    starts: str,
    field_numbers: dict | None = None,
    in_part: int = 0,
    missed: dict | None = None,
    forms: dict[str, int] | None = None,
    overview: dict | None = None,
) -> str:
    """The page of all filings. "overview" holds what the tiles, the map, the newest and
    the largest deals show (spec 013). Without it the page has none of them."""
    rows = rows_part(groups, with_fields=field_numbers is not None)
    deals = [
        rows[0],
        *intro_part(model_name, check),
        *earlier_part(),
        *run_part(run_time, [count["day"] for count in counts], starts),
        *rows[1:],
    ]
    filings = sum(forms.values()) if forms else sum(c["filings"] for c in counts)
    numbers = {
        "filings": filings,
        "model": model_name,
        # The model that records the fields (spec 009), "" while none is measured
        "fields_model": MODELS[field_numbers["model"]][1] if field_numbers else "",
        "rows": sum(len(group["rows"]) for group in groups),
        "deals": len(groups),
        "agree": sum(result["counts"][(label, label)] for label in REFERENCE_LABELS),
        "measured": result["filings"],
        "person_rows": check["rows"],
        "person_same": check["final_same_rows"],
    }
    top = []
    if overview:
        facts = overview["facts"]
        top = [
            *overview_part.tiles_part(
                facts, numbers["rows"], filings, overview["keys"]
            ),
            '<div class="row">',
            *overview_part.map_part(overview["map"], overview["names"]),
            *overview_part.newest_part(facts),
            "</div>",
            *overview_part.largest_part(facts),
        ]
    body = [
        *header_part(updated=run_time),
        "<main>",
        *overview_part.hero_part(),
        *top,
        *card(deals, "deals"),
        *card(
            [*overview_part.steps_part(numbers), *counts_part(counts, forms)], "method"
        ),
        *card(accuracy_part(result, model_name)),
        *card(person_part(check)),
        *(card(fields_part(field_numbers, in_part)) if field_numbers else []),
        *(card(missed_part(missed)) if missed else []),
        "</main>",
        *footer_part(),
    ]
    return document(NAME, body)


def page_data(
    store,
    data_folder: Path = EXTRACTION_DATA_FOLDER,
    set_path: Path = SET_PATH,
    labels_path: Path = LABELS_CLAUDE_PATH,
    instructions_path: Path = INSTRUCTIONS_PATH,
    sample_path: Path = SAMPLE_PATH,
    labels_q_path: Path = LABELS_Q_PATH,
    fields_folder: Path = FIELDS_DATA_FOLDER,
) -> dict:
    """What the page of all filings and the report read from the data and the
    measurements."""
    measurement = read_measurement(
        data_folder, set_path, labels_path, instructions_path
    )
    model = chosen_model(model_results(measurement, read_prices()))
    if model is None:
        raise SystemExit(
            "No model is chosen (spec 004), so the page has nothing to show."
        )
    answers = read_answers(store, model, measurement["instructions"])
    filings = read_filings(store)
    check = person_check(answers, sample_path, labels_q_path)
    # None while the fields are not measured. The page then shows none
    field_numbers = fields_report.field_numbers(fields_folder)
    shown = ()
    if field_numbers:
        shown = tuple(f for f in FIELDS if field_numbers["fields"][f]["shown"])
    fields = read_fields(store)
    return {
        "model": model,
        "measurement": measurement,
        "answers": answers,
        "filings": filings,
        "check": check,
        "field_numbers": field_numbers,
        "shown": shown,
        "fields": fields,
        "facts": deal_facts(fields, shown, store),
        "groups": deal_groups(
            table_rows(answers, filings, check["labels"], fields, shown),
            *read_deals(store),
        ),
        "missed": missed_deals(answers, filings, Path(fields_folder)),
        "run_time": last_run(store.rows("answer_runs")),
    }


def build_page(store, **paths) -> str:
    """The page of all filings. "paths" may name other files of the measurements, for tests."""
    data = page_data(store, **paths)
    answers, filings = data["answers"], data["filings"]
    facts = data["facts"]
    names = company_names(store)
    overview = {
        "facts": facts,
        "map": build_map(facts + earlier_facts(store)),
        "names": names,
        "keys": len(names),
    }
    return render(
        MODELS[data["model"]][1],
        data["groups"],
        counts_per_day(answers, filings),
        data["run_time"],
        accuracy(data["measurement"], data["model"]),
        data["check"],
        how_runs_start(store.rows("daily_runs")),
        data["field_numbers"],
        read_in_part(answers, data["fields"]),
        data["missed"],
        forms_read(answers, filings),
        overview,
    )


def measured_of(data: dict) -> dict:
    """How often the label and each shown field were right in the measurements,
    as the panel of a deal says it."""
    result = accuracy(data["measurement"], data["model"])
    field_numbers = data["field_numbers"]
    return {
        "label_agree": sum(
            result["counts"][(label, label)] for label in REFERENCE_LABELS
        ),
        "label_tests": result["filings"],
        "field_tests": field_numbers["rows"] if field_numbers else 0,
        "fields": {
            FIELD_NAMES[field]: field_numbers["fields"][field]["agree"]
            for field in data["shown"]
        },
    }


def build_dashboard(store, **paths) -> str:
    """The report that Q asked for on 2026-12-14: five pages that filter each
    other. It was the start page until spec 018."""
    data = page_data(store, **paths)
    forms = forms_read(data["answers"], data["filings"])
    read = {
        "forms": forms,
        "filings": sum(forms.values()),
        "labels": dict(Counter(answer_labels(data["answers"]).values())),
        "rows": sum(len(group["rows"]) for group in data["groups"]),
        "deals": len(data["groups"]),
        "days": len(store.rows("listed_days")),
        "run_time": data["run_time"],
    }
    return dashboard_page(
        store,
        data["facts"] + earlier_facts(store),
        data["groups"],
        measured_of(data),
        read,
    )


def build_story(store, **paths) -> str:
    """The start page: who pays for the AI boom, in six chapters (spec 018).

    It reads the deals, the names and the seats from the details of the
    report, so both pages say the same of a deal.
    """
    data = page_data(store, **paths)
    facts = data["facts"] + earlier_facts(store)
    report = Details(store, facts, data["groups"], measured_of(data))
    check = data["check"]
    lists = earlier_t17(read_csv(EARLIER_CHECKS))
    measured = {
        "person": {
            "rows": check["rows"],
            "first": check["first_same_rows"],
            "final": check["final_same_rows"],
        },
        "lists": {"agree": lists["agrees"], "checked": lists["with_filing"]},
    }
    read = {"run_time": data["run_time"]}
    return story_page(story_data(store, report, read, measured))


def built_pages(store) -> list[tuple[Path, str]]:
    """The pages, each with the file it is written to."""
    return [
        (STORY_PATH, build_story(store)),
        (DASHBOARD_PATH, build_dashboard(store)),
        (FILINGS_PATH, build_page(store)),
        (PRIVACY_PATH, privacy_page()),
        (EARLIER_PATH, earlier_page(store)),
    ]


def main() -> int:
    try:
        pages = built_pages(open_store())
    except StoreError as problem:
        print(f"{problem}. Nothing was written.", file=sys.stderr)
        return 1
    FILINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    for path, page in pages:
        path.write_text(page)
        print(f"written: {path.relative_to(FOLDER.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
