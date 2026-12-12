"""Tests the page against criteria 2 to 9 of spec 005 and criterion 8 of spec 007.

Usage:
    python -m page.check

Reads page/site/index.html as it is committed and compares it with the data
files and with docs/extraction-numbers.md. What the page must hold is written
here once more, as the spec says it, and not taken from page/build.py. So a
mistake in the build shows here.

Prints one line per rule, ending in "ok" or "FAILED". The exit code is 1 if
any rule failed. Needs no network and no key.
"""

import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

from extraction.check import no_api_keys, no_contact_details, repository_files
from extraction.files import DATA_FOLDER, MODELS, RUN_LOG_NAME, read_prices, read_rows
from extraction.report import chosen_model, model_results, read_measurement
from fresh_sample.files import LABELS_Q_PATH, SAMPLE_PATH
from page.build import DAILY_RUN_LOG_PATH, PAGE_PATH, read_answers, read_filings

ROOT = Path(__file__).parent.parent
NUMBERS_PATH = ROOT / "docs" / "extraction-numbers.md"

# The first cells of the headers of the three tables of the page
FILINGS_HEADER = ["Filing day", "Company", "Model", "Person", "Quote", "Filing"]
COUNTS_HEADER = ["Filing day", "Filings", "yes", "borderline", "no", "Failed"]
ACCURACY_HEADER = ["Reference"]

SEC_FOLDER = "https://www.sec.gov/Archives/edgar/data/{cik}/{folder}"
REPOSITORY = "https://github.com/qmalikGH/ai-money-wire"
FILE_IN_REPOSITORY = REPOSITORY + "/blob/main/"
# The pages of the site, which link to each other. The workflow writes the page
# of the legal notice when it publishes the site, so it is not committed.
SITE_FOLDER = PAGE_PATH.parent
LEGAL_PAGE = "legal.html"
SITE_PAGES = ["index.html", "privacy.html", LEGAL_PAGE]

# Item 2 of "In scope" in spec 005, part by part. The values (the model, the
# time of the last run, the numbers) are checked by criteria 2 to 6. Spec 007
# replaced the sentence that nobody checked the answers by hand.
TEXT_PARTS = [
    "AI Money Wire",
    (
        "Every 8-K and 8-K/A that US companies filed with the SEC on the filing "
        "days below was read by a language model"
    ),
    (
        "yes: the filing states an agreement with a specific other party, money "
        "or capacity under it, and AI as its stated purpose."
    ),
    "borderline: two of the three are stated, and the third is unclear.",
    "The page shows what the filings say. It does not judge the deals.",
    "The column “Person” shows that label, after a second look (see below).",
    "Where it says “not checked”, only the model read the filing.",
    "How often the model is right was measured on other filings",
    "Nothing on this page is investment advice.",
    'Filings labelled "yes" or "borderline"',
    "Filings read per filing day",
    "Not measured: how well the model does on small deals",
    "The reference is Claude's reading of the rule, not a person's.",
    "What a person found",
    "Not measured: whether the second look found what the person had overlooked",
]
# The text of each link and the address it leads to
LINK_PARTS = [
    ("written rule", FILE_IN_REPOSITORY + "docs/ai-deal-rule.md"),
    ("the method", FILE_IN_REPOSITORY + "docs/extraction.md"),
    ("the numbers", FILE_IN_REPOSITORY + "docs/extraction-numbers.md"),
    ("the results of the check", FILE_IN_REPOSITORY + "docs/fresh-sample.md"),
    ("its numbers", FILE_IN_REPOSITORY + "docs/fresh-sample-numbers.md"),
    ("The rule", FILE_IN_REPOSITORY + "docs/ai-deal-rule.md"),
    ("The numbers", FILE_IN_REPOSITORY + "docs/extraction-numbers.md"),
    ("The code", REPOSITORY),
    ("Legal notice", LEGAL_PAGE),
    ("Privacy", "privacy.html"),
]

# Tags and attributes with which a page runs code, sends a form, or makes the
# browser fetch an address by itself (criterion 7)
FETCHING_TAGS = {
    "script",
    "form",
    "iframe",
    "frame",
    "object",
    "embed",
    "img",
    "picture",
    "source",
    "track",
    "video",
    "audio",
    "link",
    "base",
    "svg",
    "input",
    "button",
}
FETCHING_ATTRIBUTES = {
    "src",
    "srcset",
    "poster",
    "background",
    "action",
    "formaction",
    "data",
    "manifest",
    "ping",
    "http-equiv",
}


