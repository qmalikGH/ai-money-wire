"""The details of the report: each floor, each company and each deal, written
as HTML that stays hidden until the report opens it.

They were first written for the start screen of spec 015, the explorer, whose
page was removed on 2026-12-14, when the report of page/dashboard.py became
the start page. The report shows them in a drawer.

Every value from the data goes through html.escape.
"""

import base64
import hashlib
from decimal import Decimal
from html import escape

from deals.companies import earlier_names
from deals.floors import floor_of
from earlier.files import LISTS, SAMPLE_SIZE
from earlier.report import plain
from page.frame import EARLIER_PAGE, FILINGS_PAGE, REPOSITORY, link
from page.map import company_names, is_final
from page.places import read_lists, seat_text
from page.stack import UNPLACED, floor_list, seat_points

# The sections of the page of all filings
ALL_FILINGS = f"{FILINGS_PAGE}#deals"
METHOD = f"{FILINGS_PAGE}#method"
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


def style_hash(style: str) -> str:
    """The hash with which the Content Security Policy allows the style block."""
    digest = hashlib.sha256(style.encode()).digest()
    return "sha256-" + base64.b64encode(digest).decode()


def policy(style: str) -> str:
    """The Content Security Policy of the page (spec 015, criterion 7, and
    spec 016).

    Scripts and pictures only from the site's own address, the one style
    block of the page, and no form or base address. For the map (spec 016),
    the page may start the helper of MapLibre from a file of the site, and
    read the parts of the map and the letters of its names from the site:
    from its own address and no other.
    """
    return "; ".join(
        [
            "default-src 'none'",
            "script-src 'self'",
            "worker-src 'self'",
            "connect-src 'self'",
            f"style-src '{style_hash(style)}'",
            "img-src 'self'",
            "base-uri 'none'",
            "form-action 'none'",
        ]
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


class Details:
    """The data of the details, read once, and the HTML of each detail."""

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

    def company_link(self, key: str) -> str:
        return f'<a href="#{escape(key)}">{escape(self.names[key])}</a>'

    def floor_name(self, floor: str) -> str:
        return dict(self.floors)[floor]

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
        lines.append(
            f"<p>{self.seat_sentence(key)} "
            f"{link(SEATS_RULE, 'Where a seat comes from')}.</p>"
        )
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
            return "Its seat is not known yet, so it is not on the map."
        place = escape(seat_text(row))
        if row["by"] == "SEC":
            sentence = (
                f"Its seat: {place}, from the SEC's record of its business address."
            )
        else:
            sentence = f"Its seat: {place}, placed by Claude."
        if key not in self.seats:
            return (
                f"{sentence} None of the lists of places holds it, so it is not on "
                "the map."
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
