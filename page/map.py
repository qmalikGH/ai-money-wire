"""The deals as the main page draws them: facts, the map, and its picture (spec 013).

The map shows companies as boxes and deals as arrows, from the company that
pays to the company that receives. Its rule is in "Decisions needed" of
specs/013-map-and-design.md:

- The companies are the 12 with the most stated dollars, counted over the
  deals in filings since the page starts and the earlier deals from the lists.
- Every deal between two of them is drawn. Several deals of the same two
  companies in the same direction make one arrow, with their sum and count.
- The colour says the kind of deal, a dashed line a deal that is not final,
  and an arrow whose deals all come from the lists is drawn lighter.

The picture is an SVG written into the page when it is built. It runs no
script and fetches nothing: lines, boxes, text and links only.

The facts of a deal in filings come from the newest of its filings whose
fields are stored. A field that the page does not show (spec 009) counts as
not given. The deals, the names and the earlier deals are tables of a store
(spec 014). An amount in another currency has its dollars too, at the rate of
the day on which its filing was filed (spec 025, deals/rates.py).
"""

import math
from decimal import Decimal
from html import escape

from deals.companies import earlier_names, shown_names
from deals.rates import in_dollars, stored_rates
from earlier.report import plain
from page.frame import EARLIER_PAGE

# How many companies the map shows
COMPANIES_SHOWN = 12

# The kinds of deal by colour: the kinds of the fields and of the lists, the
# kinds of the lists in plain words (earlier.report.plain)
KIND_GROUPS = {
    "money": {
        "equity",
        "debt",
        "compute equity",
        "project finance",
        "backstop guarantee",
    },
    "capacity": {"capacity", "cloud services", "capacity lease", "build contract"},
    "hardware": {"hardware", "chip purchase"},
}
# Any other kind: purchase, other, M&A, JV, or none given
OTHER = "other"
# For each group: the colour of its lines and of its amounts, and its name
COLOURS = {
    "money": ("#1D4ED8", "#1D4ED8", "Shares or loans"),
    "capacity": ("#B4480E", "#B4480E", "Computing, data centres, power"),
    "hardware": ("#475569", "#475569", "Chips and equipment"),
    OTHER: ("#9AA1AD", "#5B6270", "Anything else"),
}
# A deal is final with one of these statuses, in the fields or in a list
FINAL = {"definitive", "change to an earlier agreement", "binding", "confirmed"}
# A deal that a list marks with this status is not drawn
SUPERSEDED = "superseded"

# The size of the picture, its circle, and its boxes
WIDTH, HEIGHT = 820, 560
CENTRE_X, CENTRE_Y = WIDTH / 2, HEIGHT / 2
RADIUS_X, RADIUS_Y = 320, 225
BOX_HEIGHT = 40
# The width of a character of the names and amounts, estimated generously
CHARACTER = 7.6
# How far apart two opposite arrows between the same two companies are drawn
OFFSET = 6
# How much lighter an arrow is whose deals all come from the lists
LIST_OPACITY = "0.7"


def kind_group(kind: str) -> str:
    for group, kinds in KIND_GROUPS.items():
        if kind in kinds:
            return group
    return OTHER


def is_final(status: str) -> bool:
    return status in FINAL


# The facts of each deal