class Page(HTMLParser):
    """What the checks read in the page: its tags, text, style, links and tables.

    A table is a list of rows, its header included. A row is a list of cells,
    and a cell holds its text and the addresses it links to.
    """

    def __init__(self, html: str):
        super().__init__()
        self.tags: list[tuple[str, dict]] = []
        self.tables: list[list[list[dict]]] = []
        # The text and the address of every link
        self.links: list[tuple[str, str]] = []
        self.style = ""
        self.pieces: list[str] = []
        # The cell and the link being read
        self.cell: dict | None = None
        self.link: dict | None = None
        self.in_style = False
        self.feed(html)
        self.close()
        # The text as a visitor reads it, every run of spaces made one space
        self.text = " ".join("".join(self.pieces).split())

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        self.tags.append((tag, attributes))
        if tag == "table":
            self.tables.append([])
        elif tag == "tr":
            self.tables[-1].append([])
        elif tag in ("td", "th"):
            self.cell = {"text": "", "links": []}
        elif tag == "a":
            self.link = {"text": "", "href": attributes.get("href")}
            if self.cell is not None:
                self.cell["links"].append(attributes.get("href"))
        elif tag == "style":
            self.in_style = True

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self.tables[-1][-1].append(self.cell)
            self.cell = None
        elif tag == "a" and self.link is not None:
            self.links.append((self.link["text"], self.link["href"]))
            self.link = None
        elif tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_style:
            self.style += data
            return
        self.pieces.append(data)
        if self.cell is not None:
            self.cell["text"] += data
        if self.link is not None:
            self.link["text"] += data

    def table(self, header: list[str]) -> list[list[dict]]:
        """The table whose header starts with these cells, its header included.
        Empty if the page has no such table."""
        for rows in self.tables:
            if rows and texts(rows[:1])[0][: len(header)] == header:
                return rows
        return []


def texts(rows: list[list[dict]]) -> list[list[str]]:
    return [[cell["text"] for cell in row] for row in rows]


def result(problems: list[str], detail: str) -> tuple[bool, str]:
    """A line of the check: ok without problems, else the problems after the detail."""
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


# The numbers file


def section(text: str, heading: str) -> str:
    """The part of a Markdown file under a heading of level 2, up to the next one."""
    parts = text.split(f"\n## {heading}\n", 1)
    return parts[1].split("\n## ", 1)[0] if len(parts) == 2 else ""


def first_table(text: str) -> list[list[str]]:
    """The cells of the first Markdown table in the text, its header included
    and its line of dashes left out."""
    rows = []
    for line in text.splitlines():
        if line.startswith("|"):
            if not line.startswith("|---"):
                rows.append([cell.strip() for cell in line.strip("|").split("|")])
        elif rows:
            break
    return rows


# Criteria 2 and 3


def expected_rows(
    answers: list[dict], filings: dict[str, dict], person: dict[str, str] | None = None
) -> list[dict]:
    """The rows of the table as criterion 2 asks for them, in the order of spec 005.

    Filing day, company and form from collector/data, answer, quote and document
    from extraction/data. The person's label from fresh_sample/data (spec 007),
    or "not checked". With the addresses of criterion 3.
    """
    person = person or {}
    rows = []
    for answer in answers:
        if answer["status"] != "answered" or answer["quote_check"] != "found":
            continue
        if answer["label"] not in ("yes", "borderline"):
            continue
        accession = answer["accession"]
        filing = filings[accession]
        folder = SEC_FOLDER.format(cik=filing["cik"], folder=accession.replace("-", ""))
        rows.append(
            {
                "accession": accession,
                "cells": [
                    filing["day"],
                    filing["company"],
                    answer["label"],
                    person.get(accession, "not checked"),
                    "“" + answer["quote"] + "”",
                    filing["form"],
                ],
                "quote_address": f"{folder}/{answer['document']}",
                "filing_address": f"{folder}/{accession}-index.htm",
            }
        )
    # Within a day "yes" before "borderline", then by company. Then the newest
    # day first: the second sort keeps the order of rows with the same day.
    rows.sort(
        key=lambda row: (
            row["cells"][2] != "yes",
            row["cells"][1].lower(),
            row["accession"],
        )
    )
    rows.sort(key=lambda row: row["cells"][0], reverse=True)
    return rows


