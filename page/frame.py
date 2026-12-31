"""The look and the links that every page of AI Money Wire shares (spec 005).

One style block with the look of Q's mock-up (spec 013), the visitor's own
fonts, and nothing that the browser loads from another address.

This file uses Python's own functions only. So the workflow that publishes
the page can write the page of the legal notice without installing anything.
"""

from html import escape

NAME = "AI Money Wire"
# The public repository and its files, decided in spec 005
REPOSITORY = "https://github.com/qmalikGH/ai-money-wire"
# Where GitHub Pages publishes the site (spec 005). A link that is shared names its
# preview picture by this address (spec 019)
SITE = "https://qmalikgh.github.io/ai-money-wire/"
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
# How an amount in another currency becomes dollars, and the source of the
# rates (spec 025)
RATES_RULE = f"{REPOSITORY}/blob/main/docs/rates.md"
ECB = (
    "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/"
    "euro_reference_exchange_rates/html/index.en.html"
)
# The filter of the 10-Q, and what the 6-K and the 10-Q added (spec 011)
FILTER = f"{REPOSITORY}/blob/main/sources/filter.py"
SOURCES_RESULTS = f"{REPOSITORY}/blob/main/docs/sources.md"
# Filings that report the same deal, and the names of companies (spec 012)
DEALS_RESULTS = f"{REPOSITORY}/blob/main/docs/deals.md"

# The pages of the site. The workflow writes the page of the legal notice when
# it publishes the site, because the legal notice is kept as a secret. The
# start page is built from the story page of spec 018 (page/story.py) by
# portfolio/build.py. The report of 2026-12-14 was removed in spec 024; at its
# address stands a small page that says so (page/moved.py).
HOME_PAGE = "index.html"
REPORT_PAGE = "report.html"
FILINGS_PAGE = "filings.html"
PRIVACY_PAGE = "privacy.html"
# The deals from before the main page starts, from public lists (spec 010)
EARLIER_PAGE = "earlier.html"
LEGAL_PAGE = "legal.html"