def deal_facts(fields: dict[str, dict], shown: tuple[str, ...], store) -> list[dict]:
    """The deals in filings, each with the facts of its newest filing with fields.

    "fields" holds the stored fields by accession number, "shown" the fields
    the page shows. In the order of the table deals.
    """
    filings: dict[str, list[dict]] = {}
    for row in store.rows("deal_filings"):
        filings.setdefault(row["deal"], []).append(row)
    rates = stored_rates(store)
    facts = []
    for deal in store.rows("deals"):
        rows = sorted(filings[deal["deal"]], key=lambda r: (r["day"], r["accession"]))
        with_fields = [row for row in rows if row["accession"] in fields]
        filing = with_fields[-1] if with_fields else rows[-1]
        stored = fields.get(filing["accession"], {})

        def value(field: str, of: str = "", stored=stored) -> str:
            """A stored value, or "" where the page does not show its field."""
            return stored.get(field, "") if (of or field) in shown else ""

        amount, unit = None, ""
        stated = value("amount_stated", "amount")
        if stated in ("exact", "up to") and value("amount"):
            amount, unit = Decimal(value("amount")), value("amount_unit", "amount")
        payer = receiver = None
        other = filing["other_party"] if "other_party" in shown else ""
        if other and value("who_pays") == "the filer":
            payer, receiver = filing["filer"], other
        elif other and value("who_pays") == "the other party":
            payer, receiver = other, filing["filer"]
        # A company that pays itself, such as a group and its own part, is no
        # flow between two companies
        if payer == receiver:
            payer = receiver = None
        facts.append(
            {
                "deal": deal["deal"],
                "companies": deal["companies"],
                "day": deal["first_day"],
                "last_day": deal["last_day"],
                "kind": value("kind"),
                "status": value("status"),
                "stated": stated if amount is not None else "",
                "amount": amount,
                "unit": unit,
                "usd": in_dollars(amount, unit, filing["day"], rates),
                "payer": payer,
                "receiver": receiver,
                "address": f"#deal-{deal['deal']}",
                "from_filing": True,
            }
        )
    return facts


def earlier_facts(store) -> list[dict]:
    """The earlier deals with who pays whom, without the deals marked superseded.

    The buyer pays the provider. A deal without a named buyer is paid by its
    first financier, to the provider or else to the buyer. Each side is the
    first company its value names. A deal with a side that names no company
    has no payer.
    """
    names = earlier_names(store.rows("earlier_names"))
    keys = {row["name"]: row["key"] for row in store.rows("companies")}

    def first_key(value: str) -> str | None:
        named = [keys[name] for name in names.get(value, []) if name in keys]
        return named[0] if named else None

    facts = []
    for deal in store.rows("earlier_deals"):
        if deal["status"] == SUPERSEDED:
            continue
        buyer, provider = first_key(deal["buyer"]), first_key(deal["provider"])
        payer, receiver = buyer, provider
        if buyer is None or provider is None:
            payer, receiver = first_key(deal["financiers"]), provider or buyer
        if payer is None or receiver is None or payer == receiver:
            payer = receiver = None
        amount = Decimal(deal["amount_usd"]) if deal["amount_usd"] else None
        facts.append(
            {
                "deal": deal["deal"],
                "day": deal["announced"],
                "kind": plain(deal["kind"]),
                "status": plain(deal["status"]),
                "stated": "exact" if amount is not None else "",
                "amount": amount,
                "unit": "USD" if amount is not None else "",
                "usd": amount,
                "payer": payer,
                "receiver": receiver,
                "address": f"{EARLIER_PAGE}#deal-{deal['deal']}",
                "from_filing": False,
            }
        )
    return facts


def usd(fact: dict) -> Decimal:
    """The amount of a deal in dollars, stated or converted, or 0 without one."""
    return fact["usd"] if fact["usd"] is not None else Decimal(0)


# The map


def largest_companies(flows: list[dict], count: int = COMPANIES_SHOWN) -> list[str]:
    """The keys of the companies with the most stated dollars in the flows.

    Ties go to the key that sorts first, so the choice never changes by chance.
    """
    totals: dict[str, Decimal] = {}
    for flow in flows:
        for key in (flow["payer"], flow["receiver"]):
            totals[key] = totals.get(key, Decimal(0)) + usd(flow)
    ranked = sorted(totals, key=lambda key: (-totals[key], key))
    return ranked[:count]


