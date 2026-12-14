"""The start screen of spec 015: the stack of the AI stack, the panel of what is
selected, and the newest deals of filings.

page.build writes it into page/site/explorer.html. Until Q has looked at it,
it stands beside the main page of package 013 (spec 015, "In scope", 3 and 4).

Every panel is written here as HTML, hidden until it is selected: the stack in
numbers, each floor, each company and each deal. The script
page/site/explorer.js gets no data. It reads the part of the address after
"#", shows that panel and lights the parts of the picture whose classes name
it (page/stack.py). Without a script, every link still opens its panel: the
style sheet shows the panel that the address names.

The look is look B, "Graphite", which Q picked on 2026-12-14: a dark warm
ground, one accent colour for the deals of filings and for what is selected,
the serif of the visitor's device for headings, amounts and quotes, and its
sans-serif for the rest. A Content Security Policy in the page tells the
browser to run only the site's own script, to use only this style block, and
to connect nowhere.

Every value from the data goes through html.escape.
"""

import base64
import hashlib
from decimal import Decimal
from html import escape

from deals.companies import earlier_names
from deals.floors import FLOORS, floor_of
from earlier.files import LISTS, PAGE_STARTS, SAMPLE_SIZE
from earlier.report import plain
from page.frame import (
    EARLIER_PAGE,
    HOME_PAGE,
    LEGAL_PAGE,
    NAME,
    NUMBERS,
    PRIVACY_PAGE,
    REPOSITORY,
    RULE,
    link,
)
from page.map import company_names, is_final
from page.overview import newest_deals
from page.places import read_lists, seat_text
from page.stack import LEFT as STACK_LEFT
from page.stack import (
    UNPLACED,
    floor_list,
    flow_id,
    flows_of,
    seat_points,
    size,
    world_svg,
)

EXPLORER_PAGE = "explorer.html"
SCRIPT = "explorer.js"
# How many deals of filings the tiles show (spec 015, "Other decisions")
TILES = 12
# The heading of the page, one sentence
HEADING = "Who pays whom in the AI boom, as the filings say."
# The pages that hold what the main page of package 013 holds, until they are
# pages of their own (spec 015, "In scope", 5)
ALL_FILINGS = f"{HOME_PAGE}#deals"
METHOD = f"{HOME_PAGE}#method"
# Where a company's seat comes from, and what it is not
SEATS_RULE = f"{REPOSITORY}/blob/main/docs/seats.md"
# A company's filings at the SEC
SEC_COMPANY = "https://www.sec.gov/edgar/browse/?CIK="

# Who stands on each floor, as docs/floors.md says in "The seven floors"
FLOOR_TEXT = {
    "money": "Banks, funds and investors: companies whose business is money.",
    "models": "Who builds AI models or software, and buys the computing to run it.",
    "cloud": "Who rents out computing: servers with chips, by the hour or by contract.",
    "data-centres": (
        "Who builds, owns or runs the buildings that hold the servers, and "
        "leases their space and capacity."
    ),
    "chips": "Who makes chips, servers, networking or storage equipment.",
    "power": (
        "Who makes or sells electricity and energy, or owns the land on which "
        "the rest stands."
    ),
    "outside": "Whose business is elsewhere, such as aviation, paper or a state.",
    UNPLACED: "Companies of the daily run that Claude has not placed on a floor yet.",
}

