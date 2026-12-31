"""The top of the main page: the question, the tiles, the map, the newest and
the largest deals, and the steps of an entry (spec 013).

Every number comes from the facts of the deals that page.map reads from the
files, and page.check counts each one again on its own.
"""

from decimal import Decimal
from html import escape

from earlier.files import PAGE_STARTS
from page.frame import EARLIER_PAGE, card, link
from page.map import (
    COLOURS,
    amount_words,
    is_final,
    kind_group,
    map_svg,
    short_dollars,
    usd,
)

QUESTION = "Who pays whom in the AI boom?"
LEAD = "AI deals in the filings of US companies, with the quote behind every row."
# How many deals the column "Newest deals" and the bars "Largest deals" show
NEWEST_SHOWN = 7
LARGEST_SHOWN = 8


def hero_part() -> list[str]:
    return [
        '<section class="hero">',
        f"<h1>{escape(QUESTION)}</h1>",
        f"<p>{escape(LEAD)}</p>",
        "</section>",
    ]


def tile(number: str, what: str, source: str) -> list[str]:
    return [
        '<div class="card tile">',
        f'<p class="number">{escape(number)}</p>',
        f'<p class="what">{escape(what)}</p>',
        f'<p class="source">{escape(source)}</p>',
        "</div>",
    ]


def tiles_part(facts: list[dict], rows: int, filings_read: int, keys: int) -> list[str]:
    """Four numbers: the deals, their dollars, the filings read, the companies."""
    with_dollars = [fact for fact in facts if fact["usd"] is not None]
    dollars = sum((usd(fact) for fact in facts), Decimal(0))
    return [
        '<section class="tiles" aria-label="The numbers of the page">',
        *tile(
            f"{len(facts):,}",
            f"Deals in filings since {PAGE_STARTS}",
            f'From {rows:,} filings labelled "yes" or "borderline".',
        ),
        *tile(
            short_dollars(dollars),
            "In dollars in these deals",
            f"{len(with_dollars)} of the {len(facts)} deals have an amount in "
            "dollars. Other currencies are converted.",
        ),
        *tile(
            f"{filings_read:,}",
            "Filings read",
            f"Every 8-K, 6-K and 10-Q filed with the SEC since {PAGE_STARTS}.",
        ),
        *tile(
            f"{keys:,}",
            "Companies with one name on this site",
            "In the filings and in the earlier deals.",
        ),
        "</section>",
    ]


def legend_part() -> list[str]:
    items = [
        f'<li><span class="swatch" style="border-color: {line}"></span>{escape(name)}</li>'
        for line, _, name in COLOURS.values()
    ]
    items += [
        '<li><span class="swatch solid"></span>Final</li>',
        '<li><span class="swatch dashed"></span>Not final</li>',
        '<li><span class="swatch lighter"></span>Only from the public lists</li>',
    ]
    return ['<ul class="legend">', *items, "</ul>"]


def map_note(drawn: dict) -> str:
    """The line under the map: what it shows, and where the deals in filings are."""
    deals = sum(len(arrow["deals"]) for arrow in drawn["arrows"])
    from_filings = sum(
        fact["from_filing"] for arrow in drawn["arrows"] for fact in arrow["deals"]
    )
    arrows = len(drawn["arrows"])
    text = (
        f"The map shows the {len(drawn['companies'])} companies with the most "
        "stated dollars, in the deals in filings and the earlier deals together, "
        f"and every deal between two of them: {deals} deals in {arrows} arrows. "
        "Several deals in the same direction share one arrow, which leads to "
        "the largest of them. "
    )
    if from_filings:
        text += f"{from_filings} of the {deals} deals come from filings."
    else:
        text += (
            "None of them comes from a filing yet: none of the deals in filings "
            f"since {PAGE_STARTS} is between two of these "
            f"{len(drawn['companies'])} companies. The table below lists them all."
        )
    return text


def map_part(drawn: dict, names: dict[str, str]) -> list[str]:
    lines = [
        "<h2>Who pays whom</h2>",
        (
            '<p class="note">Each arrow leads from the company that pays to the '
            "company that receives. Its colour says the kind of deal, and its "
            "width the dollars. Click an arrow to see its deal, or rest the "
            "pointer on it to read it.</p>"
        ),
        '<p class="note narrow">On a narrow screen, swipe the map sideways.</p>',
        '<div class="picture">',
        *map_svg(drawn, names),
        "</div>",
        *legend_part(),
        (
            f'<p class="note">{escape(map_note(drawn))} Deals from before '
            f"{escape(PAGE_STARTS)} are in {link(EARLIER_PAGE, 'Earlier deals')}.</p>"
        ),
    ]
    return card(lines, "map", "map")


def status_pill(status: str) -> str:
    if not status:
        return ""
    kind = "final" if is_final(status) else "open"
    return f'<span class="pill {kind}">{escape(status)}</span>'