def arrows(flows: list[dict], companies: list[str]) -> list[dict]:
    """One arrow for each payer and receiver among the companies.

    An arrow takes its colour, its line and its link from its largest deal.
    Largest arrow first.
    """
    by_pair: dict[tuple[str, str], list[dict]] = {}
    for flow in flows:
        if flow["payer"] in companies and flow["receiver"] in companies:
            by_pair.setdefault((flow["payer"], flow["receiver"]), []).append(flow)
    result = []
    for (payer, receiver), deals in by_pair.items():
        largest = max(deals, key=lambda d: (usd(d), d["day"], d["deal"]))
        result.append(
            {
                "payer": payer,
                "receiver": receiver,
                "deals": sorted(deals, key=lambda d: (d["day"], d["deal"])),
                "usd": sum((usd(d) for d in deals), Decimal(0)),
                "largest": largest,
                "group": kind_group(largest["kind"]),
                "final": is_final(largest["status"]),
                "from_lists": not any(d["from_filing"] for d in deals),
            }
        )
    return sorted(result, key=lambda a: (-a["usd"], a["payer"], a["receiver"]))


def build_map(facts: list[dict]) -> dict:
    """The companies and arrows of the map, from the facts of all deals."""
    flows = [fact for fact in facts if fact["payer"] and fact["receiver"]]
    companies = largest_companies(flows)
    drawn = arrows(flows, companies)
    return {"flows": flows, "companies": companies, "arrows": drawn}


# Words and numbers


def short_dollars(amount: Decimal) -> str:
    """An amount in dollars for a label: $300B, $14.2B, $450M, $25K."""
    larger = ""
    for size, letter in ((10**9, "B"), (10**6, "M"), (10**3, "K")):
        if amount >= size:
            number = amount / size
            text = f"{number:.0f}" if number >= 100 else f"{number:.1f}"
            # Rounded up to a thousand, as $999.96M: written in the next unit
            if text == "1000" and larger:
                return f"$1{larger}"
            return f"${text.removesuffix('.0')}{letter}"
        larger = letter
    return f"${amount:,.0f}"


def in_words(amount: Decimal, places: int = 2) -> str:
    """A number as people say it: "13.4 trillion", "450.8 million", "50"."""
    for size, word in ((10**12, "trillion"), (10**9, "billion"), (10**6, "million")):
        if amount >= size:
            digits = f"{amount / size:,.{places}f}".rstrip("0").rstrip(".")
            return f"{digits} {word}"
    return f"{amount:,}"


def three_digits(amount: Decimal) -> Decimal:
    """An amount rounded to three digits: 149631 becomes 150000. A converted
    amount is no more exact than that."""
    return round(amount, 2 - amount.adjusted()) if amount else amount


def converted(amount: Decimal, unit: str, dollars: Decimal) -> str:
    """An amount in another currency with its dollars in front, such as
    "≈ $10 billion (13.4 trillion KRW)" (spec 025)."""
    rounded = three_digits(dollars)
    text = in_words(rounded) if rounded >= 10**6 else f"{rounded:,.0f}"
    return f"≈ ${text} ({in_words(amount)} {unit})"


def amount_words(fact: dict) -> str:
    """The amount of a deal as it stands, for example "up to 220,000,000 USD"."""
    if fact["amount"] is None:
        return "no amount stated"
    start = "up to " if fact["stated"] == "up to" else ""
    if fact["unit"] != "USD" and fact["usd"] is not None:
        return start + converted(fact["amount"], fact["unit"], fact["usd"])
    return f"{start}{fact['amount']:,} {fact['unit']}"


def arrow_label(arrow: dict) -> str:
    """The amount written on an arrow: its dollars, or one amount in another unit."""
    if arrow["usd"]:
        return short_dollars(arrow["usd"])
    others = [d for d in arrow["deals"] if d["amount"] is not None]
    if len(others) == 1:
        return f"{others[0]['amount']:,} {others[0]['unit']}"
    return ""