# The look B "Graphite" (spec 015). Every colour of the page is one of these
STYLE = """\
:root {
  --ground: #151412;
  --raised: #1D1C19;
  --hover: #24221E;
  --text: #EEEAE1;
  --muted: #A29C8F;
  --quote: #B9B3A6;
  --dot: #857D6B;
  --dim: #4A463F;
  --listed: #8A8478;
  --listed-on: #CFC9BC;
  --accent: #F2A83E;
  --serif: ui-serif, "New York", Charter, "Bitstream Charter", "Iowan Old Style", "Source Serif Pro", Georgia, serif;
  --sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
  --mono: ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
  color-scheme: dark;
}
* { box-sizing: border-box; }
html { background: var(--ground); }
body { margin: 0; font: 16px/1.55 var(--sans); color: var(--text); background: var(--ground); }
a { color: var(--text); text-decoration-color: var(--dot); text-underline-offset: 3px; }
a:hover { text-decoration-color: var(--accent); }
a:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; border-radius: 2px; }
.top, main, footer { max-width: 1440px; margin: 0 auto; padding: 0 48px; }
.top { display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px 32px; padding-top: 24px; }
.brand { font: 400 21px/1.3 var(--serif); text-decoration: none; }
.top nav { display: flex; flex-wrap: wrap; gap: 4px 24px; margin-left: auto; }
.top nav a { color: var(--muted); text-decoration: none; font-size: 15px; }
.top nav a:hover { color: var(--text); }
.intro h1 { font: 400 52px/1.08 var(--serif); letter-spacing: -0.015em; margin: 48px 0 12px; }
.intro p { color: var(--muted); margin: 0; max-width: 46em; }
.explorer { display: grid; grid-template-columns: minmax(0, 1fr) 400px; gap: 56px; align-items: start; }
.stack-box { margin: 16px 0 0; }
.stack { display: block; width: 100%; height: auto; max-height: calc(100vh - 48px); }
.mono { font-family: var(--mono); font-size: 0.8125em; }
/* The panels: the one the address names, or the stack in numbers */
.panels { position: sticky; top: 0; max-height: 100vh; overflow-y: auto; padding: 32px 4px 32px 0; scrollbar-width: thin; scrollbar-color: var(--dim) transparent; }
html:not(.js) .panel { display: none; }
html:not(.js) .panel:target, html:not(.js) .panel.first { display: block; }
html:not(.js) .panel:target ~ .panel.first { display: none; }
.js .panel { display: none; }
.js .panel.is-shown { display: block; }
.panel:focus { outline: none; }
.panel h2 { font: 400 30px/1.15 var(--serif); letter-spacing: -0.01em; margin: 0 0 12px; }
.panel h3 { font: 600 14px/1.4 var(--sans); color: var(--muted); margin: 32px 0 10px; }
.panel p { margin: 0 0 12px; }
.panel ul, .panel ol { list-style: none; margin: 0; padding: 0; }
.amount { font: 400 40px/1.1 var(--serif); margin: 8px 0 12px; }
.date { white-space: nowrap; }
.facts { color: var(--muted); }
.quote { font-family: var(--serif); font-size: 17px; line-height: 1.6; color: var(--quote); }
.quote a { color: var(--quote); text-decoration-color: var(--dim); }
.note { font-size: 14px; color: var(--muted); }
.pips { display: flex; flex-wrap: wrap; gap: 3px; margin-top: 6px; }
.pips span, .pip { display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: var(--dot); }
.pips .filing, .pip.filing { background: var(--accent); }
.pips .listed, .pip.listed { background: var(--listed-on); }
.floors li a, .bars li { display: block; padding: 8px 0; text-decoration: none; }
.floors .head, .bars .head { display: flex; justify-content: space-between; gap: 16px; }
.floors a:hover .name { text-decoration: underline; text-decoration-color: var(--accent); }
.count { font-family: var(--mono); font-size: 13px; color: var(--muted); }
.legend li { display: flex; align-items: center; gap: 12px; padding: 3px 0; color: var(--muted); font-size: 15px; }
.legend svg { width: 40px; height: 10px; flex: none; }
.legend path { fill: none; stroke-width: 1.6; }
.legend .filing { stroke: var(--accent); }
.legend .listed { stroke: var(--listed-on); }
.legend .open { stroke: var(--text); stroke-dasharray: 0.5 4.5; stroke-linecap: round; stroke-width: 2; }
.companies li { display: flex; justify-content: space-between; gap: 16px; padding: 4px 0; }
.deal-list li { padding: 6px 0; }
.deal-list a { display: block; text-decoration: none; }
.deal-list .who { text-decoration: underline; text-decoration-color: var(--dot); text-underline-offset: 3px; }
.deal-list a:hover .who { text-decoration-color: var(--accent); }
.deal-list .what { display: block; font-size: 14px; color: var(--muted); }
.deal-list .pip { margin-right: 8px; vertical-align: 1px; }
.filing-entry { margin: 0 0 28px; }
.filing-entry .quote { margin: 8px 0 12px; }
.fields { margin: 0; }
.fields div { padding: 10px 0 0; }
.fields dt { font-size: 14px; color: var(--muted); }
.fields dd { margin: 0; }
.fields dd.quote { font-size: 15px; line-height: 1.55; }
.fields .right { font-size: 13px; color: var(--muted); }
.sides div { display: flex; gap: 12px; padding: 2px 0; }
.sides dt { color: var(--muted); min-width: 6.5em; }
.sides dd { margin: 0; }
/* The stack */
.stack .side { fill: #1B1A17; }
.stack .land { fill: #444037; }
.stack .edge { fill: none; stroke: var(--dim); stroke-width: 1; }
.stack .shadow { fill: #000; opacity: 0.22; }
.stack .tray-name { font: 12px var(--sans); fill: var(--muted); }
.stack .lift { opacity: 0; }
.stack .floor-name { font: 15px var(--sans); fill: var(--text); text-anchor: end; }
.stack .floor-count { font: 13px var(--sans); fill: var(--muted); text-anchor: end; }
.stack .floor:hover .floor-name { fill: var(--accent); }
.stack a:focus { outline: none; }
.stack.has-sel .wire:not(.on):not(.sel):not(.peek) { opacity: 0.12; }
.stack .hit { fill: none; stroke: #000; stroke-opacity: 0; stroke-width: 9; pointer-events: none; }
.stack .wire.on .hit, .stack .wire.sel .hit { pointer-events: stroke; }
.stack .line, .stack .glow { fill: none; pointer-events: none; }
.stack .filing .line { stroke: var(--accent); stroke-width: 1; opacity: 0.42; }
.stack .listed .line { stroke: var(--listed-on); stroke-width: 0.9; opacity: 0.14; }
.stack .wire.peek .line { opacity: 0.95; }
.stack .open .line { stroke-dasharray: 0.5 4; stroke-linecap: round; stroke-width: 1.6; }
.stack .glow { stroke: var(--accent); stroke-width: 7; opacity: 0; }
.stack .head { opacity: 0; pointer-events: none; fill: var(--accent); }
.stack .listed .head { fill: var(--listed-on); }
.stack .wire:hover .line { opacity: 1; }
.stack .wire.peek .head { opacity: 1; }
.stack .dot .core { fill: var(--muted); }
.stack .dot .halo { fill: var(--accent); opacity: 0; pointer-events: none; }
.stack .dot .core { stroke: transparent; stroke-width: 1.6; }
.stack .dot:hover .core { fill: var(--text); }
.stack .label { font: 13px var(--sans); fill: var(--text); paint-order: stroke; stroke: var(--ground); stroke-width: 4px; stroke-linejoin: round; opacity: 0; pointer-events: none; }
.stack .label.named { opacity: 1; fill: var(--quote); }
.stack .leader { fill: none; stroke: var(--muted); stroke-width: 0.8; opacity: 0.8; }
.stack .label.peek { opacity: 1; fill: var(--text); }
/* What a selection lights, and what steps back */
.stack .floor.sel .lift { opacity: 1; }
.stack .floor.sel .shadow { opacity: 0.5; }
.stack .floor.sel .edge { stroke: var(--accent); }
.stack.sel-floor .floor:not(.sel) { opacity: 0.45; }
.stack.sel-flow .floor:not(.on) { opacity: 0.45; }
.stack.has-sel .dot:not(.on):not(.sel):not(.peek) { opacity: 0.3; }
.stack .dot.peek .core { fill: var(--text); }
.stack.has-sel .label.named:not(.on):not(.sel):not(.peek) { opacity: 0; }
.stack .dot.on .core { fill: var(--text); }
.stack .dot.sel .core { fill: var(--accent); }
.stack .dot.sel .halo { opacity: 0.25; }
.stack .wire.on .line { opacity: 1; stroke-width: 1.7; }
.stack .listed.on .line { stroke: var(--listed-on); }
.stack .wire.on .head { opacity: 1; }
.stack .wire.sel .line { stroke: var(--accent); opacity: 1; stroke-width: 2.6; }
.stack .wire.sel .glow { opacity: 0.28; }
.stack .wire.sel .head { opacity: 1; fill: var(--accent); }
.stack .label.on, .stack .label.sel { opacity: 1; fill: var(--text); }
.stack .label.sel { fill: var(--accent); }
.stack .floor, .stack .wire, .stack .dot, .stack .label, .stack .lift, .stack .shadow { transition: opacity 0.24s ease-out; }
/* The newest deals */
.newest { margin: 56px 0 0; }
.newest h2 { font: 400 28px/1.2 var(--serif); margin: 0 0 6px; }
.newest > p { color: var(--muted); margin: 0 0 20px; }
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 16px; list-style: none; margin: 0; padding: 0; }
.tile a { display: flex; flex-direction: column; gap: 6px; height: 100%; padding: 16px 18px 18px; background: var(--raised); border-radius: 4px; text-decoration: none; }
.tile a:hover { background: var(--hover); }
.tile.sel a { box-shadow: inset 0 0 0 1px var(--accent); }
.tile .day { font-family: var(--mono); font-size: 13px; color: var(--muted); }
.tile .who { font: 400 18px/1.3 var(--serif); }
.tile .what { font-size: 14px; color: var(--muted); }
.tile .amount { font: 400 22px/1.2 var(--serif); margin-top: auto; padding-top: 8px; }
footer { margin-top: 72px; padding-top: 24px; padding-bottom: 40px; color: var(--muted); font-size: 14px; }
footer ul { display: flex; flex-wrap: wrap; gap: 4px 24px; list-style: none; margin: 0 0 8px; padding: 0; }
footer a { color: var(--muted); }
footer p { margin: 0; }
@media (max-width: 1100px) {
  .explorer { grid-template-columns: minmax(0, 1fr); gap: 8px; }
  .panels { position: static; max-height: none; overflow: visible; padding-top: 24px; }
}
@media (max-width: 640px) {
  .top, main, footer { padding-left: 20px; padding-right: 20px; }
  .intro h1 { font-size: 36px; margin-top: 32px; }
  .stack-box { overflow: hidden; }
  .stack-box .stack { width: WIDE%; max-height: none; margin-left: -SHIFT%; }
  .stack .floor-name, .stack .floor-count, .stack .label, .stack .tray-name { display: none; }
  .panel h2 { font-size: 28px; }
  .tiles { grid-template-columns: minmax(0, 1fr); }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition: none !important; scroll-behavior: auto !important; }
}
"""