def rows_match(page_rows: list[list[dict]], expected: list[dict]) -> tuple[bool, str]:
    """Criterion 2: every row the data ask for, each once, in its order, no other."""
    on_page = texts(page_rows)
    wanted = [row["cells"] for row in expected]
    accessions = [row["accession"] for row in expected]
    problems = []
    if len(set(accessions)) != len(accessions):
        problems.append("a filing has more than one answer of the model")
    if len(on_page) != len(wanted):
        problems.append("the numbers of rows differ")
    for number, (page_cells, data_cells) in enumerate(zip(on_page, wanted), start=1):
        if page_cells != data_cells:
            problems.append(
                f"row {number} is {page_cells} on the page, {data_cells} in the data"
            )
            break
    return result(
        problems, f"{len(on_page)} rows on the page, {len(wanted)} in the data"
    )


def links_match(page_rows: list[list[dict]], expected: list[dict]) -> tuple[bool, str]:
    """Criterion 3: each quote links to its document, each form to the index page."""
    problems = []
    if len(page_rows) != len(expected):
        problems.append("the numbers of rows differ")
    for number, (row, wanted) in enumerate(zip(page_rows, expected), start=1):
        links = [cell["links"] for cell in row[4:6]]
        if links != [[wanted["quote_address"]], [wanted["filing_address"]]]:
            problems.append(f"row {number} links to {links}")
    detail = (
        f"{len(page_rows)} quotes link to their document, and their forms to the "
        "index page of the filing"
    )
    return result(problems, detail)


# Criterion 4


def counts_from_data(answers: list[dict], filings: dict[str, dict]) -> dict:
    """Per filing day: filings, yes, borderline, no, failed, as the page writes them."""
    per_day = {}
    for answer in answers:
        day = filings[answer["accession"]]["day"]
        label = answer["label"] if answer["status"] == "answered" else "failed"
        per_day.setdefault(day, Counter())[label] += 1
    return {
        day: [str(counts.total())]
        + [str(counts[label]) for label in ("yes", "borderline", "no", "failed")]
        for day, counts in per_day.items()
    }


def day_counts(numbers: str, model_name: str) -> dict:
    """The table "The filings per filing day" of the numbers file, by day."""
    part = section(numbers, "The filings per filing day")
    after = part.split(f"Answered by {model_name}.", 1)
    rows = first_table(after[1]) if len(after) == 2 else []
    # The first five numbers of each day, without "Quotes found"
    return {row[0]: row[1:6] for row in rows[1:]}


def counts_match(
    page_rows: list[list[dict]], from_data: dict, from_numbers: dict
) -> tuple[bool, str]:
    """Criterion 4: the counts equal the data files and the numbers file."""
    on_page = {row[0]: row[1:] for row in texts(page_rows[1:])}
    problems = []
    if on_page != from_data:
        problems.append(f"the data give {from_data}")
    if list(on_page) != sorted(on_page, reverse=True):
        problems.append("the newest day is not first")
    if not from_numbers:
        problems.append(f"{NUMBERS_PATH.name} has no table for these days")
    for day, counts in from_numbers.items():
        if on_page.get(day) != counts:
            problems.append(f"{day} is {on_page.get(day)} on the page, {counts} in it")
    detail = (
        f"{len(on_page)} filing days on the page, {len(from_numbers)} of them "
        f"compared with {NUMBERS_PATH.name}"
    )
    return result(problems, detail)


# Criterion 5


T8_IN_NUMBERS = re.compile(
    r'\| T8 \| (\d+) of (\d+) quotes of a "yes" or "borderline" found word for '
    r"word \(([\d.]+ %)\)"
)
T8_ON_PAGE = re.compile(
    r'Quotes of a "yes" or "borderline" found word for word: (\d+) of (\d+) '
    r"\(([\d.]+ %)\)\."
)


def accuracy_matches(page: Page, numbers: str, model_name: str) -> tuple[bool, str]:
    """Criterion 5: the table and the line T8 of the model in the numbers file."""
    part = section(numbers, f"{model_name} on the measurement set")
    in_numbers = first_table(part)
    on_page = texts(page.table(ACCURACY_HEADER))
    t8_in_numbers = T8_IN_NUMBERS.search(part)
    t8_on_page = T8_ON_PAGE.search(page.text)
    problems = []
    if not in_numbers or on_page != in_numbers:
        problems.append(f"the table is {on_page} on the page, {in_numbers} in it")
    t8 = [found.groups() if found else None for found in (t8_on_page, t8_in_numbers)]
    if None in t8 or t8[0] != t8[1]:
        problems.append(f"T8 is {t8[0]} on the page, {t8[1]} in it")
    detail = f'compared with "{model_name} on the measurement set"'
    if t8_on_page:
        detail += f", quotes found {t8_on_page[1]} of {t8_on_page[2]}"
    return result(problems, detail)


# Criterion 6