def arrow_title(arrow: dict, names: dict[str, str]) -> str:
    """What a visitor reads when the pointer rests on an arrow."""
    payer, receiver = names[arrow["payer"]], names[arrow["receiver"]]
    deals = arrow["deals"]
    if len(deals) == 1:
        deal = deals[0]
        details = [amount_words(deal), deal["day"], deal["kind"], deal["status"]]
        return f"{payer} pays {receiver}: " + ", ".join(d for d in details if d)
    days = f"{deals[0]['day']} to {deals[-1]['day']}"
    total = f"{arrow['usd']:,} USD" if arrow["usd"] else "no amount in dollars"
    return (
        f"{payer} pays {receiver}: {len(deals)} deals, {total} together, {days}. "
        f"The link leads to the largest, of {arrow['largest']['day']}"
    )


# The picture


def box_width(name: str) -> float:
    return max(96.0, CHARACTER * len(name) + 24)


def positions(companies: list[str]) -> dict[str, tuple[float, float]]:
    """The centre of each box: on a circle, the first at the top, then clockwise."""
    count = len(companies)
    places = {}
    for index, key in enumerate(companies):
        angle = -math.pi / 2 + 2 * math.pi * index / max(count, 1)
        x = CENTRE_X + RADIUS_X * math.cos(angle)
        y = CENTRE_Y + RADIUS_Y * math.sin(angle)
        places[key] = (round(x, 1), round(y, 1))
    return places


def edge(centre, direction, width: float, gap: float = 4) -> tuple[float, float]:
    """Where a line from the centre of a box in this direction leaves the box."""
    dx, dy = direction
    half_w, half_h = width / 2 + gap, BOX_HEIGHT / 2 + gap
    reach = min(
        half_w / abs(dx) if dx else math.inf, half_h / abs(dy) if dy else math.inf
    )
    return centre[0] + dx * reach, centre[1] + dy * reach


def overlaps(one: tuple, other: tuple) -> bool:
    """Whether two rectangles, each (left, top, right, bottom), overlap."""
    return not (
        one[2] <= other[0]
        or other[2] <= one[0]
        or one[3] <= other[1]
        or other[3] <= one[1]
    )


def number(value: float) -> str:
    return f"{value:.1f}".removesuffix(".0")


def arrow_lines(
    arrow: dict,
    places: dict,
    widths: dict[str, float],
    paired: bool,
    line_width: float,
    taken: list[tuple],
    names: dict[str, str],
) -> list[str]:
    """The SVG of one arrow: a link holding its title, line, head and amount."""
    (x1, y1), (x2, y2) = places[arrow["payer"]], places[arrow["receiver"]]
    length = math.hypot(x2 - x1, y2 - y1)
    dx, dy = (x2 - x1) / length, (y2 - y1) / length
    # Two arrows between the same two companies stand side by side
    shift = OFFSET + line_width / 2 if paired else 0
    nx, ny = -dy * shift, dx * shift
    start = edge((x1 + nx, y1 + ny), (dx, dy), widths[arrow["payer"]])
    tip = edge((x2 + nx, y2 + ny), (-dx, -dy), widths[arrow["receiver"]])
    head_length, head_half = 8 + 2 * line_width, 4 + line_width
    base = (tip[0] - dx * head_length, tip[1] - dy * head_length)
    end = (tip[0] - dx * head_length * 0.8, tip[1] - dy * head_length * 0.8)
    head = [
        tip,
        (base[0] - dy * head_half, base[1] + dx * head_half),
        (base[0] + dy * head_half, base[1] - dx * head_half),
    ]
    line_colour, text_colour, _ = COLOURS[arrow["group"]]
    dashes = "" if arrow["final"] else ' stroke-dasharray="7 5"'
    opacity = f' opacity="{LIST_OPACITY}"' if arrow["from_lists"] else ""
    title = arrow_title(arrow, names)
    lines = [
        f'<a href="{escape(arrow["largest"]["address"])}"{opacity}>',
        f"<title>{escape(title)}</title>",
        (
            f'<line x1="{number(start[0])}" y1="{number(start[1])}" '
            f'x2="{number(end[0])}" y2="{number(end[1])}" stroke="{line_colour}" '
            f'stroke-width="{number(line_width)}"{dashes}/>'
        ),
        (
            '<polygon points="'
            + " ".join(f"{number(x)},{number(y)}" for x, y in head)
            + f'" fill="{line_colour}"/>'
        ),
    ]
    label = arrow_label(arrow)
    if label:
        width, height = CHARACTER * len(label) + 8, 18
        # On a short arrow the amount stands beside the line, away from the
        # centre of the circle, and not on it
        free = math.hypot(tip[0] - start[0], tip[1] - start[1])
        aside = 0.0
        if free < width + 30:
            aside = height / 2 + line_width / 2 + 2
            middle = ((start[0] + tip[0]) / 2, (start[1] + tip[1]) / 2)
            outward = (middle[0] - CENTRE_X) * -dy + (middle[1] - CENTRE_Y) * dx
            aside = aside if outward >= 0 else -aside
        place = None
        for share in (0.5, 0.38, 0.62, 0.28, 0.72):
            x = start[0] + (tip[0] - start[0]) * share - dy * aside
            y = start[1] + (tip[1] - start[1]) * share + dx * aside
            box = (x - width / 2, y - height / 2, x + width / 2, y + height / 2)
            if not any(overlaps(box, other) for other in taken):
                place = (x, y, box)
                break
        if place is None:
            # No free place: the middle of the arrow, as the first try
            x = (start[0] + tip[0]) / 2 - dy * aside
            y = (start[1] + tip[1]) / 2 + dx * aside
            place = (
                x,
                y,
                (x - width / 2, y - height / 2, x + width / 2, y + height / 2),
            )
        taken.append(place[2])
        lines.append(
            f'<text x="{number(place[0])}" y="{number(place[1] + 4.5)}" '
            f'class="amount" fill="{text_colour}">{escape(label)}</text>'
        )
    lines.append("</a>")
    return lines