def phone_style() -> str:
    """The style with the picture cut to its floors on a phone, without the names.

    The names of the floors stand left of the floors, so on a phone the
    picture is made wider than the screen and moved left by that room.
    """
    width, _ = size(len(FLOORS))
    cut = STACK_LEFT - 12
    wide = 100 * width / (width - cut)
    shift = 100 * cut / (width - cut)
    return STYLE.replace("WIDE%", f"{wide:.2f}%").replace("SHIFT%", f"{shift:.2f}%")


def style_hash(style: str) -> str:
    """The hash with which the Content Security Policy allows the style block."""
    digest = hashlib.sha256(style.encode()).digest()
    return "sha256-" + base64.b64encode(digest).decode()


def policy(style: str) -> str:
    """The Content Security Policy of the page (spec 015, criterion 7).

    Scripts and pictures only from the site's own address, the one style
    block of the page, and no connection, form or base address.
    """
    return (
        "default-src 'none'; "
        "script-src 'self'; "
        f"style-src '{style_hash(style)}'; "
        "img-src 'self'; "
        "base-uri 'none'; "
        "form-action 'none'"
    )


# The words of a deal


def panel_id(fact: dict) -> str:
    """The address of the panel of a deal: of a filing or of a list."""
    return ("deal-" if fact["from_filing"] else "earlier-") + fact["deal"]