# The look of Q's mock-up of 2026-12-05 (spec 013): its colours, cards and
# spacing, with the fonts the visitor's device already has
STYLE = """\
:root {
  --page: #F4F5F7;
  --ink: #14171F;
  --muted: #5B6270;
  --line: #D5D9E0;
  --link: #1D4ED8;
  --link-hover: #1E3A8A;
  --blue: #1D4ED8;
  --orange: #B4480E;
  --slate: #475569;
  --grey: #9AA1AD;
}
* { box-sizing: border-box; }
body {
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  line-height: 1.5;
  color: var(--ink);
  background: var(--page);
  margin: 0;
}
a { color: var(--link); }
a:hover { color: var(--link-hover); }
.top, main, footer { max-width: 1360px; margin: 0 auto; padding: 0 32px; }
.top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px 24px;
  padding-top: 20px;
  padding-bottom: 20px;
  border-bottom: 1px solid var(--line);
}
.brand { font-weight: 700; font-size: 18px; color: var(--ink); text-decoration: none; }
.top nav { display: flex; flex-wrap: wrap; gap: 4px 18px; }
.top nav a { color: var(--muted); text-decoration: none; font-weight: 600; }
.top nav a:hover { color: var(--ink); }
.pill {
  display: inline-block;
  border-radius: 999px;
  padding: 2px 10px;
  font-size: 13px;
  font-weight: 600;
  background: #E9EBEF;
  color: #333843;
  white-space: nowrap;
}
.top .pill { margin-left: auto; }
.pill.final { background: #E7F1EA; color: #14532D; }
.pill.open { background: #FBEEDD; color: #7A3A06; }
main { display: flex; flex-direction: column; gap: 24px; padding-top: 32px; padding-bottom: 32px; }
.hero h1 { font-size: 46px; line-height: 1.1; margin: 0 0 12px; letter-spacing: -0.02em; }
.hero p { font-size: 18px; color: var(--muted); margin: 0; max-width: 48rem; }
/* A page of text only, such as the privacy notice: one card */
main.text {
  display: block;
  max-width: 860px;
  margin: 32px auto;
  background: #fff;
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 24px 32px;
}
main.text h2 { margin-top: 24px; }
h1 { font-size: 34px; line-height: 1.15; margin: 0; }
h2 { font-size: 20px; margin: 0 0 12px; }
.card {
  background: #fff;
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 24px;
  min-width: 0;
}
.card > :last-child { margin-bottom: 0; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 24px; }
.tile .number { font-size: 38px; font-weight: 700; line-height: 1.1; margin: 0 0 6px; }
.tile .what { font-weight: 600; margin: 0 0 4px; }
.tile .source { font-size: 13px; color: var(--muted); margin: 0; }
.row { display: flex; flex-wrap: wrap; gap: 24px; align-items: flex-start; }
.map { flex: 999 1 620px; }
.newest { flex: 1 1 360px; }
.picture { overflow-x: auto; }
.picture svg { display: block; width: 100%; min-width: 640px; height: auto; }
.narrow { display: none; }
svg .company { fill: #fff; stroke: var(--ink); stroke-width: 1.2; }
svg .name { font-size: 13px; font-weight: 600; text-anchor: middle; fill: var(--ink); }
svg .amount {
  font-size: 12.5px;
  font-weight: 700;
  text-anchor: middle;
  paint-order: stroke;
  stroke: #fff;
  stroke-width: 4px;
  stroke-linejoin: round;
}
svg a:hover line, svg a:hover polygon { opacity: 0.75; }
.legend { display: flex; flex-wrap: wrap; gap: 6px 18px; list-style: none; padding: 0; margin: 12px 0; font-size: 13px; color: var(--muted); }
.legend li { display: flex; align-items: center; gap: 6px; }
.swatch { display: inline-block; width: 22px; height: 0; border-top: 3px solid; }
.swatch.dashed { border-top-style: dashed; border-color: var(--ink); }
.swatch.solid { border-color: var(--ink); }
.swatch.lighter { border-color: var(--ink); opacity: 0.7; }
.note { font-size: 14px; color: var(--muted); }
.newest ol { list-style: none; margin: 0; padding: 0; }
.newest li { border-top: 1px solid var(--line); padding: 10px 0; }
.newest li:first-child { border-top: 0; padding-top: 0; }
.newest .day { font-size: 13px; color: var(--muted); }
.newest .what { display: block; font-weight: 600; }
.newest .facts { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-top: 4px; font-size: 14px; }
.bars { display: flex; flex-direction: column; gap: 10px; }
.bar-row { display: grid; grid-template-columns: 300px 1fr; gap: 6px 16px; align-items: center; }
.bar-track { display: flex; align-items: center; gap: 10px; }
.bar-space { flex: 1 1 auto; min-width: 0; }
.bar { display: block; height: 18px; border-radius: 4px; border: 2px solid var(--grey); }
.bar.money { border-color: var(--blue); }
.bar.capacity { border-color: var(--orange); }
.bar.hardware { border-color: var(--slate); }
.bar.final { background: var(--grey); }
.bar.final.money { background: var(--blue); }
.bar.final.capacity { background: var(--orange); }
.bar.final.hardware { background: var(--slate); }
.bar-amount { font-size: 14px; font-weight: 600; white-space: nowrap; }
.steps { list-style: none; counter-reset: step; display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; padding: 0; margin: 0 0 16px; }
.steps li { counter-increment: step; border: 1px solid var(--line); border-radius: 12px; padding: 16px; }
.steps li::before { content: counter(step); display: inline-block; font-weight: 700; color: var(--blue); margin-bottom: 4px; }
.steps strong { display: block; }
.callout { background: #EEF2FB; border-radius: 12px; padding: 12px 16px; }
.scroll { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 16px; font-size: 15px; }
th, td {
  border-bottom: 1px solid var(--line);
  padding: 6px 10px;
  text-align: left;
  vertical-align: top;
}
th { background: var(--page); }
td.number, th.number { text-align: right; }
.label { font-weight: bold; white-space: nowrap; }
.day { white-space: nowrap; }
td.fields ul { margin: 0; padding-left: 1.1rem; }
td.fields { min-width: 16rem; }
tr.deal th { background: #EEF2FB; font-weight: bold; }
:target > th, :target > td { background: #FBEEDD; }
footer { border-top: 1px solid var(--line); padding-top: 16px; padding-bottom: 32px; color: var(--muted); font-size: 14px; }
/* On a phone, the cards fill the width and each filing becomes a block, with
   the quote on a line of its own */
@media (max-width: 40rem) {
  .top, main, footer { padding-left: 14px; padding-right: 14px; }
  .top .pill { margin-left: 0; }
  main { gap: 16px; padding-top: 20px; }
  .card, main.text { padding: 16px; }
  main.text { margin: 16px 14px; }
  .hero h1 { font-size: 32px; }
  .hero p { font-size: 16px; }
  .tiles { grid-template-columns: 1fr 1fr; gap: 12px; }
  .tile .number { font-size: 26px; }
  .row, .map, .newest { flex-basis: 100%; }
  .bar-row { grid-template-columns: 1fr; }
  .narrow { display: block; }
  th, td { padding: 4px 6px; }
  table.filings, table.filings tbody, table.filings tr { display: block; }
  table.filings thead { display: none; }
  table.filings tr { border-bottom: 1px solid var(--line); padding: 0.5rem 0; }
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


# The sections of the page of all filings that the header links to, by their ids
SECTIONS = [
    ("map", "Map"),
    ("deals", "Deals"),
    ("largest", "Largest"),
    ("method", "Method"),
]


def header_part(page: str = "", updated: str = "") -> list[str]:
    """The top of every page: the name, the links to the sections, the last update.

    On the page of all filings "page" is "", so its links stay on the page.
    Elsewhere they lead to the sections of that page. The name leads to the
    start page.
    """
    links = "".join(
        f'<a href="{escape(page)}#{name}">{escape(text)}</a>' for name, text in SECTIONS
    )
    pill = f'<span class="pill">Updated {escape(updated)}</span>' if updated else ""
    return [
        '<header class="top">',
        f'<a class="brand" href="{HOME_PAGE}">{escape(NAME)}</a>',
        f'<nav aria-label="Sections">{links}</nav>',
        *([pill] if pill else []),
        "</header>",
    ]


def back_part() -> list[str]:
    """The top of the other pages, linked to the sections of all filings."""
    return header_part(FILINGS_PAGE)


def card(lines: list[str], name: str = "", kind: str = "") -> list[str]:
    """A white card around some lines, with an id to link to if it has a name."""
    classes = f"card {kind}".strip()
    named = f' id="{escape(name)}"' if name else ""
    return [f'<section class="{classes}"{named}>', *lines, "</section>"]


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