def newest_deals(facts: list[dict], count: int = NEWEST_SHOWN) -> list[dict]:
    """The deals whose first filing is newest. Among those of one day, by deal."""
    ordered = sorted(facts, key=lambda fact: fact["deal"])
    ordered.sort(key=lambda fact: fact["day"], reverse=True)
    return ordered[:count]


def newest_part(facts: list[dict]) -> list[str]:
    lines = ["<h2>Newest deals</h2>", "<ol>"]
    for fact in newest_deals(facts):
        pieces = [escape(fact["kind"])] if fact["kind"] else []
        pieces.append(status_pill(fact["status"]))
        pieces.append(escape(amount_words(fact)))
        lines.append(
            f'<li><span class="day">First filed {escape(fact["day"])}</span>'
            f'<a class="what" href="{escape(fact["address"])}">'
            f"{escape(fact['companies'])}</a>"
            f'<span class="facts">{" · ".join(p for p in pieces if p)}</span></li>'
        )
    lines.append("</ol>")
    if not facts:
        lines.append("<p>No deal yet.</p>")
    return card(lines, "", "newest")


def largest_deals(facts: list[dict]) -> list[dict]:
    """The deals with the most dollars. Equal amounts by deal."""
    with_dollars = [fact for fact in facts if fact["usd"] is not None]
    ordered = sorted(with_dollars, key=lambda fact: fact["deal"])
    ordered.sort(key=usd, reverse=True)
    return ordered[:LARGEST_SHOWN]


def bar_width(amount: Decimal, largest: Decimal) -> str:
    """The length of a bar in per cent of the longest, at least 1."""
    return f"{max(Decimal(1), amount * 100 / largest):.1f}"


def largest_part(facts: list[dict]) -> list[str]:
    largest = largest_deals(facts)
    lines = [
        "<h2>Largest deals in filings</h2>",
        (
            f'<p class="note">The {len(largest)} deals in filings since '
            f"{escape(PAGE_STARTS)} with the most dollars. A filled bar "
            "is a final deal, an outlined bar one that is not. Its colour says "
            "the kind of deal, as on the map.</p>"
        ),
        '<div class="bars">',
    ]
    top = usd(largest[0]) if largest else Decimal(0)
    for fact in largest:
        classes = " ".join(
            [
                "bar",
                kind_group(fact["kind"]),
                *(["final"] if is_final(fact["status"]) else []),
            ]
        )
        start = "up to " if fact["stated"] == "up to" else ""
        about = "" if fact["unit"] == "USD" else "≈ "
        lines.append(
            '<div class="bar-row">'
            f'<a href="{escape(fact["address"])}">{escape(fact["companies"])}</a>'
            '<div class="bar-track"><span class="bar-space">'
            f'<span class="{classes}" style="width: {bar_width(usd(fact), top)}%" '
            f'title="{escape(amount_words(fact))}"></span></span>'
            f'<span class="bar-amount">{escape(start + about + short_dollars(usd(fact)))}</span>'
            "</div></div>"
        )
    lines.append("</div>")
    if not largest:
        lines.append("<p>No deal in filings states an amount in dollars yet.</p>")
    return card(lines, "largest")


def steps_part(numbers: dict) -> list[str]:
    """The four steps of an entry, each with the numbers the page shows now.

    "fields_model" is the name of the model that records the fields, or "".
    """
    steps = [
        (
            "Read",
            (
                "Every filing day, the 8-Ks, 6-Ks and 10-Qs of the day are read "
                f"from the SEC's EDGAR system: {numbers['filings']:,} filings so far."
            ),
        ),
        (
            "Label",
            (
                f"A language model, {numbers['model']}, labels each filing under a "
                "written rule, with a quote that a program finds word for word in "
                f"the filing: {numbers['rows']:,} filings are labelled “yes” or "
                "“borderline”."
            ),
        ),
        (
            "Record",
            (
                f"For each of them {numbers['fields_model'] or 'a model'} "
                "records five fields, each with a quote of its own: the other "
                "party, who pays, the kind of deal, the amount and the status."
            ),
        ),
        (
            "Join",
            (
                "Filings that report the same deal are joined, and each company "
                f"gets one name: {numbers['deals']:,} deals."
            ),
        ),
    ]
    items = [
        f"<li><strong>{escape(name)}</strong>{escape(text)}</li>"
        for name, text in steps
    ]
    measured = (
        f"On a measurement set the model gave the reference label to "
        f"{numbers['agree']} of {numbers['measured']} filings. A person who "
        f"labelled {numbers['person_rows']} rows by hand gave the model's label "
        f"to {numbers['person_same']} of them after a second look. Both are "
        "explained below."
    )
    return [
        "<h2>How an entry gets here</h2>",
        '<ol class="steps">',
        *items,
        "</ol>",
        f'<p class="callout">{escape(measured)}</p>',
    ]