def big_amount(fact: dict) -> str:
    """The amount of a deal as the panel and the tiles show it: $1.5 billion."""
    if fact["amount"] is None:
        return "No amount stated"
    start = "Up to " if fact["stated"] == "up to" else ""
    amount = fact["amount"]
    if fact["unit"] != "USD":
        return f"{start}{amount:,} {fact['unit']}"
    for size_of, unit in ((Decimal(10) ** 9, "billion"), (Decimal(10) ** 6, "million")):
        if amount >= size_of:
            digits = f"{amount / size_of:,.2f}".rstrip("0").rstrip(".")
            return f"{start}${digits} {unit}"
    return f"{start}${amount:,.0f}"


def date(text: str) -> str:
    """A day, or a day and a time, that never breaks between two lines."""
    return f'<span class="date">{escape(text)}</span>'


def plural(count: int, word: str, words: str = "") -> str:
    return f"{count} {word if count == 1 else words or word + 's'}"


class Explorer:
    """The data of the start screen, read once, and the HTML of each part."""

    def __init__(self, store, facts: list[dict], groups: list[dict], measured: dict):
        self.facts = facts
        self.filing_facts = [fact for fact in facts if fact["from_filing"]]
        self.listed_facts = [fact for fact in facts if not fact["from_filing"]]
        self.groups = {group["deal"]: group for group in groups}
        self.measured = measured
        self.names = company_names(store)
        self.keys = sorted(self.names)
        floor_rows = store.rows("company_floors")
        self.floor_of = floor_of(floor_rows)
        seat_rows = store.rows("company_seats")
        self.seat_row = {row["key"]: row for row in seat_rows}
        # The point of each seat that the lists of page/geo/ place
        self.seats = seat_points(seat_rows, read_lists())
        self.why = {row["key"]: row["why"] for row in floor_rows}
        self.floors = floor_list(self.keys, self.floor_of)
        company_rows = store.rows("companies")
        self.key_of_name = {row["name"]: row["key"] for row in company_rows}
        self.other_names: dict[str, list[str]] = {key: [] for key in self.keys}
        for row in company_rows:
            if row["name"] != self.names[row["key"]]:
                self.other_names[row["key"]].append(row["name"])
        self.earlier_names = earlier_names(store.rows("earlier_names"))
        self.listed = {
            deal["deal"]: deal
            for deal in store.rows("earlier_deals")
            if deal["deal"] in {fact["deal"] for fact in self.listed_facts}
        }
        # The companies of each deal: the filer and the other party of each of
        # its filings, or every company that a list names for it
        self.companies_of: dict[str, list[str]] = {}
        for row in store.rows("deal_filings"):
            named = self.companies_of.setdefault("deal-" + row["deal"], [])
            for key in (row["filer"], row["other_party"]):
                if key and key not in named:
                    named.append(key)
        for deal in self.listed.values():
            named = []
            for column in ("provider", "buyer", "financiers"):
                for key in self.keys_named(deal[column]):
                    if key not in named:
                        named.append(key)
            self.companies_of["earlier-" + deal["deal"]] = named
        self.wires = [self.wire(fact) for fact in facts if fact["payer"]]
        self.deals_of: dict[str, list[str]] = {key: [] for key in self.keys}
        for fact in sorted(facts, key=lambda f: (f["day"], f["deal"]), reverse=True):
            for key in self.companies_of.get(panel_id(fact), []):
                self.deals_of[key].append(panel_id(fact))

    def floor(self, key: str) -> str:
        return self.floor_of.get(key, UNPLACED)

    def keys_named(self, value: str) -> list[str]:
        """The keys of the companies that a value of a list names."""
        names = self.earlier_names.get(value, [])
        return [self.key_of_name[name] for name in names if name in self.key_of_name]

    def title(self, fact: dict) -> str:
        """Who pays whom, or the companies of a deal without a payer."""
        if fact["payer"]:
            return f"{self.names[fact['payer']]} pays {self.names[fact['receiver']]}"
        if fact["from_filing"]:
            return fact["companies"]
        deal = self.listed[fact["deal"]]
        parts = []
        for column in ("provider", "buyer", "financiers"):
            if deal[column]:
                keys = self.keys_named(deal[column])
                text = ", ".join(dict.fromkeys(self.names[k] for k in keys))
                parts.append(text or deal[column])
        return " and ".join(parts) or "Companies not stated"

    def wire(self, fact: dict) -> dict:
        details = [big_amount(fact), fact["day"]]
        return {
            "id": panel_id(fact),
            "title": f"{self.title(fact)}: " + ", ".join(details),
            "payer": fact["payer"],
            "receiver": fact["receiver"],
            "payer_floor": self.floor(fact["payer"]),
            "receiver_floor": self.floor(fact["receiver"]),
            "from_filing": fact["from_filing"],
            "status": fact["status"],
        }

    # The parts of the page

    def stack(self) -> list[str]:
        return world_svg(
            self.keys, self.floor_of, self.names, self.wires, self.deals_of, self.seats
        )

    def company_link(self, key: str) -> str:
        return f'<a href="#{escape(key)}">{escape(self.names[key])}</a>'

    def floor_name(self, floor: str) -> str:
        return dict(self.floors)[floor]

    def overview_panel(self) -> list[str]:
        on = {floor: 0 for floor, _ in self.floors}
        for key in self.keys:
            on[self.floor(key)] += 1
        from_filings = sum(wire["from_filing"] for wire in self.wires)
        flows = flows_of(self.wires, self.floors)
        unseated = sum(key not in self.seats for key in self.keys)
        lines = [
            (
                '<section class="panel first" id="overview" tabindex="-1" '
                'aria-labelledby="overview-title">'
            ),
            (
                f'<h2 id="overview-title">{len(self.keys)} companies on '
                f"{len(self.floors)} floors</h2>"
            ),
            (
                "<p>Each floor is a map of the world. Each dot is a company at its "
                "seat, on the floor of the business it does in its deals. In "
                f"{len(self.wires)} deals one of them pays another: {from_filings} "
                f"from filings since {date(PAGE_STARTS)}, and "
                f"{len(self.wires) - from_filings} from two public lists before. "
                "Select a floor, a company or a stream below to see its deals one "
                "by one.</p>"
            ),
            "<h3>Where the money goes</h3>",
            '<ul class="floors">',
        ]
        by_size = sorted(flows.items(), key=lambda item: -len(item[1]))
        for (payer_floor, receiver_floor), wires in by_size:
            pips = "".join(
                f'<span class="{"filing" if wire["from_filing"] else "listed"}"></span>'
                for wire in sorted(wires, key=lambda w: not w["from_filing"])
            )
            lines.append(
                f'<li><a href="#{flow_id(payer_floor, receiver_floor)}">'
                f'<span class="head"><span class="name">'
                f"{escape(self.flow_name(payer_floor, receiver_floor))}</span>"
                f'<span class="count">{len(wires)}</span></span>'
                f'<span class="pips" aria-hidden="true">{pips}</span></a></li>'
            )
        lines += [
            "</ul>",
            "<h3>The floors</h3>",
            '<ul class="floors">',
        ]
        for floor, name in self.floors:
            pips = "<span></span>" * on[floor]
            lines.append(
                f'<li><a href="#floor-{floor}"><span class="head">'
                f'<span class="name">{escape(name)}</span>'
                f'<span class="count">{on[floor]}</span></span>'
                f'<span class="pips" aria-hidden="true">{pips}</span></a></li>'
            )
        lines += [
            "</ul>",
            "<h3>How to read the picture</h3>",
            '<ul class="legend">',
            legend_line("filing", "A deal in a filing, with its quotes"),
            legend_line("listed", "A deal from a public list"),
            legend_line("open", "Not final yet, such as a letter of intent"),
            "</ul>",
            (
                '<p class="note">A wire leads from the company that pays to the '
                "company that receives, and its tip points to the one that "
                "receives. Between two companies of one floor it is an arc. Where "
                "several companies share a city, their dots stand close around "
                "it.</p>"
            ),
            (
                '<p class="note">A seat is the address of a company\'s head office, '
                "as the SEC records it or as Claude placed it. It is not the place "
                "where the money of a deal lands: data centres and factories often "
                "stand elsewhere. A company whose seat no list of places holds "
                "stands beside its floor, under “No seat yet”: "
                f"{unseated} of {len(self.keys)} today. "
                f"{link(SEATS_RULE, 'Where a seat comes from')}.</p>"
            ),
            "</section>",
        ]
        return lines

    def flow_name(self, payer_floor: str, receiver_floor: str) -> str:
        if payer_floor == receiver_floor:
            return f"Within {self.floor_name(payer_floor)}"
        return f"{self.floor_name(payer_floor)} to {self.floor_name(receiver_floor)}"

    def flow_panel(self, pair: tuple[str, str], wires: list[dict]) -> list[str]:
        payer_floor, receiver_floor = pair
        panel = flow_id(*pair)
        from_filings = sum(wire["from_filing"] for wire in wires)
        payer_name = self.floor_name(payer_floor)
        if payer_floor == receiver_floor:
            who = f"a company of {escape(payer_name)} pays another of the same floor"
            floors = f'<a href="#floor-{payer_floor}">{escape(payer_name)}</a>'
        else:
            receiver_name = self.floor_name(receiver_floor)
            who = (
                f"a company of {escape(payer_name)} pays a company of "
                f"{escape(receiver_name)}"
            )
            floors = (
                f'<a href="#floor-{payer_floor}">{escape(payer_name)}</a> and '
                f'<a href="#floor-{receiver_floor}">{escape(receiver_name)}</a>'
            )
        pips = "".join(
            f'<span class="{"filing" if wire["from_filing"] else "listed"}"></span>'
            for wire in sorted(wires, key=lambda w: not w["from_filing"])
        )
        facts = {panel_id(fact): fact for fact in self.facts}
        deals = sorted(
            (facts[wire["id"]] for wire in wires),
            key=lambda fact: (fact["day"], fact["deal"]),
            reverse=True,
        )
        lines = [
            (
                f'<section class="panel" id="{panel}" tabindex="-1" '
                f'aria-labelledby="{panel}-title">'
            ),
            f'<h2 id="{panel}-title">{escape(self.flow_name(*pair))}</h2>',
            (
                f"<p>{plural(len(wires), 'deal')} in which {who}: {from_filings} "
                f"in filings and {len(wires) - from_filings} from public lists.</p>"
            ),
            f'<p class="pips" aria-hidden="true">{pips}</p>',
            f"<p>The floors: {floors}.</p>",
            f"<h3>Its {plural(len(wires), 'deal')}</h3>",
            '<ul class="deal-list">',
            *(self.deal_line(fact) for fact in deals),
            "</ul>",
            "</section>",
        ]
        return lines

    def floor_panel(self, floor: str, name: str) -> list[str]:
        keys = sorted(
            (key for key in self.keys if self.floor(key) == floor),
            key=lambda key: (self.names[key].lower(), key),
        )
        bars = {other: [] for other, _ in self.floors}
        for wire in self.wires:
            ends = (wire["payer_floor"], wire["receiver_floor"])
            if floor not in ends:
                continue
            other = ends[1] if ends[0] == floor else ends[0]
            bars[other].append(wire)
        title_id = f"floor-{floor}-title"
        lines = [
            (
                f'<section class="panel" id="floor-{floor}" tabindex="-1" '
                f'aria-labelledby="{title_id}">'
            ),
            f'<h2 id="{title_id}">{escape(name)}</h2>',
            f"<p>{escape(FLOOR_TEXT[floor])} {plural(len(keys), 'company', 'companies')}.</p>",
            "<h3>Deals with each floor</h3>",
            '<ul class="bars">',
        ]
        for other, other_name in self.floors:
            wires = bars[other]
            with_whom = f"Within {other_name}" if other == floor else other_name
            pips = "".join(
                f'<span class="{"filing" if wire["from_filing"] else "listed"}"></span>'
                for wire in sorted(wires, key=lambda w: not w["from_filing"])
            )
            lines.append(
                f'<li><span class="head"><span>{escape(with_whom)}</span>'
                f'<span class="count">{len(wires)}</span></span>'
                f'<span class="pips" aria-hidden="true">{pips}</span></li>'
            )
        lines += [
            "</ul>",
            (
                '<p class="note"><span class="pip filing"></span> a deal in a filing '
                '<span class="pip listed"></span> a deal from a public list</p>'
            ),
            f"<h3>Its {plural(len(keys), 'company', 'companies')}</h3>",
            '<ul class="companies">',
        ]
        for key in keys:
            deals = len(self.deals_of[key])
            lines.append(
                f"<li>{self.company_link(key)}"
                f'<span class="count">{plural(deals, "deal")}</span></li>'
            )
        return [*lines, "</ul>", "</section>"]

    def company_panel(self, key: str) -> list[str]:
        floor = self.floor(key)
        title_id = f"{key}-title"
        lines = [
            (
                f'<section class="panel" id="{escape(key)}" tabindex="-1" '
                f'aria-labelledby="{escape(title_id)}">'
            ),
            f'<h2 id="{escape(title_id)}">{escape(self.names[key])}</h2>',
        ]
        if self.other_names[key]:
            also = ", ".join(escape(name) for name in self.other_names[key])
            lines.append(f'<p class="facts">Also named {also}.</p>')
        why = f" {escape(self.why[key])}" if key in self.why else ""
        lines.append(
            f'<p>On the floor <a href="#floor-{floor}">'
            f"{escape(self.floor_name(floor))}</a>.{why}</p>"
        )
        lines.append(f"<p>{self.seat_sentence(key)}</p>")
        if key.startswith("cik-"):
            cik = key.removeprefix("cik-")
            lines.append(
                f"<p>At the SEC: {link(SEC_COMPANY + cik, 'its filings, CIK ' + cik)}.</p>"
            )
        deals = self.deals_of[key]
        lines += [
            f"<h3>Its {plural(len(deals), 'deal')}</h3>",
            '<ul class="deal-list">',
        ]
        facts = {panel_id(fact): fact for fact in self.facts}
        for deal in deals:
            lines.append(self.deal_line(facts[deal]))
        return [*lines, "</ul>", "</section>"]

    def seat_sentence(self, key: str) -> str:
        """Where the company's seat is and where it comes from (spec 015, "What
        the page says about a seat")."""
        row = self.seat_row.get(key)
        if row is None:
            return (
                "Its seat is not known yet, so it stands under “No seat yet” beside "
                "its floor."
            )
        place = escape(seat_text(row))
        if row["by"] == "SEC":
            sentence = (
                f"Its seat: {place}, from the SEC's record of its business address."
            )
        else:
            sentence = f"Its seat: {place}, placed by Claude."
        if key not in self.seats:
            return (
                f"{sentence} None of the lists of places holds it, so it stands "
                "under “No seat yet” beside its floor."
            )
        if row["listed_as"]:
            sentence += f" On the map it stands at {escape(row['listed_as'])}."
        if row["why"]:
            sentence += f" {escape(row['why'])}"
        return sentence

    def deal_line(self, fact: dict) -> str:
        source = "filing" if fact["from_filing"] else "listed"
        where = "in a filing" if fact["from_filing"] else "from a public list"
        return (
            f'<li><a href="#{escape(panel_id(fact))}">'
            f'<span class="pip {source}"></span>'
            f'<span class="who">{escape(self.title(fact))}</span>'
            f'<span class="what">{escape(big_amount(fact))}, '
            f"{date(fact['day'])}, {where}</span></a></li>"
        )

    def deal_top(self, fact: dict, day_words: str) -> list[str]:
        """The heading, the amount and the facts of a deal, and its companies."""
        deal = panel_id(fact)
        facts = []
        if fact["kind"]:
            facts.append(f"Kind: {escape(fact['kind'])}.")
        if fact["status"]:
            final = "" if is_final(fact["status"]) else ", not final"
            facts.append(f"Status: {escape(fact['status'])}{final}.")
        facts.append(f"{day_words} {date(fact['day'])}.")
        companies = self.companies_of.get(deal, [])
        lines = [
            (
                f'<section class="panel" id="{escape(deal)}" tabindex="-1" '
                f'aria-labelledby="{escape(deal)}-title">'
            ),
            f'<h2 id="{escape(deal)}-title">{escape(self.title(fact))}</h2>',
            f'<p class="amount">{escape(big_amount(fact))}</p>',
            f'<p class="facts">{" ".join(facts)}</p>',
        ]
        if companies:
            links = ", ".join(self.company_link(key) for key in companies)
            lines.append(f"<p>Its companies: {links}.</p>")
        return lines

    def filing_deal_panel(self, fact: dict) -> list[str]:
        group = self.groups.get(fact["deal"], {"rows": []})
        rows = group["rows"]
        measured = self.measured
        lines = self.deal_top(fact, "First filed on")
        heading = "Its filing" if len(rows) == 1 else f"Its {len(rows)} filings"
        lines.append(f"<h3>{heading}</h3>")
        for row in rows:
            lines += [
                '<div class="filing-entry">',
                (
                    f"<p>{link(row['filing_address'], row['form'] + ' of ' + row['company'])}"
                    f", filed {date(row['day'])}.</p>"
                ),
                (
                    f"<p>Is it an AI deal? The model: {escape(row['label'])}. "
                    f"A person: {escape(row['person'])}.</p>"
                ),
                (
                    f'<p class="quote">'
                    f"{link(row['quote_address'], '“' + row['quote'] + '”')}</p>"
                ),
            ]
            if row["fields"] is None:
                lines.append('<p class="note">Its fields are not recorded yet.</p>')
            else:
                lines.append('<dl class="fields">')
                for line in row["fields"]:
                    agree = measured["fields"].get(line["name"])
                    right = (
                        f'<dd class="right">Right in {agree} of '
                        f"{measured['field_tests']} tests</dd>"
                        if agree is not None
                        else ""
                    )
                    quote = (
                        f'<dd class="quote">'
                        f"{link(line['quote_address'], '“' + line['quote'] + '”')}</dd>"
                        if line["quote"]
                        else ""
                    )
                    lines.append(
                        f"<div><dt>{escape(line['name'])}</dt>"
                        f"<dd>{escape(line['value'])}</dd>{quote}{right}</div>"
                    )
                lines.append("</dl>")
            lines.append("</div>")
        lines += [
            (
                f'<p class="note">The model gave the label of the reference to '
                f"{measured['label_agree']} of {measured['label_tests']} filings of a "
                f"measurement set. A field is right in a test when it has the value "
                f"of the reference. {link(METHOD, 'How it was measured')}.</p>"
            ),
            "</section>",
        ]
        return lines

    def listed_deal_panel(self, fact: dict) -> list[str]:
        deal = self.listed[fact["deal"]]
        about = LISTS[deal["list"]]
        lines = self.deal_top(fact, "Announced on")
        lines.append('<dl class="sides">')
        for column in ("provider", "buyer", "financiers"):
            if not deal[column]:
                continue
            keys = list(dict.fromkeys(self.keys_named(deal[column])))
            value = (
                ", ".join(self.company_link(key) for key in keys)
                if keys
                else escape(deal[column])
            )
            lines.append(f"<div><dt>{column.capitalize()}</dt><dd>{value}</dd></div>")
        lines += [
            "</dl>",
            (
                f"<p>From the list {link(about['page'], about['name'])}, kept by "
                f"{escape(about['keeper'])}, not from a filing. Only a sample of "
                f"{SAMPLE_SIZE} of the deals of the lists was checked against a "
                "filing.</p>"
            ),
            (
                f"<p>{link(EARLIER_PAGE + '#deal-' + deal['deal'], 'Its row on Earlier deals')}"
                f", with the status the list gives it: {escape(plain(deal['status']))}.</p>"
            ),
            "</section>",
        ]
        return lines

    def panels(self) -> list[str]:
        lines = ['<section class="panels" aria-label="What is selected">']
        for floor, name in self.floors:
            lines += self.floor_panel(floor, name)
        for pair, wires in flows_of(self.wires, self.floors).items():
            lines += self.flow_panel(pair, wires)
        for key in self.keys:
            lines += self.company_panel(key)
        for fact in self.facts:
            if fact["from_filing"]:
                lines += self.filing_deal_panel(fact)
            else:
                lines += self.listed_deal_panel(fact)
        # The stack in numbers stands last, so the style sheet can hide it
        # while the address names another panel
        lines += self.overview_panel()
        return [*lines, "</section>"]

    def tiles(self) -> list[str]:
        newest = newest_deals(self.filing_facts, TILES)
        lines = [
            '<section class="newest" aria-labelledby="newest-title">',
            '<h2 id="newest-title">Newest deals in filings</h2>',
            (
                f"<p>The {len(newest)} deals whose first filing is newest. A deal "
                "that is filed again is not new.</p>"
            ),
            '<ol class="tiles">',
        ]
        for fact in newest:
            deal = panel_id(fact)
            what = ", ".join(
                escape(part) for part in (fact["kind"], fact["status"]) if part
            )
            lines.append(
                f'<li class="tile is-{escape(deal)}"><a href="#{escape(deal)}">'
                f'<span class="day">{escape(fact["day"])}</span>'
                f'<span class="who">{escape(self.title(fact))}</span>'
                + (f'<span class="what">{what}</span>' if what else "")
                + f'<span class="amount">{escape(big_amount(fact))}</span></a></li>'
            )
        return [*lines, "</ol>", "</section>"]


