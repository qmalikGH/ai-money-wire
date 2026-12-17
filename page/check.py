"""Tests the pages against criteria 2 to 9 of spec 005, criterion 8 of specs 007 and 009, criterion 6 of spec 010, criteria 1 to 4 of spec 013, criteria 1 and 7 of spec 015, the rules of spec 016 for the map, and criteria 5 and 8 of spec 018.

Usage:
    python -m page.check

Reads page/site/filings.html, the page of all filings, as it is committed and
compares it with the tables of the database (spec 014), with
docs/extraction-numbers.md and with docs/fields-numbers.md. Reads
page/site/earlier.html and compares it with the table earlier_deals and the
files of the sample in earlier/data (spec 010). The tiles, the map, the newest
and the largest deals of spec 013 are checked in page.check_design. The start
page of spec 018, page/site/index.html, is checked for the rules of its script
and its font, and page.check_story counts its numbers again. The report of
2026-12-14, page/site/report.html, is checked for the rules of its script and
for the seats in its details. Its map (spec 016) is checked for the files of
its library and of the map, against page/vendor.csv, for the size of the map
file, for the names of its sources, and for what the map file holds. What the page must hold is written
here once more, as the spec says it, and not taken from page/build.py. So a
mistake in the build shows here.

Prints one line per rule, ending in "ok" or "FAILED". The exit code is 1 if
any rule failed. Needs SUPABASE_URL, and the key of the database where no
proxy puts it in, as page.build does.
"""

import base64
import csv
import hashlib
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

from database.store import StoreError, open_store
from deals import seats
from deals.companies import shown_names
from deals.floors import FLOOR_NAMES, NOT_PLACED, problems_of
from deals.floors import counts as floor_counts
from extraction.check import (
    API_KEY,
    contact_detail_in,
    no_api_keys,
    no_contact_details,
    repository_files,
)
from extraction.files import MODELS, read_prices, read_rows
from extraction.report import chosen_model, model_results, read_measurement
from fresh_sample.files import LABELS_Q_PATH, SAMPLE_PATH
from page.build import (
    DASHBOARD_PATH,
    FILINGS_PATH,
    STORY_PATH,
    read_answers,
    read_filings,
)
from page.check_design import design_results
from page.check_story import story_results
from page.corrections import corrected
from page.earlier import read_names
from page.maptiles import texts as map_texts
from page.places import point_of, read_lists, seat_text

ROOT = Path(__file__).parent.parent
NUMBERS_PATH = ROOT / "docs" / "extraction-numbers.md"
FIELDS_NUMBERS_PATH = ROOT / "docs" / "fields-numbers.md"
FIELDS_DATA_FOLDER = ROOT / "fields" / "data"

# The first cells of the headers of the three tables of the page
FILINGS_HEADER = ["Filing day", "Company", "Model", "Person", "Quote", "Filing"]
COUNTS_HEADER = ["Filing day", "Filings", "yes", "borderline", "no", "Failed"]
ACCURACY_HEADER = ["Reference"]

SEC_FOLDER = "https://www.sec.gov/Archives/edgar/data/{cik}/{folder}"
REPOSITORY = "https://github.com/qmalikGH/ai-money-wire"
FILE_IN_REPOSITORY = REPOSITORY + "/blob/main/"
# The pages of the site, which link to each other. The workflow writes the page
# of the legal notice when it publishes the site, so it is not committed.
SITE_FOLDER = FILINGS_PATH.parent
LEGAL_PAGE = "legal.html"
EARLIER_PAGE = "earlier.html"
SITE_PAGES = [
    "index.html",
    "report.html",
    "filings.html",
    "privacy.html",
    LEGAL_PAGE,
    EARLIER_PAGE,
]
# Spec 015, criterion 7: a page with a script runs one script of its own.
# It holds none of these words and no address. The report that Q asked for on
# 2026-12-14 and the start page of spec 018 keep these rules, and hold their
# data in one block of JSON, which the browser does not run. Each page with its
# script and the id of its block of data
SCRIPTS = {
    STORY_PATH.name: ("story.js", "story-data"),
    DASHBOARD_PATH.name: ("dashboard.js", "dashboard-data"),
}
# Spec 016: the report also runs the two scripts of the library of its
# map, before its own. They are not ours, so the words below are not looked
# for in them. Their checksums in page/vendor.csv pin them (vendor_files)
LIBRARIES = {
    DASHBOARD_PATH.name: ["vendor/maplibre-gl-csp.js", "vendor/pmtiles.js"],
}
DATA_TYPE = "application/json"
NOT_IN_SCRIPT = [
    "fetch",
    "XMLHttpRequest",
    "WebSocket",
    "EventSource",
    "sendBeacon",
    "import",
    "eval",
    "Function(",
    "innerHTML",
    "outerHTML",
    "insertAdjacentHTML",
    "document.write",
    "cookie",
    "localStorage",
    "sessionStorage",
    "indexedDB",
]
ADDRESS = re.compile(r"://|\bwww\.|\bhttps?:", re.IGNORECASE)
# The Content Security Policy of a page with a script: scripts and pictures only
# from the site's own address, only the page's own style block. Spec 016 adds
# the helper of the map (worker-src), started from a file of the site, and
# connections to the site's own address and no other (connect-src), for the
# parts of the map and the letters of its names
POLICY = (
    "default-src 'none'; script-src 'self'; worker-src 'self'; "
    "connect-src 'self'; style-src '{style}'; img-src 'self'; "
    "base-uri 'none'; form-action 'none'"
)
# The policy of the start page (spec 018, criterion 5): it connects to nothing
# and starts no helper, and its font is a file of the site
STORY_POLICY = (
    "default-src 'none'; script-src 'self'; style-src '{style}'; "
    "font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'"
)
POLICIES = {STORY_PATH.name: STORY_POLICY, DASHBOARD_PATH.name: POLICY}
# The one address that the style of a page may hold: its font (spec 018)
FONTS = {STORY_PATH.name: "fonts/inter-latin.woff2"}
# The page that may name a picture of the site as the icon of its tab (spec 019)
ICONS = {STORY_PATH.name: "icon.svg"}
# What the start page must link to, in its window "Legal" and in "Explore"
# (spec 018, In scope 1 and 6)
STORY_LINKS = [
    ("Legal notice", LEGAL_PAGE),
    ("Privacy notice", "privacy.html"),
]
# A reference of a picture to a part of the page itself, which fetches nothing
OWN_PART = re.compile(r"url\(#[A-Za-z][\w-]*\)")

