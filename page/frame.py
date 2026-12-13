"""The look and the links that every page of AI Money Wire shares (spec 005).

One short style block, the visitor's own fonts, no picture, and nothing that
the browser loads from another address. The design package may change all of
it.

This file uses Python's own functions only. So the workflow that publishes
the page can write the page of the legal notice without installing anything.
"""

from html import escape

NAME = "AI Money Wire"
# The public repository and its files, decided in spec 005
REPOSITORY = "https://github.com/qmalikGH/ai-money-wire"
RULE = f"{REPOSITORY}/blob/main/docs/ai-deal-rule.md"
METHOD = f"{REPOSITORY}/blob/main/docs/extraction.md"
NUMBERS = f"{REPOSITORY}/blob/main/docs/extraction-numbers.md"
# What a person found when labelling a sample of the filings (spec 007)
PERSON_RESULTS = f"{REPOSITORY}/blob/main/docs/fresh-sample.md"
PERSON_NUMBERS = f"{REPOSITORY}/blob/main/docs/fresh-sample-numbers.md"
# The fields of a row, and how often they are right (spec 009)
FIELDS_MEANING = f"{REPOSITORY}/blob/main/docs/fields.md"
FIELDS_RESULTS = f"{REPOSITORY}/blob/main/docs/fields-and-quality.md"
FIELDS_NUMBERS = f"{REPOSITORY}/blob/main/docs/fields-numbers.md"
# The filter of the 10-Q, and what the 6-K and the 10-Q added (spec 011)
FILTER = f"{REPOSITORY}/blob/main/sources/filter.py"
SOURCES_RESULTS = f"{REPOSITORY}/blob/main/docs/sources.md"
# Filings that report the same deal, and the names of companies (spec 012)
DEALS_RESULTS = f"{REPOSITORY}/blob/main/docs/deals.md"

# The pages of the site. The workflow writes the page of the legal notice when
# it publishes the site, because the legal notice is kept as a secret.
HOME_PAGE = "index.html"
PRIVACY_PAGE = "privacy.html"
# The deals from before the main page starts, from public lists (spec 010)
EARLIER_PAGE = "earlier.html"
LEGAL_PAGE = "legal.html"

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
td.fields ul { margin: 0; padding-left: 1.1rem; }
td.fields { min-width: 16rem; }
tr.deal th { background: #e4eaf3; font-weight: bold; }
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
  table.filings td.fields { display: block; padding: 0.25rem 0; }
  table.filings tr.deal th { display: block; border: 0; }
  /* The header is hidden here, so each of the two labels says whose it is */
  table.filings td.model::before { content: "model: "; font-weight: normal; }
  table.filings td.person::before { content: "person: "; font-weight: normal; }
}
"""


def link(address: str, text: str) -> str:
    return f'<a href="{escape(address)}">{escape(text)}</a>'


def back_part() -> list[str]:
    """The top of every page but the first: the name, linked to the first page."""
    return ["<header>", f"<p>{link(HOME_PAGE, NAME)}</p>", "</header>"]


def footer_part() -> list[str]:
    links = [
        link(RULE, "The rule"),
        link(NUMBERS, "The numbers"),
        link(REPOSITORY, "The code"),
        link(LEGAL_PAGE, "Legal notice"),
        link(PRIVACY_PAGE, "Privacy"),
    ]
    return [
        "<footer>",
        "<p>" + " · ".join(links) + "</p>",
        "<p>Source of the filings: the SEC's EDGAR system.</p>",
        "</footer>",
    ]


def document(title: str, body: list[str]) -> str:
    """A whole page: the title, the style, and the lines of its body."""
    lines = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{escape(title)}</title>",
        "<style>",
        STYLE.rstrip("\n"),
        "</style>",
        "</head>",
        "<body>",
        *body,
        "</body>",
        "</html>",
    ]
    return "\n".join(lines) + "\n"