def legend_line(kind: str, text: str) -> str:
    return (
        '<li><svg viewBox="0 0 40 10" aria-hidden="true">'
        f'<path class="{kind}" d="M2 5H38"/></svg>{escape(text)}</li>'
    )


def top_part() -> list[str]:
    return [
        '<header class="top">',
        f'<a class="brand" href="#overview">{escape(NAME)}</a>',
        '<nav aria-label="Pages">',
        link(ALL_FILINGS, "All filings"),
        link(METHOD, "Method"),
        link(EARLIER_PAGE, "Earlier deals"),
        "</nav>",
        "</header>",
    ]


def footer_part() -> list[str]:
    links = [
        link(RULE, "The rule of an AI deal"),
        link(NUMBERS, "The numbers"),
        link(REPOSITORY, "The code"),
        link(PRIVACY_PAGE, "Privacy"),
        link(LEGAL_PAGE, "Legal notice"),
    ]
    return [
        "<footer>",
        "<ul>",
        *(f"<li>{item}</li>" for item in links),
        "</ul>",
        "<p>The filings come from the SEC's EDGAR system. Nothing here is investment advice.</p>",
        "</footer>",
    ]


def explorer_page(
    store, facts: list[dict], groups: list[dict], measured: dict, run_time: str
) -> str:
    """The start screen.

    "facts" holds every deal, of filings and of lists, as page.map gives them.
    "groups" holds the rows of the table of every filing under their deals.
    "measured" holds how often the label and each shown field are right:
    label_agree of label_tests filings, and for each field by its name the
    tests of field_tests in which it was right.
    """
    explorer = Explorer(store, facts, groups, measured)
    filings = len(explorer.filing_facts)
    listed = len(explorer.listed_facts)
    body = [
        *top_part(),
        "<main>",
        '<div class="intro">',
        f"<h1>{escape(HEADING)}</h1>",
        (
            f"<p>{filings} deals from filings at the SEC since {date(PAGE_STARTS)}, "
            f"each with its quotes, and {listed} earlier deals from two public "
            f"lists. The filings were last read on {date(run_time)}.</p>"
        ),
        "</div>",
        '<div class="explorer">',
        '<div class="stack-box">',
        *explorer.stack(),
        "</div>",
        *explorer.panels(),
        "</div>",
        *explorer.tiles(),
        "</main>",
        *footer_part(),
        f'<script src="{SCRIPT}"></script>',
    ]
    style = phone_style()
    lines = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<meta http-equiv="Content-Security-Policy" content="{escape(policy(style), quote=False)}">',
        f"<title>{escape(NAME)}</title>",
        f"<style>{style}</style>",
        "</head>",
        "<body>",
        *body,
        "</body>",
        "</html>",
    ]
    return "\n".join(lines) + "\n"