# The page "Earlier deals" of spec 010 and the data it shows
EARLIER_PATH = SITE_FOLDER / EARLIER_PAGE
EARLIER_DATA = ROOT / "earlier" / "data"
EARLIER_HEADER = ["Announced", "Companies", "Amount", "Kind", "Status in the list"]
SAMPLE_HEADER = ["Announced", "Companies", "Amount in the list", "Result"]
# Where each list is published, as spec 010's copies in earlier/data name it
LIST_PAGES = {
    "ledger": "https://www.regardsofwallstreet.com/data/ai-deals",
    "tracker": "https://carbonneutraldatacenter.com/tracker",
}
LICENCE = ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/")

# Item 2 of "In scope" in spec 005, part by part. The values (the model, the
# time of the last run, the numbers) are checked by criteria 2 to 6. Spec 007
# replaced the sentence that nobody checked the answers by hand.
TEXT_PARTS = [
    "AI Money Wire",
    (
        "Every 8-K, 6-K and 10-Q that companies filed with the SEC on the filing "
        "days below, each with its amendments, was read by a language model"
    ),
    (
        "These are the current reports of US companies (8-K) and of foreign "
        "companies (6-K), and the quarterly reports (10-Q)."
    ),
    (
        "Of a 10-Q it read only the paragraphs that name an agreement and an "
        "amount or an AI word"
    ),
    "All filings of the measurement set are 8-Ks.",
    "On 6-Ks and 10-Qs the model was not measured.",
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
    'Deals in filings labelled "yes" or "borderline"',
    "Filings that report the same deal stand under it, and each company has one name",
    "Filings read per filing day",
    "Not measured: how well the model does on small deals",
    "The reference is Claude's reading of the rule, not a person's.",
    "What a person found",
    "Not measured: whether the second look found what the person had overlooked",
]
# The text of each link and the address it leads to
LINK_PARTS = [
    ("written rule", FILE_IN_REPOSITORY + "docs/ai-deal-rule.md"),
    ("filter", FILE_IN_REPOSITORY + "sources/filter.py"),
    ("what the 6-K and the 10-Q added", FILE_IN_REPOSITORY + "docs/sources.md"),
    ("how deals and names are made", FILE_IN_REPOSITORY + "docs/deals.md"),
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
    "input",
    "button",
    # Spec 013 allows a picture drawn in the page (SVG), without the parts of
    # it that fetch an address or change the picture by themselves
    "image",
    "use",
    "foreignobject",
    "feimage",
    "animate",
    "animatemotion",
    "animatetransform",
    "set",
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
    "xlink:href",
}


class Page(HTMLParser):
    """What the checks read in the page: its tags, text, style, links and tables.

    A table is a list of rows, its header included. A row is a list of cells,
    and a cell holds its text and the addresses it links to.
    """

    def __init__(self, html: str):
        super().__init__()
        self.tags: list[tuple[str, dict]] = []
        # The id of every element, so that a link to a part of the page is checked
        self.ids: set[str] = set()
        # The arrows of the map (spec 013): the link, title, amount and line of each
        self.arrows: list[dict] = []
        self.arrow: dict | None = None
        self.in_title = False
        # The names of the companies in the boxes of the map
        self.boxes: list[str] = []
        self.in_box = False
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
        if attributes.get("id"):
            self.ids.add(attributes["id"])
        if tag == "a" and attributes.get("href", "").startswith(("#deal-", "earlier")):
            self.arrow = {
                "href": attributes["href"],
                "opacity": attributes.get("opacity"),
                "title": "",
                "text": "",
                "stroke": None,
                "dashed": False,
                "fill": None,
                "head": None,
            }
        elif self.arrow is not None and tag == "title":
            self.in_title = True
        elif self.arrow is not None and tag == "line":
            self.arrow["stroke"] = attributes.get("stroke")
            self.arrow["dashed"] = "stroke-dasharray" in attributes
        elif self.arrow is not None and tag == "polygon":
            self.arrow["head"] = attributes.get("fill")
        elif self.arrow is not None and tag == "text":
            self.arrow["fill"] = attributes.get("fill")
        elif tag == "text" and attributes.get("class") == "name":
            self.in_box = True
            self.boxes.append("")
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
            # Only an arrow of the map has a line
            if self.arrow is not None and self.arrow["stroke"]:
                self.arrows.append(self.arrow)
            self.arrow = None
        elif tag == "title":
            self.in_title = False
        elif tag == "text":
            self.in_box = False
        elif tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_style:
            self.style += data
            return
        self.pieces.append(data)
        if self.arrow is not None:
            self.arrow["title" if self.in_title else "text"] += data
        if self.in_box:
            self.boxes[-1] += data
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


def filing_rows(table: list[list[dict]]) -> list[list[dict]]:
    """The rows of filings of the table. A row of one cell names a deal (spec 012)."""
    return [row for row in table if len(row) > 1]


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
        # A seventh cell holds the fields of the row. fields_match reads it
        if page_cells[:6] != data_cells:
            problems.append(
                f"row {number} is {page_cells} on the page, {data_cells} in the data"
            )
            break
    return result(
        problems, f"{len(on_page)} rows on the page, {len(wanted)} in the data"
    )


def in_deal_order(expected: list[dict], deal_of: dict[str, str]) -> list[dict]:
    """The rows in the order of spec 012: each deal where its first row stands,
    its filings under it in their order. A row without a deal is a deal of its own."""
    order: dict[str, list[dict]] = {}
    for row in expected:
        deal = deal_of.get(row["accession"], row["accession"])
        order.setdefault(deal, []).append(row | {"deal": deal})
    return [row for rows in order.values() for row in rows]


def deals_match(
    table: list[list[dict]], expected: list[dict], deal_of: dict, names: dict
) -> tuple[bool, str]:
    """Spec 012, criterion 6: a row for each deal with its companies and the
    number of its filings, and its filings under it.

    A row the daily run could not put into a deal yet, because the SEC's list
    of companies was not read, stands as a deal of its own, named by its
    company. The next run puts it into its deal.
    """
    wanted = []
    for row in expected:
        if not wanted or wanted[-1][0] != row["deal"]:
            wanted.append((row["deal"], [], row["cells"][1]))
        wanted[-1][1].append(row["accession"])
    lines = []
    for deal, accessions, company in wanted:
        count = len(accessions)
        companies = names.get(deal, company)
        heading = f"{companies} · {count} filing{'s' if count > 1 else ''}"
        lines.append(["deal", heading])
        lines += [["filing"]] * count
    on_page = [
        ["deal", row[0]["text"]] if len(row) == 1 else ["filing"] for row in table
    ]
    problems = []
    if on_page != lines:
        first = next(
            (n for n, (a, b) in enumerate(zip(on_page, lines), start=1) if a != b),
            min(len(on_page), len(lines)) + 1,
        )
        problems.append(f"line {first} of the table differs from the deals")
    several = sum(len(accessions) > 1 for _, accessions, _ in wanted)
    waiting = sum(deal not in names for deal, _, _ in wanted)
    detail = (
        f"{len(expected)} filings in {len(wanted)} deals, {several} of them with "
        f"more than one filing, {waiting} waiting for their deal"
    )
    return result(problems, detail)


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