FILING_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
RUN_NAME = re.compile(r"answer-(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})\d{2}Z")


def run_sentence(
    runs: list[dict], answers: list[dict], filings: dict, daily_runs: list[dict]
) -> str:
    """The sentences the page must hold about the last run, the filing days,
    and who starts the runs: the schedule, once it has started a run that
    passed its checks (spec 008)."""
    passed = ("published", "nothing new", "waiting", "stopped: budget")
    by_schedule = any(
        row["started_by"] == "schedule" and row["outcome"] in passed
        for row in daily_runs
    )
    starts = (
        "A run starts by itself every day, without a person."
        if by_schedule
        else "For now each run is started by hand. A daily run is planned."
    )
    names = [row["run"] for row in runs if FILING_DAY.fullmatch(row["filings"])]
    # The name of a run holds the time it started, so the newest name is the last run
    year, month, day, hour, minute = RUN_NAME.fullmatch(max(names)).groups()
    days = sorted({filings[answer["accession"]]["day"] for answer in answers})
    span = days[0] if len(days) == 1 else f"{days[0]} to {days[-1]}"
    return (
        f"Last run: {year}-{month}-{day} {hour}:{minute} UTC. "
        f"Filing days read: {len(days)}, {span}. {starts}"
    )


def run_matches(page: Page, sentence: str) -> tuple[bool, str]:
    """Criterion 6."""
    if sentence in page.text:
        return True, sentence
    return False, f"the page does not hold: {sentence}"


# Criterion 8 of spec 007


def person_labels(sample: list[dict], labels: list[dict]) -> dict[str, dict]:
    """For each filing of the sample: its group, the day, and the person's two labels.

    The label after the second look is the first label where there was no
    second look, because the person and the model agreed at once.
    """
    by_accession = {row["accession"]: row for row in labels}
    return {
        row["accession"]: {
            "group": row["group"],
            "day": row["day"],
            "first": by_accession[row["accession"]]["label"],
            "final": by_accession[row["accession"]]["second_look"]
            or by_accession[row["accession"]]["label"],
        }
        for row in sample
    }


def person_sentences(labelled: dict[str, dict], answers: list[dict]) -> list[str]:
    """The sentences the page must hold about what a person found."""
    model = {answer["accession"]: answer["label"] for answer in answers}
    days = sorted(entry["day"] for entry in labelled.values())
    rows = [name for name, entry in labelled.items() if entry["group"] == "row"]
    others = [name for name in labelled if name not in rows]

    def same(names: list[str], key: str) -> int:
        return sum(labelled[name][key] == model[name] for name in names)

    differed = [name for name in labelled if labelled[name]["first"] != model[name]]
    missed = sum(labelled[name]["final"] == "yes" for name in others)
    return [
        f"A person labelled the rows of {days[0]} to {days[-1]} by hand.",
        (
            f"A person labelled {len(labelled)} filings of {days[0]} to {days[-1]} "
            "under the same rule, without seeing the model's answers: the "
            f"{len(rows)} rows of the table above and {len(others)} filings that "
            "the model answered “no”."
        ),
        (
            "On the first reading the person gave the model's label to "
            f"{same(rows, 'first')} of the {len(rows)} rows, and to "
            f"{same(list(labelled), 'first')} of all {len(labelled)} filings."
        ),
        (
            f"The person then looked again at the {len(differed)} filings where "
            "the two differed, with the model's quote in front, and changed "
            f"{same(differed, 'final')} labels to the model's."
        ),
        (
            f"After this second look the two agree on {same(rows, 'final')} of the "
            f"{len(rows)} rows, and on {same(list(labelled), 'final')} of all "
            f"{len(labelled)} filings."
        ),
        (
            f"Of the {len(others)} filings that the model answered “no”, the "
            f"person labelled {missed or 'none'} as “yes”."
        ),
    ]


def person_matches(page: Page, sentences: list[str]) -> tuple[bool, str]:
    """Spec 007, criterion 8: what the page says a person found, against the data."""
    missing = [f"the page does not hold: {s}" for s in sentences if s not in page.text]
    return result(missing, f"{len(sentences)} sentences compared with the label files")


def person_column(
    page_rows: list[list[dict]], expected: list[dict]
) -> tuple[bool, str]:
    """Spec 007, criterion 8: each row shows the person's label, or "not checked"."""
    on_page = [row[3] for row in texts(page_rows)]
    wanted = [row["cells"][3] for row in expected]
    problems = [] if on_page == wanted else [f"the page shows {on_page}"]
    not_checked = wanted.count("not checked")
    detail = (
        f"{len(wanted) - not_checked} rows with the person's label, "
        f"{not_checked} not checked"
    )
    return result(problems, detail)