def map_svg(drawn: dict, names: dict[str, str]) -> list[str]:
    """The picture of the map, as lines of SVG."""
    companies = drawn["companies"]
    widths = {key: box_width(names[key]) for key in companies}
    # A wide box at the side of the circle moves in, so its name is not cut off
    places = {
        key: (min(max(x, widths[key] / 2 + 2), WIDTH - widths[key] / 2 - 2), y)
        for key, (x, y) in positions(companies).items()
    }
    # The boxes, so that no amount is written over a name
    taken = [
        (
            places[key][0] - widths[key] / 2,
            places[key][1] - BOX_HEIGHT / 2,
            places[key][0] + widths[key] / 2,
            places[key][1] + BOX_HEIGHT / 2,
        )
        for key in companies
    ]
    largest = max((arrow["usd"] for arrow in drawn["arrows"]), default=Decimal(0))
    pairs = {(arrow["payer"], arrow["receiver"]) for arrow in drawn["arrows"]}
    lines = [
        (
            f'<svg viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Map of '
            'the deals between the companies with the most stated dollars">'
        ),
    ]
    for arrow in drawn["arrows"]:
        share = float(arrow["usd"] / largest) if largest else 0.0
        line_width = 1.5 + 4.5 * math.sqrt(share)
        paired = (arrow["receiver"], arrow["payer"]) in pairs
        lines += arrow_lines(arrow, places, widths, paired, line_width, taken, names)
    for key in companies:
        x, y = places[key]
        width = widths[key]
        lines += [
            (
                f'<rect x="{number(x - width / 2)}" y="{number(y - BOX_HEIGHT / 2)}" '
                f'width="{number(width)}" height="{BOX_HEIGHT}" rx="8" class="company"/>'
            ),
            (
                f'<text x="{number(x)}" y="{number(y + 4.5)}" class="name">'
                f"{escape(names[key])}</text>"
            ),
        ]
    lines.append("</svg>")
    return lines


def company_names(store) -> dict[str, str]:
    """The name the page shows for each key of a company."""
    return shown_names(store.rows("companies"))