def inert_button(tag: str, attributes: dict) -> bool:
    """A button that only its page's script listens to (spec 018). It belongs
    to no form and sends nothing: the page holds no form, and none of these
    attributes."""
    return tag == "button" and not any(
        name.startswith("form") or name == "type" and value != "button"
        for name, value in attributes.items()
    )


def allowed_tags(
    page: Page, name: str, data: str = "", libraries: list[str] = ()
) -> set[int]:
    """The places among the tags of a page with a script that spec 015 allows.

    One tag <script src="..."> with the page's own script and nothing
    else in it, and one tag <meta> with the Content Security Policy. With
    "data", also one tag <script type="application/json" id="..."> that holds
    the page's data, which the browser does not run. With "libraries" (spec
    016), also one tag <script src="..."> for each script of the library. A
    second one of any of them is not allowed.
    """
    allowed, script, policy, block = set(), False, False, False
    wanted = list(libraries)
    for place, (tag, attributes) in enumerate(page.tags):
        if tag == "script" and attributes == {"src": name} and not script:
            allowed.add(place)
            script = True
        elif (
            tag == "script"
            and set(attributes) == {"src"}
            and attributes["src"] in wanted
        ):
            allowed.add(place)
            wanted.remove(attributes["src"])
        elif (
            data
            and tag == "script"
            and attributes == {"type": DATA_TYPE, "id": data}
            and not block
        ):
            allowed.add(place)
            block = True
        elif (
            tag == "meta"
            and set(attributes) == {"http-equiv", "content"}
            and attributes["http-equiv"] == "Content-Security-Policy"
            and not policy
        ):
            allowed.add(place)
            policy = True
    return allowed


def nothing_fetched(
    page: Page,
    with_script: str = "",
    data: str = "",
    libraries: list[str] = (),
    font: str = "",
    icon: str = "",
) -> tuple[bool, str]:
    """No script, no form, no frame, and no address the browser fetches by itself.

    With "with_script", the name of a script of the site, the page may run
    that script, hold buttons that only the script listens to (spec 018), and
    carry the Content Security Policy (spec 015, criterion 7), with "data"
    hold its data in one block of JSON, and with "libraries" run the scripts
    of the library of the map (spec 016). With "font", a file of the site, the
    style may load it once (spec 018). A picture may point to a part of
    itself, such as url(#plate). With "icon", a picture of the site, the page may
    name it once as the icon of the tab (spec 019).
    """
    allowed = allowed_tags(page, with_script, data, libraries) if with_script else set()
    its_icon = {"rel": "icon", "href": icon, "type": "image/svg+xml"}
    tags = [
        entry
        for place, entry in enumerate(page.tags)
        if place not in allowed
        and not (with_script and inert_button(*entry))
        and not (icon and entry == ("link", its_icon))
    ]
    problems = sorted({f"<{tag}>" for tag, _ in tags if tag in FETCHING_TAGS})
    problems += sorted(
        {
            f"{name} in <{tag}>"
            for tag, attributes in tags
            for name in attributes
            if name in FETCHING_ATTRIBUTES or (name == "href" and tag != "a")
        }
    )
    style = page.style + "".join(
        attributes.get("style") or "" for _, attributes in page.tags
    )
    if font:
        style = style.replace(f"url({font})", "", 1)
    if "url(" in style.replace(" ", "").lower() or "@import" in style.lower():
        problems.append("an address in the style")
    # In a picture (SVG), fill, filter, marker-end and the like can fetch too
    problems += sorted(
        {
            f"url( in {name} of <{tag}>"
            for tag, attributes in page.tags
            for name, value in attributes.items()
            if name != "style"
            and "url(" in OWN_PART.sub("", value or "").replace(" ", "").lower()
        }
    )
    links = [href or "" for _, href in page.links]
    # A link leads to a page on the web, or to another page of the site or a
    # part of one (spec 013). links_to_parts checks that the part is there
    problems += [
        f"the link {href!r}"
        for href in links
        if not href.startswith("https://")
        and (not href or href.partition("#")[0] not in ["", *SITE_PAGES])
    ]
    detail = f"{len(page.tags)} tags, {len(links)} links that the visitor clicks"
    return result(problems, detail)


def style_hash(style: str) -> str:
    return (
        "sha256-" + base64.b64encode(hashlib.sha256(style.encode()).digest()).decode()
    )


def script_rules(
    page: Page,
    script: str,
    name: str,
    data: str = "",
    libraries: list[str] = (),
    policy: str = POLICY,
) -> tuple[bool, str]:
    """Spec 015, criterion 7: a page with a script carries its Content Security
    Policy, and its script holds none of the words of the spec and no address.
    "script" is the text of the script, "name" its file, "data" the id of the
    page's block of data, where it has one, and "libraries" the scripts of the
    library of the map, which run before it (spec 016). "policy" is the one the
    page must carry.

    The policy allows the style block of the page by its hash, so a change to
    the style that is not built again shows here.
    """
    problems = []
    policies = [
        attributes.get("content")
        for tag, attributes in page.tags
        if tag == "meta" and attributes.get("http-equiv") == "Content-Security-Policy"
    ]
    expected = policy.format(style=style_hash(page.style))
    if policies != [expected]:
        problems.append(f"the policy is {policies!r}, not {expected!r}")
    scripts = [attributes for tag, attributes in page.tags if tag == "script"]
    wanted = [{"type": DATA_TYPE, "id": data}] if data else []
    wanted += [{"src": library} for library in libraries]
    if scripts != [*wanted, {"src": name}]:
        problems.append(f"the scripts are {scripts!r}")
    lowered = script.lower()
    problems += [
        f"the script holds {word!r}"
        for word in NOT_IN_SCRIPT
        if word.lower() in lowered
    ]
    if ADDRESS.search(script):
        problems.append("the script holds an address")
    detail = (
        f"1 script of its own, {name}, of {len(script.splitlines())} lines, "
        f"without {len(NOT_IN_SCRIPT)} words and without an address, after "
        f"{len(libraries)} of the library; the policy with the hash of the style"
    )
    return result(problems, detail)