# Criterion 7


def nothing_fetched(page: Page) -> tuple[bool, str]:
    """No script, no form, no frame, and no address the browser fetches by itself."""
    problems = sorted({f"<{tag}>" for tag, _ in page.tags if tag in FETCHING_TAGS})
    problems += sorted(
        {
            f"{name} in <{tag}>"
            for tag, attributes in page.tags
            for name in attributes
            if name in FETCHING_ATTRIBUTES
        }
    )
    style = page.style + "".join(
        attributes.get("style") or "" for _, attributes in page.tags
    )
    if "url(" in style.replace(" ", "").lower() or "@import" in style.lower():
        problems.append("an address in the style")
    links = [href or "" for _, href in page.links]
    # A link leads to a page on the web, or to another page of the site
    problems += [
        f"the link {href!r}"
        for href in links
        if not href.startswith("https://") and href not in SITE_PAGES
    ]
    detail = f"{len(page.tags)} tags, {len(links)} links that the visitor clicks"
    return result(problems, detail)


# Criterion 8


def text_parts(page: Page, model_name: str) -> tuple[bool, str]:
    """Every part of item 2 of "In scope", and every link with its text."""
    parts = [*TEXT_PARTS, f"read by a language model, {model_name}."]
    missing = [f"{part!r}" for part in parts if part not in page.text]
    missing += [
        f"the link {text!r} to {href}"
        for text, href in LINK_PARTS
        if (text, href) not in page.links
    ]
    # A link into the repository names a file that is in it, and a link to a
    # page of the site names a committed page
    missing += [
        f"the file {href.removeprefix(FILE_IN_REPOSITORY)}"
        for _, href in LINK_PARTS
        if href.startswith(FILE_IN_REPOSITORY)
        and not (ROOT / href.removeprefix(FILE_IN_REPOSITORY)).is_file()
    ]
    missing += [
        f"the page {href}"
        for _, href in LINK_PARTS
        if href in SITE_PAGES
        and href != LEGAL_PAGE
        and not (SITE_FOLDER / href).is_file()
    ]
    detail = f"{len(parts)} parts of the text, {len(LINK_PARTS)} links"
    return result(missing, detail)


def main() -> int:
    page = Page(PAGE_PATH.read_text())
    measurement = read_measurement()
    model = chosen_model(model_results(measurement, read_prices()))
    if model is None:
        print("No model is chosen (spec 004), so there is no page to check ... FAILED")
        return 1
    model_name = MODELS[model][1]
    answers = read_answers(model, measurement["instructions"])
    filings = read_filings()
    numbers = NUMBERS_PATH.read_text()
    labelled = person_labels(read_rows(SAMPLE_PATH), read_rows(LABELS_Q_PATH))
    person = {name: entry["final"] for name, entry in labelled.items()}
    expected = expected_rows(answers, filings, person)
    page_rows = page.table(FILINGS_HEADER)[1:]
    runs = read_rows(DATA_FOLDER / RUN_LOG_NAME)
    paths = repository_files()
    # Criterion 7 for every page of the site that is here
    fetched = [
        (
            f"7 nothing the browser runs or fetches by itself, {path.name}",
            nothing_fetched(Page(path.read_text())),
        )
        for path in sorted(SITE_FOLDER.glob("*.html"))
    ]
    results = [
        ("2 the rows of the table", rows_match(page_rows, expected)),
        ("3 the links of the table", links_match(page_rows, expected)),
        (
            "4 the counts per filing day",
            counts_match(
                page.table(COUNTS_HEADER),
                counts_from_data(answers, filings),
                day_counts(numbers, model_name),
            ),
        ),
        ("5 the accuracy", accuracy_matches(page, numbers, model_name)),
        (
            "6 the last run and the filing days",
            run_matches(
                page,
                run_sentence(runs, answers, filings, read_rows(DAILY_RUN_LOG_PATH)),
            ),
        ),
        *fetched,
        ("8 the parts of the text", text_parts(page, model_name)),
        ("007-8 the person's label in each row", person_column(page_rows, expected)),
        (
            "007-8 what a person found",
            person_matches(page, person_sentences(labelled, answers)),
        ),
        ("9 no e-mail address or telephone number", no_contact_details(paths)),
        ("9 no key for the API", no_api_keys(paths)),
    ]
    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {'ok' if ok else 'FAILED'}")
    return 0 if all(ok for _, (ok, _) in results) else 1


if __name__ == "__main__":
    sys.exit(main())