def links_to_parts(pages: dict[str, Page]) -> tuple[bool, str]:
    """Spec 013: a link to a part of a page leads to an element with that id.

    "pages" holds the pages of the site by their file names.
    """
    problems, count = [], 0
    for name, page in pages.items():
        for _, href in page.links:
            target, mark, part = (href or "").partition("#")
            if not mark or target.startswith("https://"):
                continue
            count += 1
            other = pages.get(target or name)
            if other is None or part not in other.ids:
                problems.append(f"{href!r} on {name}")
    return result(sorted(set(problems)), f"{count} links to a part of a page")


# Criterion 8


# Spec 011: the count of the filings read, per form. Counted here on its own,
# not with the code of the build
FORM_OF = {
    "8-K": "8-K",
    "8-K/A": "8-K",
    "6-K": "6-K",
    "6-K/A": "6-K",
    "10-Q": "10-Q",
    "10-Q/A": "10-Q",
}


def forms_line_matches(
    page: Page, answers: list[dict], filings: dict[str, dict]
) -> tuple[bool, str]:
    """Criterion 8 of spec 011: the line with the count per form fits the data."""
    forms = Counter(FORM_OF[filings[a["accession"]]["form"]] for a in answers)
    total = sum(forms.values())
    sentence = (
        f"Of the {total:,} filings read, {forms['8-K']:,} are 8-Ks, "
        f"{forms['6-K']:,} 6-Ks and {forms['10-Q']:,} 10-Qs, each with its amendments."
    )
    found = sentence in page.text
    return result([] if found else [f"the page lacks {sentence!r}"], sentence)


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


# Spec 009, criterion 8: the fields of each row, their accuracy, the missed deals

# The fields in the order of the numbers file, with the names the page gives them
FIELD_KEYS = ["other_party", "who_pays", "kind", "amount", "status"]
FIELD_NAMES = ["Other party", "Who pays", "Kind", "Amount", "Status"]
FIELDS_HEADER = ["Field"]
# The model of the cross-check of the reference
SECOND_MODEL = "Claude Opus 5.5"
# What the numbers file says of a field that passed T13
SHOWN_IN_NUMBERS = "The field is shown on the page"
# The bands of T16 in which the check found every person of set C
T16_SAFE = ("All of set C, at most 3 of set D", "All of set C, more than 3 of set D")
# The days of the second reading (T15)
T15_DAYS = ("2026-12-01", "2026-12-11")

FIELDS_TEXT_PARTS = [
    "The fields of a deal, and how often they are right",
    "the other party, who pays, the kind of deal, the amount and the status",
    "“not stated” means that the filing does not say.",
    "“not confirmed” means that the model gave a value",
    "No person checked the reference.",
    "Not measured: whether a person would record the same values as the reference.",
]
FIELDS_LINK_PARTS = [
    ("what each field means", FILE_IN_REPOSITORY + "docs/fields.md"),
    ("the results for the fields", FILE_IN_REPOSITORY + "docs/fields-and-quality.md"),
    ("their numbers", FILE_IN_REPOSITORY + "docs/fields-numbers.md"),
]


def fields_in_numbers(numbers: str, model_name: str) -> list[dict] | None:
    """For each field, what docs/fields-numbers.md says of the model of the page.

    The rows that agree with the reference, the same for the second model
    (None while it is not measured), and whether the page shows the field.
    None while the numbers file has no part for the model.
    """
    table = first_table(section(numbers, f"{model_name} on the test set"))
    if len(table) != len(FIELD_KEYS) + 1:
        return None
    second = first_table(section(numbers, "The cross-check of the reference"))
    safe = any(f"| T16 | {band} |" in numbers for band in T16_SAFE)
    fields = []
    for number, row in enumerate(table[1:]):
        shown = row[5] == SHOWN_IN_NUMBERS
        if FIELD_KEYS[number] == "other_party":
            shown = shown and safe
        fields.append(
            {
                "agree": row[1],
                "second": second[number + 1][1] if second else None,
                "shown": shown,
            }
        )
    return fields


def field_accuracy_matches(
    page: Page, in_numbers: list[dict], model_name: str
) -> tuple[bool, str]:
    """The table of the fields on the page holds the counts of the numbers file."""
    with_second = all(field["second"] for field in in_numbers)
    header = ["Field", model_name, *([SECOND_MODEL] if with_second else [])]
    wanted = [[*header, "On the page"]]
    for name, field in zip(FIELD_NAMES, in_numbers, strict=True):
        counts = [field["agree"], *([field["second"]] if with_second else [])]
        wanted.append([name, *counts, "shown" if field["shown"] else "not shown"])
    on_page = texts(page.table(FIELDS_HEADER))
    problems = []
    if on_page != wanted:
        problems.append(f"the table is {on_page} on the page, {wanted} in it")
    shown = sum(field["shown"] for field in in_numbers)
    return result(problems, f"{shown} of {len(in_numbers)} fields are shown")


def stored_fields(store) -> dict[str, dict]:
    """The fields of the rows as they are stored, without the answers that failed,
    and with the corrections of page/corrections.csv, which the pages show."""
    return {
        row["accession"]: row
        for row in corrected(store.rows("fields"))
        if row["state"] == "answered"
    }


def expected_deal(
    stored: dict | None, filing: dict, shown: list[bool]
) -> tuple[str, list[str]]:
    """The text of the cell "Deal" of one row, and the addresses its quotes link to.

    For each field that is shown: its name and its value, or "not confirmed"
    where no value is stored. Then the quotes, each linked to its document.
    """
    if stored is None:
        return "not recorded yet", []
    party = "the other party"
    if shown[0] and stored["other_party"] not in ("", "not stated"):
        party = stored["other_party"]
    company = filing["company"]
    who_pays = {
        "the filer": f"{company} pays, {party} receives",
        "the other party": f"{party} pays, {company} receives",
        "both": "both pay",
        "not stated": "not stated",
        "": "",
    }[stored["who_pays"]]
    if stored["amount_stated"] in ("", "none"):
        amount = "none stated" if stored["amount_stated"] else ""
    else:
        whole, _, rest = stored["amount"].partition(".")
        number = f"{int(whole):,}" + (f".{rest}" if rest else "")
        up_to = "up to " if stored["amount_stated"] == "up to" else ""
        amount = f"{up_to}{number} {stored['amount_unit']}"
    values = [stored["other_party"], who_pays, stored["kind"], amount, stored["status"]]
    folder = SEC_FOLDER.format(
        cik=filing["cik"], folder=filing["accession"].replace("-", "")
    )
    text, quotes, links = "", "", []
    for key, name, value, is_shown in zip(
        FIELD_KEYS, FIELD_NAMES, values, shown, strict=True
    ):
        if not is_shown:
            continue
        text += f"{name}: {value or 'not confirmed'}"
        if value and stored[f"{key}_quote"]:
            quotes += f"{name}: “{stored[f'{key}_quote']}”"
            links.append(f"{folder}/{stored[f'{key}_document']}")
    if quotes:
        text += "Quotes" + quotes
    return text, links


def fields_match(
    page_rows: list[list[dict]],
    expected: list[dict],
    stored: dict[str, dict],
    filings: dict[str, dict],
    shown: list[bool],
) -> tuple[bool, str]:
    """Each row shows the fields that passed, each with its quote, and no other."""
    problems = []
    with_fields = 0
    for number, (row, wanted) in enumerate(zip(page_rows, expected), start=1):
        accession = wanted["accession"]
        text, links = expected_deal(stored.get(accession), filings[accession], shown)
        with_fields += accession in stored
        if len(row) != 7:
            problems.append(f"row {number} has no cell for the fields")
        elif row[6]["text"] != text:
            problems.append(f"row {number} shows {row[6]['text']!r}, not {text!r}")
        elif row[6]["links"] != links:
            problems.append(f"the quotes of row {number} link to {row[6]['links']}")
        if problems:
            break
    detail = f"{with_fields} of {len(expected)} rows have stored fields"
    return result(problems, detail)


def read_in_part_matches(
    page: Page, answers: list[dict], stored: dict[str, dict]
) -> tuple[bool, str]:
    """Spec 009, criterion 11: the page counts the filings read in part."""
    rows = [*answers, *stored.values()]
    count = len({row["accession"] for row in rows if row["reason"] == "read in part"})
    if count:
        sentence = (
            f"Filings too long for the model, of which it read the first part: {count}."
        )
    else:
        sentence = "No filing was too long for the model."
    problems = [] if sentence in page.text else [f"missing: {sentence!r}"]
    return result(problems, f"{count} filings read in part")


def missed_sentences(
    answers: list[dict],
    filings: dict[str, dict],
    data_folder: Path = FIELDS_DATA_FOLDER,
) -> list[str] | None:
    """What the page says of T15, from the files of the second reading.

    None while there is no second reading, or while a filing it calls "yes"
    has no label of a person: the page then says nothing of it.
    """
    second = read_rows(Path(data_folder) / "second-reading.csv")
    labels = {
        row["accession"]: row["label"]
        for row in read_rows(Path(data_folder) / "second-reading-labels.csv")
    }
    said_yes = [row["accession"] for row in second if row["label"] == "yes"]
    if not second or any(accession not in labels for accession in said_yes):
        return None
    missed = sum(labels[accession] == "yes" for accession in said_yes)
    rows_yes = sum(
        answer["status"] == "answered"
        and answer["label"] == "yes"
        and T15_DAYS[0] <= filings[answer["accession"]]["day"] <= T15_DAYS[1]
        for answer in answers
    )
    sentences = [
        (
            f"read a second time the {len(second)} filings of {T15_DAYS[0]} to "
            f"{T15_DAYS[1]} that the model answered “no”"
        ),
        f"It answered “yes” for {len(said_yes) or 'none'} of them.",
    ]
    if said_yes:
        sentences.append(f"labelled {missed or 'none'} of them “yes”.")
    if missed:
        sentences.append(
            f"Deals the model missed: {missed}, out of {missed + rows_yes} "
        )
    else:
        sentences.append("No missed deal was found.")
    return sentences


def sentences_match(page: Page, sentences: list[str]) -> tuple[bool, str]:
    missing = [
        f"missing: {sentence!r}" for sentence in sentences if sentence not in page.text
    ]
    return result(missing, f"{len(sentences)} sentences compared with the data")


def fields_text_parts(page: Page) -> tuple[bool, str]:
    missing = [f"{part!r}" for part in FIELDS_TEXT_PARTS if part not in page.text]
    missing += [
        f"the link {text!r} to {href}"
        for text, href in FIELDS_LINK_PARTS
        if (text, href) not in page.links
    ]
    missing += [
        f"the file {href.removeprefix(FILE_IN_REPOSITORY)}"
        for _, href in FIELDS_LINK_PARTS
        if not (ROOT / href.removeprefix(FILE_IN_REPOSITORY)).is_file()
    ]
    detail = (
        f"{len(FIELDS_TEXT_PARTS)} parts of the text, {len(FIELDS_LINK_PARTS)} links"
    )
    return result(missing, detail)


# What the numbers file says of the model for the fields
CHOSEN = re.compile(
    r"That is (Claude \w+ [\d.]+?)\. The programs ask (Claude \w+ [\d.]+?) "
)
WAITING = re.compile(
    r"It cannot decide yet: .*? Until then the programs ask (Claude \w+ [\d.]+?) "
)


def fields_model(numbers: str) -> tuple[str, tuple[bool | None, str]]:
    """The model whose fields the page shows, and whether it is the one T13 chose.

    The numbers file says which model the rule of T13 chose, and which model
    the programs ask. Before the rule can decide, the line is not checked.
    """
    chosen = CHOSEN.search(numbers)
    if chosen:
        rule, asked = chosen.groups()
        problems = [] if rule == asked else [f"the programs ask {asked}"]
        return asked, result(problems, f"the rule of T13 chose {rule}")
    waiting = WAITING.search(numbers)
    if waiting:
        return waiting.group(1), (None, "the rule of T13 has not decided yet")
    return "", (None, "no model is measured yet")


def fields_results(
    page: Page,
    page_rows: list[list[dict]],
    expected: list[dict],
    answers: list[dict],
    filings: dict[str, dict],
    store,
) -> list[tuple[str, tuple[bool, str]]]:
    """The lines of the check for spec 009.

    While the numbers file holds no measurement of the model that answers the
    fields, the page shows no field, and one line says so.
    """
    numbers = FIELDS_NUMBERS_PATH.read_text() if FIELDS_NUMBERS_PATH.exists() else ""
    model_name, model_line = fields_model(numbers)
    in_numbers = fields_in_numbers(numbers, model_name) if model_name else None
    if in_numbers is None:
        none_shown = not page.table(FIELDS_HEADER) and all(
            len(row) == 6 for row in page_rows
        )
        problems = [] if none_shown else ["the page shows fields that are not measured"]
        return [
            (
                "009-8 the fields",
                result(problems, "not measured yet, and the page shows none"),
            )
        ]
    stored = stored_fields(store)
    shown = [field["shown"] for field in in_numbers]
    lines = [
        ("009-8 the model of the fields", model_line),
        (
            "009-8 the fields of each row",
            fields_match(page_rows, expected, stored, filings, shown),
        ),
        (
            "009-8 the accuracy of each field",
            field_accuracy_matches(page, in_numbers, model_name),
        ),
        ("009-8 the parts of the text on the fields", fields_text_parts(page)),
        (
            "009-11 the filings read in part",
            read_in_part_matches(page, answers, stored),
        ),
    ]
    sentences = missed_sentences(answers, filings)
    if sentences is None:
        absent = "Deals the model may have missed" not in page.text
        problems = [] if absent else ["the page gives a result that is not there yet"]
        lines.append(
            ("009-8 the missed deals", result(problems, "no result yet, none shown"))
        )
    else:
        lines.append(("009-8 the missed deals", sentences_match(page, sentences)))
    return lines


def shown_fields() -> dict[str, bool]:
    """Whether the page shows each field, as the numbers file of the fields says."""
    numbers = FIELDS_NUMBERS_PATH.read_text() if FIELDS_NUMBERS_PATH.exists() else ""
    model_name, _ = fields_model(numbers)
    in_numbers = fields_in_numbers(numbers, model_name) if model_name else None
    if in_numbers is None:
        return {}
    return {
        key: field["shown"] for key, field in zip(FIELD_KEYS, in_numbers, strict=True)
    }


def shown_fields_model() -> str:
    """The model that records the fields, as the numbers file of the fields
    names it, or "" while the file has no part for it."""
    numbers = FIELDS_NUMBERS_PATH.read_text() if FIELDS_NUMBERS_PATH.exists() else ""
    model_name, _ = fields_model(numbers)
    if model_name and fields_in_numbers(numbers, model_name) is not None:
        return model_name
    return ""


# Criterion 6 of spec 010


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def earlier_deals_match(page: Page, deals: list[dict], checks: list[dict], store):
    """Every deal of the table earlier_deals, in its order, with its date, its
    companies, the list it comes from and, for a deal of the sample, the result
    and the filing."""
    rows = page.table(EARLIER_HEADER)[1:]
    # The companies by their one name (spec 012), the rest in the list's words
    companies_text = read_names(store)
    problems = []
    if len(rows) != len(deals):
        problems.append(f"{len(rows)} rows on the page, {len(deals)} deals in the data")
    by_deal = {check["deal"]: check for check in checks}
    for number, (row, deal) in enumerate(zip(rows, deals, strict=False), start=1):
        cells = [cell["text"] for cell in row]
        check = by_deal.get(deal["deal"])
        wrong = []
        if cells[0] != deal["announced"]:
            wrong.append("date")
        if cells[1] != companies_text(deal):
            wrong.append("companies")
        if row[5]["links"] != [LIST_PAGES[deal["list"]]]:
            wrong.append("list")
        if check is None and cells[6] != "not checked":
            wrong.append("check")
        if check is not None and (
            not cells[6].startswith(check["outcome"])
            or row[6]["links"] != ([check["address"]] if check["address"] else [])
        ):
            wrong.append("check")
        if wrong:
            problems.append(f"row {number}: " + ", ".join(wrong))
    return result(problems, f"{len(rows)} deals")


def earlier_sample_matches(page: Page, deals: list[dict], checks: list[dict]):
    """The 20 deals of the sample, in their order, with result, quote and filing."""
    rows = page.table(SAMPLE_HEADER)[1:]
    sampled = [row["deal"] for row in read_csv(EARLIER_DATA / "sample.csv")]
    problems = []
    if [check["deal"] for check in checks] != sampled:
        problems.append("sample-checks.csv does not follow sample.csv")
    if len(rows) != len(checks):
        problems.append(f"{len(rows)} rows on the page, {len(checks)} in the data")
    announced = {deal["deal"]: deal["announced"] for deal in deals}
    for number, (row, check) in enumerate(zip(rows, checks, strict=False), start=1):
        cells = [cell["text"] for cell in row]
        expected_links = [check["address"]] if check["address"] else []
        if (
            cells[0] != announced[check["deal"]]
            or cells[3] != check["outcome"]
            or cells[5] != check["quote"]
            or row[6]["links"] != expected_links
        ):
            problems.append(f"row {number}")
    return result(problems, f"{len(rows)} deals of the sample")


def earlier_text_matches(page: Page, main_page: Page, checks: list[dict]):
    """What the page says about its sources and the check, and the link to it."""
    outcomes = [check["outcome"] for check in checks]
    agreed = outcomes.count("agrees")
    with_filing = agreed + outcomes.count("differs")
    percent = round(100 * agreed / with_filing) if with_filing else 0
    parts = [
        "They come from two public lists, not from the filings",
        "a row here has no quote from a filing",
        "Only a sample of 20 deals, drawn at random, was checked",
        (
            f"Of the {with_filing} deals of the sample for which a filing was found, "
            f"{agreed} agreed with it ({percent} %)"
        ),
        "Nothing on this page is investment advice.",
    ]
    problems = [f"missing: {part!r}" for part in parts if part not in page.text]
    links = set(page.links)
    for name, address in LIST_PAGES.items():
        if not any(href == address for _, href in links):
            problems.append(f"no link to the {name}")
    if LICENCE not in links:
        problems.append("no link to the licence")
    if ("Earlier deals", EARLIER_PAGE) not in main_page.links:
        problems.append("the main page does not link to it")
    return result(problems, f"{len(parts)} parts, the lists, the licence, the link")


def earlier_results(main_page: Page, store) -> list[tuple[str, tuple[bool, str]]]:
    if not EARLIER_PATH.exists():
        return [("010-6 the page Earlier deals", (False, "not written"))]
    page = Page(EARLIER_PATH.read_text())
    deals = store.rows("earlier_deals")
    checks = read_csv(EARLIER_DATA / "sample-checks.csv")
    return [
        (
            "010-6 every earlier deal with its list",
            earlier_deals_match(page, deals, checks, store),
        ),
        (
            "010-6 the sample with its result",
            earlier_sample_matches(page, deals, checks),
        ),
        ("010-6 the text and the links", earlier_text_matches(page, main_page, checks)),
    ]


FLOORS_PATH = Path(__file__).parent.parent / "docs" / "floors.md"


def floors_match(store, rule: str) -> tuple[bool, str]:
    """Criterion 1 of spec 015: the rule names the seven floors, and every
    company has a row with a floor of the rule and one sentence why.

    A company without a row stands under "Not placed yet" and fails nothing,
    so that a new company does not stop the daily run. The line says how many
    wait for Claude: criterion 1 holds when it says 0.
    """
    missing = [
        f"{name} ({key})"
        for key, name in FLOOR_NAMES.items()
        if f"| {name} | `{key}` |" not in rule
    ]
    if missing:
        return False, "docs/floors.md does not name the floor " + ", ".join(missing)
    rows = store.rows("company_floors")
    company_rows = store.rows("companies")
    problems = problems_of(rows, company_rows)
    if problems:
        return False, "; ".join(problems[:3])
    waiting = floor_counts(rows, company_rows)[NOT_PLACED]
    return True, (
        f"{len(rows)} companies, each on one of the {len(FLOOR_NAMES)} floors, "
        f"{waiting} not placed yet"
    )


SEATS_PATH = Path(__file__).parent.parent / "docs" / "seats.md"
# What the detail of a company says when its seat has no point on the map
NOT_ON_MAP = "so it is not on the map."
# The sections of docs/seats.md that the code and the page refer to
SEATS_SECTIONS = (
    "## Where a seat comes from",
    "## From a seat to a point",
    "## What a seat is not",
)


def panel_text(html: str, panel: str) -> str | None:
    """The text of the detail of the report with this id, or None if it
    has none."""
    found = html.find(f' id="{panel}" tabindex="-1"')
    if found < 0:
        return None
    start = html.rfind("<section", 0, found)
    return Page(html[start : html.find("</section>", found)]).text


def seats_match(store, rule: str, html: str) -> tuple[bool, str]:
    """Criterion 13 of spec 015: docs/seats.md says where a seat comes from and
    what it is not, every row of company_seats keeps the rule of
    deals/seats.py, and the detail of each company in the report names
    its seat and where it comes from, or says that it is not on the map.
    Since the start screen was removed on 2026-12-14, no overview counts the
    companies without a point; the report counts them on its map.

    A company without a row fails nothing, as for the floors: the line says
    how many companies with the SEC's number have no seat yet, and criterion
    13 holds when it says 0.
    """
    missing = [section for section in SEATS_SECTIONS if section not in rule]
    if missing:
        return False, "docs/seats.md has no section " + ", ".join(missing)
    rows = store.rows("company_seats")
    company_rows = store.rows("companies")
    lists = read_lists()
    problems = seats.problems_of(rows, company_rows, lists)
    by_key = {row["key"]: row for row in rows}
    keys = sorted(shown_names(company_rows))
    unseated = 0
    for key in keys:
        text = panel_text(html, key)
        if text is None:
            problems.append(f"{key}: no panel")
            continue
        row = by_key.get(key)
        point = point_of(row, lists) if row else None
        wanted = []
        if row:
            source = (
                "from the SEC's record of its business address."
                if row["by"] == seats.BY_SEC
                else "placed by Claude."
            )
            wanted.append(f"Its seat: {seat_text(row)}, {source}")
        if point is None:
            unseated += 1
            wanted.append(NOT_ON_MAP)
        elif row["listed_as"]:
            wanted.append(f"On the map it stands at {row['listed_as']}.")
        absent = [words for words in wanted if words not in text]
        if absent:
            problems.append(f"{key}: the panel does not say {absent[0]!r}")
    if problems:
        return False, "; ".join(problems[:3])
    found = seats.counts(rows, company_rows, lists)
    return True, (
        f"{found['SEC']} seats of the SEC and {found['Claude']} of Claude, "
        f"{found['on the map']} on the map, {unseated} not on it, "
        f"{len(seats.wanted(rows, company_rows))} with the SEC's number not "
        "fetched yet"
    )


# Spec 016: the map of the report

# The files of the site that the build does not write: the library of the
# map, the map file, the letters of its names, and their licences. Each is
# listed in page/vendor.csv with where it came from, its version, its licence
# and its checksum
VENDOR_PATH = ROOT / "page" / "vendor.csv"
VENDOR_HEADER = ["path", "source", "version", "licence", "sha256"]
VENDOR_FOLDERS = ["vendor", "map", "fonts"]
MAP_FILE = "map/world.pmtiles"
# Decided before the measurement (spec 016, decision 2). GitHub takes no file
# of 100 MB or more
MAP_LIMIT = 90_000_000
# The source of the map, as the page names it, and the licence of its data
OPENSTREETMAP = (
    "© OpenStreetMap contributors",
    "https://www.openstreetmap.org/copyright",
)
ODBL = "https://opendatacommons.org/licenses/odbl/1-0/"
NOTICE = "map/NOTICE.txt"
LICENCE_TEXT = "map/ODbL-1.0.txt"
LICENCE_TITLE = "Open Data Commons Open Database License (ODbL)"


def vendor_files(rows: list[dict], site: Path = SITE_FOLDER) -> tuple[bool, str]:
    """Every file in the folders vendor, map and fonts of the site is listed once in
    page/vendor.csv, with its source, version and licence, and has the
    checksum written there. So no file of the library or of the map changes
    without a change to that list."""
    problems = []
    on_disk = sorted(
        path.relative_to(site).as_posix()
        for folder in VENDOR_FOLDERS
        for path in (site / folder).rglob("*")
        if path.is_file()
    )
    listed = [row["path"] for row in rows]
    problems += [f"{path} is not in the list" for path in on_disk if path not in listed]
    problems += [
        f"{path} is listed twice" for path, n in Counter(listed).items() if n > 1
    ]
    for row in rows:
        path = site / row["path"]
        if row["path"].split("/")[0] not in VENDOR_FOLDERS:
            problems.append(f"{row['path']} is in no folder of the list")
        elif not path.is_file():
            problems.append(f"{row['path']} is missing")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            problems.append(f"{row['path']} has another checksum")
        if not all(row.get(key) for key in VENDOR_HEADER):
            problems.append(f"{row['path']} lacks its source, version or licence")
    size = sum((site / path).stat().st_size for path in on_disk)
    return result(problems, f"{len(on_disk)} files of {size:,} bytes")


def map_size(path: Path = SITE_FOLDER / MAP_FILE, limit: int = MAP_LIMIT):
    """The map file is at most 90 MB (spec 016, decision 2)."""
    size = path.stat().st_size
    problems = [] if size <= limit else ["the map file is larger"]
    return result(problems, f"{size:,} bytes, at most {limit:,}")


def map_sources_named(page: Page, notice: str, licence: str) -> tuple[bool, str]:
    """The report names OpenStreetMap as the source of the map, linked
    to its page of copyright, the notice beside the map file names the
    licence of its data, and the text of that licence lies beside it too
    (spec 016, decision 1 and criterion 8)."""
    problems = []
    if OPENSTREETMAP not in page.links:
        problems.append(f"the page has no link {OPENSTREETMAP!r}")
    if ODBL not in notice or LICENCE_TEXT.split("/")[-1] not in notice:
        problems.append(f"{NOTICE} does not name the licence and its text")
    if LICENCE_TITLE not in licence:
        problems.append(f"{LICENCE_TEXT} is not the text of the licence")
    return result(
        problems,
        f"the link to OpenStreetMap, the licence in {NOTICE} and {LICENCE_TEXT}",
    )


def links_there(page: Page, wanted: list[tuple[str, str]]) -> tuple[bool, str]:
    """The page holds each of these links, with its text and its address."""
    problems = [f"no link {link!r}" for link in wanted if link not in page.links]
    return result(problems, ", ".join(text for text, _ in wanted))


def map_texts_clean(texts: set[str]) -> tuple[bool, str]:
    """The texts in the tiles of the map file and in its metadata hold no
    e-mail address, telephone number or key. The search of the repository
    reads the map file's compressed bytes, where it would find nothing true
    (extraction.check), so the map is searched here, opened. Never says what
    it found."""
    contact = sum(contact_detail_in(text) for text in texts)
    keys = sum(bool(API_KEY.search(text)) for text in texts)
    problems = [f"{contact} with a contact detail"] if contact else []
    problems += [f"{keys} with a key"] if keys else []
    return result(problems, f"{len(texts):,} texts of the map file")


def checked(store) -> list[tuple[str, tuple[bool, str]]]:
    """Every line of the check, with the page as it is committed."""
    page = Page(FILINGS_PATH.read_text())
    measurement = read_measurement()
    model = chosen_model(model_results(measurement, read_prices()))
    if model is None:
        return [
            (
                "a model is chosen (spec 004), so there is a page to check",
                (False, "no model is chosen"),
            )
        ]
    model_name = MODELS[model][1]
    answers = read_answers(store, model, measurement["instructions"])
    filings = read_filings(store)
    numbers = NUMBERS_PATH.read_text()
    labelled = person_labels(read_rows(SAMPLE_PATH), read_rows(LABELS_Q_PATH))
    person = {name: entry["final"] for name, entry in labelled.items()}
    deal_of = {row["accession"]: row["deal"] for row in store.rows("deal_filings")}
    names = {row["deal"]: row["companies"] for row in store.rows("deals")}
    expected = in_deal_order(expected_rows(answers, filings, person), deal_of)
    table = page.table(FILINGS_HEADER)[1:]
    # A row of one cell names a deal, the rows under it are its filings (spec 012)
    page_rows = filing_rows(table)
    runs = store.rows("answer_runs")
    paths = repository_files()
    # Criterion 7 for every page of the site that is here
    site = {
        path.name: Page(path.read_text()) for path in sorted(SITE_FOLDER.glob("*.html"))
    }
    fetched = [
        (
            f"7 nothing the browser runs or fetches by itself, {name}",
            nothing_fetched(
                other,
                *SCRIPTS.get(name, ("", "")),
                LIBRARIES.get(name, []),
                FONTS.get(name, ""),
                ICONS.get(name, ""),
            ),
        )
        for name, other in site.items()
    ]
    for name, (script, data) in SCRIPTS.items():
        if name in site:
            fetched.append(
                (
                    f"015-7 the scripts and the policy of {name} (016-5, 016-6, 018-5)",
                    script_rules(
                        site[name],
                        (SITE_FOLDER / script).read_text(),
                        script,
                        data,
                        LIBRARIES.get(name, []),
                        POLICIES[name],
                    ),
                )
            )
    fetched.append(
        ("013-3 every link to a part of a page finds it", links_to_parts(site))
    )
    results = [
        ("2 the rows of the table", rows_match(page_rows, expected)),
        ("3 the links of the table", links_match(page_rows, expected)),
        ("012-6 the deals of the table", deals_match(table, expected, deal_of, names)),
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
                run_sentence(runs, answers, filings, store.rows("daily_runs")),
            ),
        ),
        *fetched,
        ("8 the parts of the text", text_parts(page, model_name)),
        ("007-8 the person's label in each row", person_column(page_rows, expected)),
        (
            "007-8 what a person found",
            person_matches(page, person_sentences(labelled, answers)),
        ),
        *fields_results(page, page_rows, expected, answers, filings, store),
        *earlier_results(page, store),
        ("011-8 the count per form", forms_line_matches(page, answers, filings)),
        (
            "015-1 every company on a floor",
            floors_match(store, FLOORS_PATH.read_text()),
        ),
        (
            "015-13 the seats",
            seats_match(
                store,
                SEATS_PATH.read_text(),
                DASHBOARD_PATH.read_text(),
            ),
        ),
        *design_results(
            page,
            FILINGS_PATH.read_text(),
            stored_fields(store),
            shown_fields(),
            len(answers),
            len(expected),
            store,
            shown_fields_model(),
        ),
        (
            "016-4 the library, the map and the font are the files of page/vendor.csv",
            vendor_files(read_csv(VENDOR_PATH)),
        ),
        ("016-4 the map file is at most 90 MB", map_size()),
        (
            "016-8 the report names the source of the map, the notice its licence",
            map_sources_named(
                site[DASHBOARD_PATH.name],
                (SITE_FOLDER / NOTICE).read_text(),
                (SITE_FOLDER / LICENCE_TEXT).read_text(),
            ),
        ),
        (
            "018-6 the start page links the legal notice and the privacy notice",
            links_there(site[STORY_PATH.name], STORY_LINKS),
        ),
        *story_results(STORY_PATH.read_text(), store),
        ("9 no e-mail address or telephone number", no_contact_details(paths)),
        ("9 no key for the API", no_api_keys(paths)),
        (
            "9 no e-mail address, telephone number or key in the map file",
            map_texts_clean(map_texts(SITE_FOLDER / MAP_FILE)),
        ),
    ]
    return results


def main() -> int:
    try:
        results = checked(open_store())
    except StoreError as problem:
        print(f"database: {problem} ... FAILED")
        return 1
    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {'ok' if ok else 'FAILED'}")
    return 0 if all(ok for _, (ok, _) in results) else 1


if __name__ == "__main__":
    sys.exit(main())
