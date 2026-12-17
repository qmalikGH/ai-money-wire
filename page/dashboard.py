"""The report: who pays whom in the AI boom, on five pages that filter each other.

page.build writes it into page/site/report.html. It was the start page until
spec 018. Q asked for it on 2026-12-14, after the previews of a globe and of a first dashboard: a report
like one of Power BI, with pages instead of one long page, a flat map instead
of a globe, and an answer to the question which company receives the most
money. He set spec 015 aside for the design on the same day; the rules that
stay are in docs/design.md, "Rules that stay".

The page holds its data as one block of JSON and the detail of every deal,
company and floor as HTML, hidden until it is opened. The script
page/site/dashboard.js counts the deals of what is selected and draws the
pages from them. It sends nothing and stores nothing in the browser: a
Content Security Policy in the page tells the browser so.

The sums of money count a deal only when it is final, names who pays whom and
states an amount in dollars (counts_in_sums). A list holds rows such as
"Various compute providers and Anthropic" beside the single deals of
Anthropic, so a sum over every row would count money twice; such a row names
no payer and does not count.

The map, the first page since spec 016, is drawn by MapLibre GL JS from a
basemap of OpenStreetMap that the site serves itself (page/mapstyle.py,
docs/map.md): the browser reads its parts and the letters of its names from
the site's own address and no other. Where the browser cannot draw it, the
script draws the flat map of dots of package 015 instead, from
page/geo/land.json in the Equal Earth projection. Every value from the data
goes through html.escape or into the JSON block, in which "<" is written as
\\u003c.
"""

import json
import math
from decimal import Decimal
from functools import cache
from html import escape

from earlier.files import LISTS, PAGE_STARTS, SAMPLE_SIZE
from page.details import (
    ALL_FILINGS,
    FLOOR_TEXT,
    METHOD,
    Details,
    big_amount,
    panel_id,
    policy,
)
from page.frame import (
    EARLIER_PAGE,
    LEGAL_PAGE,
    NAME,
    NUMBERS,
    PRIVACY_PAGE,
    REPOSITORY,
    RULE,
    link,
)
from page.map import FINAL, is_final, kind_group
from page.mapstyle import ATTRIBUTION, COPYRIGHT, MEDIUM, PROTOMAPS, map_style
from page.places import LAND, city_of, country_of
from page.stack import unwrapped

SCRIPT = "dashboard.js"
DATA_ID = "dashboard-data"
HEADING = "Who pays whom in the AI boom"
# The files of MapLibre and of pmtiles that the page runs before its own
# script, and the helper MapLibre starts (spec 016, page/vendor.csv)
VENDOR_SCRIPTS = ["vendor/maplibre-gl-csp.js", "vendor/pmtiles.js"]
WORKER = "vendor/maplibre-gl-csp-worker.js"

# The pages of the report, in the order of their tabs. The map comes first
# (spec 016)
PAGES = [
    ("map", "Map"),
    ("money", "Money"),
    ("stack", "Stack"),
    ("deals", "Deals"),
    ("about", "About the data"),
]

# The four kinds of deal of page.map, in the order in which a bar stacks them.
# Their colours stand in STYLE (--capacity and the others); they passed the
# colour checks of the dataviz method on the card surface #1D1C19: lightness,
# colour, colour blindness and contrast
KINDS = {
    "capacity": "Computing, data centres, power",
    "money": "Shares and loans",
    "hardware": "Chips and equipment",
    "other": "Anything else",
}

# The map: Equal Earth, cut to the land north of 56 degrees south
MAP_WIDTH = 1000
NORTH, SOUTH = 84.0, -56.0
# The distance between two dots of land, in units of the map
DOT_STEP = 4.4
# Views of the map that a button brings back: west, south, east, north
VIEWS = {
    "world": (-140.0, -46.0, 160.0, 72.0),
    "americas": (-128.0, 14.0, -60.0, 56.0),
    "europe": (-14.0, 34.0, 42.0, 62.0),
    "asia": (60.0, -40.0, 155.0, 46.0),
}
VIEW_NAMES = {
    "world": "World",
    "americas": "North America",
    "europe": "Europe",
    "asia": "Asia and Oceania",
}


# What counts in the sums of money


def counts_in_sums(fact: dict) -> bool:
    """A deal counts in the sums when it is final, names who pays whom, and
    states an amount in dollars. An amount "up to" counts in full."""
    return (
        is_final(fact["status"])
        and fact["payer"] is not None
        and fact["receiver"] is not None
        and fact["amount"] is not None
        and fact["unit"] == "USD"
    )


def company_sums(facts: list[dict]) -> dict[str, dict[str, Decimal]]:
    """For each company: the dollars it receives and the dollars it pays, in
    the deals that count in the sums."""
    sums: dict[str, dict[str, Decimal]] = {}
    for fact in facts:
        if not counts_in_sums(fact):
            continue
        for key, side in ((fact["receiver"], "receives"), (fact["payer"], "pays")):
            entry = sums.setdefault(key, {"receives": Decimal(0), "pays": Decimal(0)})
            entry[side] += fact["amount"]
    return sums


# The map


A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
ROOT_3 = math.sqrt(3)


def equal_earth(lat: float, lon: float) -> tuple[float, float]:
    """A point in the Equal Earth projection, as x and y of a sphere of radius 1."""
    theta = math.asin(ROOT_3 / 2 * math.sin(math.radians(lat)))
    t2 = theta * theta
    t6 = t2 * t2 * t2
    x = (
        2
        * ROOT_3
        * math.radians(lon)
        * math.cos(theta)
        / (3 * (9 * A4 * t6 * t2 + 7 * A3 * t6 + 3 * A2 * t2 + A1))
    )
    y = theta * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
    return x, y


SCALE = MAP_WIDTH / (2 * equal_earth(0, 180)[0])
TOP = equal_earth(NORTH, 0)[1]
MAP_HEIGHT = round(SCALE * (TOP - equal_earth(SOUTH, 0)[1]), 1)


def map_point(lat: float, lon: float) -> tuple[float, float]:
    """A point on the map, in units from its top left corner."""
    x, y = equal_earth(lat, lon)
    return round(MAP_WIDTH / 2 + SCALE * x, 1), round(SCALE * (TOP - y), 1)


def lon_at(x: float, lat: float) -> float:
    """The longitude of the point of the map at x on the line of latitude lat."""
    theta = math.asin(ROOT_3 / 2 * math.sin(math.radians(lat)))
    t2 = theta * theta
    t6 = t2 * t2 * t2
    unit = (x - MAP_WIDTH / 2) / SCALE
    factor = 3 * (9 * A4 * t6 * t2 + 7 * A3 * t6 + 3 * A2 * t2 + A1)
    return math.degrees(unit * factor / (2 * ROOT_3 * math.cos(theta)))


def lat_at(y: float) -> float:
    """The latitude of the line of the map at y, found by Newton's method."""
    target = TOP - y / SCALE
    theta = target / A1
    for _ in range(12):
        t2 = theta * theta
        t6 = t2 * t2 * t2
        value = theta * (A1 + A2 * t2 + t6 * (A3 + A4 * t2)) - target
        slope = A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)
        theta -= value / slope
    return math.degrees(math.asin(math.sin(theta) * 2 / ROOT_3))


def crossings(ring: list[tuple[float, float]], lat: float) -> list[float]:
    """The longitudes at which the edges of a ring cross a line of latitude."""
    found = []
    for (lon1, lat1), (lon2, lat2) in zip(ring, ring[1:] + ring[:1]):
        if (lat1 <= lat < lat2) or (lat2 <= lat < lat1):
            found.append(lon1 + (lat - lat1) / (lat2 - lat1) * (lon2 - lon1))
    return sorted(found)


@cache
def land_dots() -> str:
    """The land as dots on rows of the map, every other row shifted by half a
    step, as one SVG path of points. A ring that runs across the line of 180
    degrees is tested from both sides of the map."""
    rings = [unwrapped(ring) for ring in json.loads(LAND.read_text(encoding="utf-8"))]
    parts = []
    row = 0
    y = DOT_STEP / 2
    while y < MAP_HEIGHT:
        lat = lat_at(y)
        spans = []
        for ring in rings:
            found = crossings(ring, lat)
            for start, end in zip(found[::2], found[1::2]):
                for shift in (0, 360, -360):
                    spans.append((start + shift, end + shift))
        x = DOT_STEP / 2 + (DOT_STEP / 2 if row % 2 else 0)
        while x < MAP_WIDTH:
            lon = lon_at(x, lat)
            # A point inside an odd number of spans is land: a lake is a ring
            # inside the ring of its land
            if -180 <= lon <= 180 and sum(a <= lon < b for a, b in spans) % 2:
                parts.append(f"M{x:.1f} {y:.1f}h0")
            x += DOT_STEP
        y += DOT_STEP * math.sqrt(3) / 2
        row += 1
    return "".join(parts)


@cache
def land_shapes() -> str:
    """The land as filled shapes, one SVG path, under the dots: close up, the
    dots stand far apart and the shapes keep the coasts readable. A ring that
    runs across the line of 180 degrees is drawn on both sides of the map."""
    parts = []
    for ring in json.loads(LAND.read_text(encoding="utf-8")):
        points = unwrapped(ring)
        lons = [lon for lon, _ in points]
        shifts = [0.0]
        if max(lons) > 180:
            shifts.append(-360.0)
        if min(lons) < -180:
            shifts.append(360.0)
        for shift in shifts:
            corners = [map_point(lat, lon + shift) for lon, lat in points]
            parts.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in corners) + "Z")
    return "".join(parts)


def view_box(west: float, south: float, east: float, north: float) -> list[float]:
    """The part of the map that lies between two lines of longitude and two of
    latitude, as x, y, width and height."""
    points = [
        map_point(lat, lon)
        for lat in (south, (south + north) / 2, north)
        for lon in (west, east)
    ]
    xs = [x for x, _ in points]
    ys = [y for _, y in points]
    return [min(xs), min(ys), round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1)]


# The page


def report_data(report: Details, read: dict) -> dict:
    """The data the script draws the report from."""
    companies = []
    for key in report.keys:
        seat = report.seat_row.get(key)
        point = report.seats.get(key)
        x, y = map_point(point["lat"], point["lon"]) if point else (None, None)
        companies.append(
            {
                "key": key,
                "name": report.names[key],
                "floor": report.floor(key),
                "lon": round(point["lon"], 4) if point else None,
                "lat": round(point["lat"], 4) if point else None,
                "x": x,
                "y": y,
                "city": city_of(seat) if seat else "",
                "country": country_of(seat) if seat else "",
            }
        )
    deals = []
    for fact in report.facts:
        deals.append(
            {
                "id": panel_id(fact),
                "title": report.title(fact),
                "day": fact["day"],
                "filing": fact["from_filing"],
                "kind": fact["kind"] or "not stated",
                "group": kind_group(fact["kind"]),
                "status": fact["status"] or "not stated",
                "final": is_final(fact["status"]),
                "upto": fact["stated"] == "up to",
                "usd": float(fact["amount"])
                if fact["amount"] is not None and fact["unit"] == "USD"
                else None,
                "amount": big_amount(fact),
                "payer": fact["payer"],
                "receiver": fact["receiver"],
                "sum": counts_in_sums(fact),
                "companies": report.companies_of.get(panel_id(fact), []),
            }
        )
    return {
        "floors": [
            {"id": floor, "name": name, "text": FLOOR_TEXT[floor]}
            for floor, name in report.floors
        ],
        "kinds": [{"id": kind, "name": name} for kind, name in KINDS.items()],
        "companies": companies,
        "deals": deals,
        "map": {
            "width": MAP_WIDTH,
            "height": MAP_HEIGHT,
            "views": [
                {
                    "id": view,
                    "name": VIEW_NAMES[view],
                    "box": view_box(*box),
                    "bounds": [[box[0], box[1]], [box[2], box[3]]],
                }
                for view, box in VIEWS.items()
            ],
            "style": map_style(),
            "worker": WORKER,
            "font": MEDIUM,
        },
        "read": read,
    }


def json_block(data: dict) -> str:
    """The data as JSON that no "<" in a value can end early."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c")


def top_part(run_time: str) -> list[str]:
    day, _, clock = run_time.partition(" ")
    return [
        '<header class="top">',
        # Spec 019: the name leads back to the start page
        f'<a class="brand" href="index.html">{escape(NAME)}</a>',
        f'<span class="status">Filings last read {escape(day)}, {escape(clock)}</span>',
        '<nav aria-label="Other pages">',
        link(ALL_FILINGS, "All filings"),
        link(METHOD, "Method"),
        link(EARLIER_PAGE, "Earlier deals"),
        "</nav>",
        "</header>",
    ]


def filter_part() -> list[str]:
    """The row of filters. The script writes its parts."""
    return [
        '<div class="filters" id="filters" aria-label="Filters">',
        '<span class="seg" role="group" aria-label="Source" id="source"></span>',
        '<span class="chips" role="group" aria-label="Floor of the AI stack" id="floor-chips"></span>',
        '<span class="picked" id="picked"></span>',
        "</div>",
    ]


def card(name: str, title: str, sub: str, body: str, size: str) -> list[str]:
    """A card of a page: its title, a line under it and the part the script fills."""
    return [
        f'<section class="card {size}" aria-labelledby="{name}-title">',
        '<div class="card-head">',
        f'<h2 id="{name}-title">{escape(title)}</h2>',
        f'<span class="switch" id="{name}-switch"></span>',
        "</div>",
        f'<p class="sub" id="{name}-sub">{sub}</p>',
        body,
        "</section>",
    ]


def kind_key() -> str:
    items = "".join(
        f'<span><i class="k-{kind}"></i>{escape(name)}</span>'
        for kind, name in KINDS.items()
    )
    return f'<div class="key">{items}<span><i class="k-open"></i>not final, not counted</span></div>'


SOURCE_KEY = (
    '<div class="key"><span><i class="s-filing"></i>read from an SEC filing</span>'
    '<span><i class="s-listed"></i>copied from a public list</span></div>'
)


def money_page() -> list[str]:
    return [
        '<div class="kpis" id="kpis"></div>',
        '<div class="row money-row">',
        *card(
            "ranking",
            "Who receives the most money",
            "Stated dollars of final deals that name who pays whom.",
            '<div class="bars ranking" id="ranking"></div>' + kind_key(),
            "c5",
        ),
        *card(
            "flows",
            "From whom to whom",
            "The largest payers on the left, the largest receivers on the right. "
            "A band is as wide as the dollars of its deals.",
            '<div class="sankey" id="sankey"></div>' + kind_key(),
            "c7",
        ),
        "</div>",
    ]


def map_page() -> list[str]:
    defs = "".join(
        f'<marker id="arrow-{name}" viewBox="0 0 10 10" refX="8" refY="5" '
        'markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" orient="auto">'
        f'<path class="arrow-{name}" d="M0 0L10 5L0 10z"/></marker>'
        for name in ("filing", "listed")
    )
    # The sources of the map, as OpenStreetMap asks: shown on the map, with a
    # link to its page of copyright (spec 016)
    credit = (
        f'<p class="map-credit" id="map-credit">{link(COPYRIGHT, ATTRIBUTION)} · '
        f"{link(PROTOMAPS, 'Protomaps')}</p>"
    )
    return [
        '<div class="row map-row">',
        '<section class="card c9 map-card" aria-labelledby="map-title">',
        '<div class="card-head">',
        '<h2 id="map-title">Where the companies sit</h2>',
        '<span class="switch" id="map-views"></span>',
        "</div>",
        '<p class="sub" id="map-sub"></p>',
        '<div class="map-box" id="map-box">',
        '<div class="map-gl" id="map-gl"></div>',
        (
            f'<svg class="map-land" id="map-land" viewBox="0 0 {MAP_WIDTH} {MAP_HEIGHT}" '
            'preserveAspectRatio="none" aria-hidden="true">'
            f'<path class="shapes" d="{land_shapes()}"/>'
            f'<path class="land" d="{land_dots()}"/></svg>'
        ),
        f'<svg class="map-lines" id="map-lines" aria-hidden="true"><defs>{defs}</defs><g id="lines"></g></svg>',
        '<div class="map-marks" id="map-marks"></div>',
        credit,
        "</div>",
        SOURCE_KEY,
        "</section>",
        *card(
            "places",
            "Cities",
            "",
            '<div class="places" id="places"></div>',
            "c3",
        ),
        "</div>",
    ]


def stack_page() -> list[str]:
    return [
        '<div class="row stack-row">',
        *card(
            "matrix",
            "Who pays whom, floor by floor",
            "",
            '<div class="matrix" id="matrix"></div>'
            '<p class="foot">A row pays, a column receives. A brighter cell means more.</p>',
            "c7",
        ),
        *card(
            "floors",
            "The seven floors of the AI stack",
            "Every company stands on one floor, by what it mainly does. Select one "
            "to see only its deals.",
            '<div class="floor-list" id="floor-list"></div>',
            "c5",
        ),
        "</div>",
    ]


def deals_page() -> list[str]:
    return [
        '<div class="row deals-top">',
        *card(
            "months",
            "Deals by month",
            "By the day of the first filing or, for a list, of the announcement.",
            '<div class="months" id="months"></div>' + SOURCE_KEY,
            "c7",
        ),
        *card(
            "kinds",
            "What kind, how firm",
            "",
            '<div class="bars" id="kinds"></div><div class="bars" id="statuses"></div>'
            + SOURCE_KEY,
            "c5",
        ),
        "</div>",
        '<div class="row deals-bottom">',
        *card(
            "table",
            "The deals",
            "",
            '<div class="table-wrap" id="table-wrap"><table><thead><tr>'
            '<th class="sort" data-sort="day" scope="col">Day</th>'
            '<th class="sort" data-sort="title" scope="col">Deal</th>'
            '<th scope="col">Kind</th><th class="st" scope="col">Status</th>'
            '<th class="sort num" data-sort="usd" scope="col">Amount</th>'
            '<th scope="col">Source</th></tr></thead><tbody id="rows"></tbody></table></div>',
            "c12",
        ),
        "</div>",
    ]


def about_page(read: dict, listed: int) -> list[str]:
    forms = read["forms"]
    labels = read["labels"]
    ledger, tracker = LISTS["ledger"], LISTS["tracker"]
    words = [
        (
            "Deal",
            (
                "An agreement between companies about money for AI: a purchase, the "
                "rent of computing or of a data centre, a share in a company, or a "
                "loan. One deal can stand in several filings; it is counted once."
            ),
        ),
        (
            "SEC filing",
            (
                "A report that a listed company must send to the US Securities and "
                f"Exchange Commission. Since {PAGE_STARTS} a program reads every 8-K, "
                "6-K and 10-Q of each filing day, and a language model picks out the "
                "AI deals. Every deal from a filing shows a quote that a program found "
                "word for word in the filing, and links to it."
            ),
        ),
        (
            "Public list",
            (
                f"Two lists that others keep: {link(ledger['page'], ledger['name'])} by "
                f"{escape(ledger['keeper'])} and {link(tracker['page'], tracker['name'])} "
                f"by {escape(tracker['keeper'])}. They hold the deals from before "
                f"{PAGE_STARTS}. They are copied as they are; only a sample of "
                f"{SAMPLE_SIZE} was checked against a filing."
            ),
        ),
        (
            "Final",
            "A deal whose status is "
            + ", ".join(sorted(FINAL))
            + ". A deal that is planned, not binding or unclear is shown, but not "
            "counted in the sums.",
        ),
        (
            "The sums",
            (
                "Only final deals count that name who pays whom and state an amount in "
                "dollars. An amount “up to” counts in full. A row of a list that names "
                "no payer, such as “Various compute providers and Anthropic”, does not "
                "count, because it holds single deals that stand beside it."
            ),
        ),
    ]
    steps = [
        (
            f"{read['filings']:,}",
            "SEC filings read",
            (
                f"{forms['8-K']:,} 8-Ks, {forms['6-K']:,} 6-Ks and {forms['10-Q']:,} "
                f"10-Qs of {read['days']} filing days since {PAGE_STARTS}"
            ),
        ),
        (
            f"{labels.get('yes', 0) + labels.get('borderline', 0)}",
            "labelled as an AI deal",
            (
                f"{labels.get('yes', 0)} “yes” and {labels.get('borderline', 0)} "
                f"“borderline” under the written rule; {labels.get('no', 0):,} “no”"
            ),
        ),
        (
            f"{read['rows']}",
            "shown with a quote",
            "a program found the quote word for word, and it names no person",
        ),
        (
            f"{read['deals']}",
            "deals from SEC filings",
            "filings that report the same deal are joined",
        ),
        (
            f"{listed}",
            "deals from public lists",
            f"before {PAGE_STARTS}, each linked to its list",
        ),
    ]
    lines = [
        '<div class="row about-row">',
        '<section class="card c6" aria-labelledby="words-title">',
        '<h2 id="words-title">What the words mean</h2>',
        '<dl class="words">',
    ]
    for word, text in words:
        lines.append(f"<div><dt>{escape(word)}</dt><dd>{text}</dd></div>")
    lines += [
        "</dl>",
        "</section>",
        '<section class="card c6" aria-labelledby="steps-title">',
        '<h2 id="steps-title">From filing to deal</h2>',
        '<p class="sub">These numbers do not change with the filters.</p>',
        '<ol class="steps">',
    ]
    for number, what, note in steps:
        lines.append(
            f'<li><span class="val">{escape(number)}</span>'
            f'<span class="lab">{escape(what)}</span>'
            f'<span class="note">{escape(note)}</span></li>'
        )
    lines += [
        "</ol>",
        '<h2 class="after">What the numbers are not</h2>',
        '<ul class="nots">',
        (
            "<li>Not every AI deal: only what listed companies report to the SEC, "
            "and what the two lists hold.</li>"
        ),
        "<li>Not money paid: an amount agreed, often over many years.</li>",
        (
            "<li>Not a judgement: the report shows what the filings and the lists "
            f"say. {link(RULE, 'The rule of an AI deal')} is public.</li>"
        ),
        "</ul>",
        "</section>",
        "</div>",
    ]
    return lines


def bottom_part() -> list[str]:
    """The tabs of the pages, and the links of the footer beside them."""
    tabs = "".join(f'<a href="#{page}">{escape(name)}</a>' for page, name in PAGES)
    links = [
        link(RULE, "The rule of an AI deal"),
        link(NUMBERS, "The numbers"),
        link(REPOSITORY, "The code"),
        link(PRIVACY_PAGE, "Privacy"),
        link(LEGAL_PAGE, "Legal notice"),
    ]
    return [
        '<div class="bottom">',
        f'<nav class="tabs" id="tabs" aria-label="Pages of the report">{tabs}</nav>',
        "<footer>",
        f'<span class="links">{" ".join(links)}</span>',
        (
            "<span>The filings come from the SEC's EDGAR system. Nothing here is "
            "investment advice.</span>"
        ),
        "</footer>",
        "</div>",
    ]


def details_part(report: Details) -> list[str]:
    """The detail of every floor, company and deal, hidden until it is opened."""
    lines = ['<div class="details" id="details">']
    for floor, name in report.floors:
        lines += report.floor_panel(floor, name)
    for key in report.keys:
        lines += report.company_panel(key)
    for fact in report.facts:
        if fact["from_filing"]:
            lines += report.filing_deal_panel(fact)
        else:
            lines += report.listed_deal_panel(fact)
    return [*lines, "</div>"]


def dashboard_page(
    store, facts: list[dict], groups: list[dict], measured: dict, read: dict
) -> str:
    """The report.

    "facts" holds every deal, of filings and of lists, as page.map gives them.
    "groups" holds the rows of the table of every filing under their deals.
    "measured" holds how often the label and each field are right, as the
    detail of a deal says it (page/details.py). "read" holds the counts of what was read: the filings by
    form and by label, the rows shown, the deals of filings, the filing days
    and the time of the last run.
    """
    report = Details(store, facts, groups, measured)
    pages = {
        "money": money_page(),
        "map": map_page(),
        "stack": stack_page(),
        "deals": deals_page(),
        "about": about_page(read, len(report.listed_facts)),
    }
    body = [*top_part(read["run_time"]), *filter_part(), "<main>"]
    for page, name in PAGES:
        body += [
            f'<section class="page" id="{page}" aria-label="{escape(name)}">',
            *pages[page],
            "</section>",
        ]
    body += [
        "</main>",
        *bottom_part(),
        (
            '<aside class="drawer" id="drawer" tabindex="-1" aria-label="Details">'
            '<div id="detail"></div></aside>'
        ),
        '<div class="shade" id="shade"></div>',
        '<div class="tip" id="tip" role="status"></div>',
        *details_part(report),
        f'<script type="application/json" id="{DATA_ID}">{json_block(report_data(report, read))}</script>',
        *(f'<script src="{vendor}"></script>' for vendor in VENDOR_SCRIPTS),
        f'<script src="{SCRIPT}"></script>',
    ]
    lines = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<meta http-equiv="Content-Security-Policy" content="{escape(policy(STYLE), quote=False)}">',
        f"<title>{escape(NAME)}: {escape(HEADING)}</title>",
        f"<style>{STYLE}</style>",
        "</head>",
        "<body>",
        *body,
        "</body>",
        "</html>",
    ]
    return "\n".join(lines) + "\n"


# The look of the report: the colours of look B "Graphite", the fonts of the
# device, and the four colours of the kinds of deal
STYLE = """
:root {
  --ground: #151412; --raised: #1D1C19; --hover: #24221E; --line: rgba(238, 234, 225, 0.08);
  --text: #EEEAE1; --muted: #A29C8F; --quote: #B9B3A6; --dim: #4A463F; --land: #3A3731;
  --listed: #8A8478; --accent: #F2A83E; --fill: #D08A2C; --open: rgba(238, 234, 225, 0.16);
  --wire: #CFC9BC; --faded: #6F6A60;
  --capacity: #338CED; --money: #00A888; --hardware: #9887EF; --other: #E24D8B;
  --serif: ui-serif, "New York", Charter, "Bitstream Charter", "Iowan Old Style", "Source Serif Pro", Georgia, serif;
  --sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
  --mono: ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
}
* { box-sizing: border-box; }
html { background: var(--ground); color-scheme: dark; }
body { margin: 0; background: var(--ground); color: var(--text); font: 14px/1.45 var(--sans); -webkit-font-smoothing: antialiased; }
a { color: inherit; text-underline-offset: 3px; text-decoration-color: var(--dim); }
a:hover { text-decoration-color: var(--accent); }
button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; text-align: inherit; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 4px; }
h2 { font: 600 13.5px/1.3 var(--sans); margin: 0; letter-spacing: 0.01em; }

/* The top: name, last run, other pages */
.top { display: flex; align-items: baseline; gap: 10px 26px; padding: 14px 24px 4px; flex-wrap: wrap; }
.brand { font: 21px/1.2 var(--serif); text-decoration: none; }
.status { color: var(--muted); font-size: 13px; display: inline-flex; align-items: center; gap: 8px; }
.status::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--accent); }
.top nav { margin-left: auto; display: flex; gap: 22px; }
.top nav a { color: var(--muted); text-decoration: none; }
.top nav a:hover { color: var(--text); }

/* The filters, for every page */
.filters { display: flex; align-items: center; gap: 8px 12px; flex-wrap: wrap; padding: 8px 24px 10px; }
.seg { display: inline-flex; background: var(--raised); border: 1px solid var(--line); border-radius: 999px; padding: 3px; }
.seg button { padding: 4px 12px; border-radius: 999px; color: var(--muted); white-space: nowrap; }
.seg button:hover { color: var(--text); }
.seg button[aria-pressed="true"] { background: var(--text); color: var(--ground); }
.n { font: 11px var(--mono); opacity: 0.75; margin-left: 5px; }
.short { display: none; }
.chips { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
.chip { padding: 4px 10px; border-radius: 999px; border: 1px solid var(--line); background: var(--raised); color: var(--muted); white-space: nowrap; font-size: 13px; }
.chip:hover { color: var(--text); background: var(--hover); }
.chip[aria-pressed="true"] { background: var(--accent); border-color: var(--accent); color: #1A1408; }
.chip.off { opacity: 0.4; }
.picked { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
.tag { display: inline-flex; align-items: center; gap: 7px; padding: 3px 5px 3px 10px; border-radius: 6px; background: rgba(242, 168, 62, 0.14); border: 1px solid rgba(242, 168, 62, 0.4); font-size: 13px; }
.tag button { width: 20px; height: 20px; border-radius: 4px; display: grid; place-items: center; color: var(--muted); }
.tag button:hover { background: rgba(238, 234, 225, 0.12); color: var(--text); }
.filters .lab { color: var(--muted); font-size: 12px; }
.clear { color: var(--accent); text-decoration: underline; text-underline-offset: 3px; font-size: 13px; }

/* The pages and their cards */
main { padding: 0 24px 14px; }
.ready .page:not(.on) { display: none; }
.page { display: flex; flex-direction: column; gap: 12px; }
.row { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 12px; }
.card { background: var(--raised); border: 1px solid var(--line); border-radius: 12px; padding: 14px 18px 16px; min-width: 0; display: flex; flex-direction: column; }
.card-head { display: flex; align-items: center; gap: 12px; justify-content: space-between; flex-wrap: wrap; }
.card .sub { color: var(--muted); font-size: 12.5px; margin: 3px 0 12px; }
.card .switch { max-width: 100%; overflow-x: auto; }
.card .switch .seg button { padding: 2px 10px; font-size: 12.5px; }
.c3 { grid-column: span 3; } .c4 { grid-column: span 4; } .c5 { grid-column: span 5; } .c6 { grid-column: span 6; } .c7 { grid-column: span 7; } .c8 { grid-column: span 8; } .c9 { grid-column: span 9; } .c12 { grid-column: span 12; }
.foot { color: var(--muted); font-size: 12px; margin: 10px 0 0; }
.key { display: flex; gap: 6px 16px; color: var(--muted); font-size: 12px; margin-top: auto; padding-top: 12px; flex-wrap: wrap; }
.key span { display: inline-flex; align-items: center; gap: 6px; }
.key i { width: 10px; height: 10px; border-radius: 2px; display: inline-block; }
.k-capacity { background: var(--capacity); } .k-money { background: var(--money); } .k-hardware { background: var(--hardware); } .k-other { background: var(--other); }
.k-open { background: var(--open); }
.s-filing { background: var(--fill); } .s-listed { background: var(--listed); }
.empty { color: var(--muted); padding: 18px 0; margin: 0; }

/* The figures */
.kpis { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.kpi { background: var(--raised); border: 1px solid var(--line); border-radius: 12px; padding: 12px 18px 13px; min-width: 0; }
.kpi .lab { color: var(--muted); font-size: 12.5px; }
.kpi .val { font: 600 30px/1.15 var(--sans); letter-spacing: -0.02em; margin: 3px 0 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kpi .of { font: 400 14px var(--sans); color: var(--muted); letter-spacing: 0; margin-left: 6px; }
.kpi .note { color: var(--muted); font-size: 12.5px; }
.split { display: flex; gap: 2px; height: 5px; margin: 0 0 6px; }
.split span { border-radius: 3px; min-width: 0; }

/* Ranked bars */
.bars { display: grid; gap: 6px; align-content: start; }
.ranking { flex: 1; min-height: 0; overflow: hidden; }
.bars + .bars { margin-top: 14px; }
.bars h3 { font: 500 12px var(--sans); color: var(--muted); margin: 0 0 2px; }
.bar { display: grid; grid-template-columns: minmax(0, 0.42fr) minmax(0, 1fr); gap: 12px; align-items: center; width: 100%; padding: 2px 4px; margin: 0 -4px; border-radius: 5px; min-height: 24px; }
.ranking .bar { grid-template-columns: minmax(0, 0.34fr) minmax(0, 1fr); }
button.bar:hover { background: var(--hover); }
.bar .name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.bar .track { display: flex; align-items: center; gap: 2px; height: 16px; min-width: 0; }
.bar .track .s { height: 100%; flex: none; }
.bar .track .s:last-of-type { border-radius: 0 4px 4px 0; }
.bar .v { font: 12px var(--mono); color: var(--muted); margin-left: 6px; white-space: nowrap; }
.bars.has-sel .bar:not(.sel) { opacity: 0.42; }
.bar.sel .name { color: var(--accent); }

/* The flows */
.sankey { flex: 1; min-height: 360px; position: relative; }
.sankey svg { position: absolute; inset: 0; width: 100%; height: 100%; display: block; overflow: visible; }
.sankey .band { opacity: 0.5; cursor: pointer; }
.sankey .band:hover, .sankey .band.sel { opacity: 0.9; }
.sankey.has-sel .band:not(.sel) { opacity: 0.16; }
.sankey .node { fill: var(--text); cursor: pointer; }
.sankey .node.others { fill: var(--listed); cursor: default; }
.sankey .node.sel { fill: var(--accent); }
.sankey text { fill: var(--text); font: 12.5px var(--sans); }
.sankey text.v { fill: var(--muted); font: 11px var(--mono); }
.sankey .side { fill: var(--muted); font: 600 11px var(--sans); letter-spacing: 0.04em; text-transform: uppercase; }

/* The map */
.map-card { padding-bottom: 12px; }
.map-box { position: relative; flex: 1; min-height: 340px; overflow: hidden; border-radius: 8px; background: #181715; touch-action: none; cursor: grab; }
.map-box.dragging { cursor: grabbing; }
.map-box svg { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
.shapes { fill: #1E1D1A; stroke: none; }
.land { fill: none; stroke: var(--land); stroke-linecap: round; vector-effect: non-scaling-stroke; }
.map-lines { pointer-events: none; overflow: visible; }
.map-lines path { fill: none; stroke-linecap: round; pointer-events: visibleStroke; cursor: pointer; }
.map-lines .filing { stroke: var(--accent); }
.map-lines .listed { stroke: var(--wire); }
.map-lines path.thin { stroke-dasharray: 3 4; }
.arrow-filing { fill: var(--accent); } .arrow-listed { fill: var(--wire); }
.map-marks { position: absolute; inset: 0; pointer-events: none; }
.mk { position: absolute; left: 0; top: 0; width: 0; height: 0; pointer-events: none; }
.mk .disc { position: absolute; left: 0; top: 0; translate: -50% -50%; border-radius: 50%; display: grid; place-items: center; pointer-events: auto; cursor: pointer;
  background: var(--text); color: var(--ground); font: 600 11px/1 var(--mono); box-shadow: 0 0 0 3px rgba(21, 20, 18, 0.85); }
.mk .disc:hover { background: var(--accent); }
.mk.sel .disc { background: var(--accent); box-shadow: 0 0 0 3px rgba(21, 20, 18, 0.85), 0 0 0 6px rgba(242, 168, 62, 0.35); }
.mk.dim .disc { background: var(--faded); }
.mk .name { position: absolute; top: 0; translate: 0 -50%; white-space: nowrap; font: 12px/1.25 var(--sans); color: var(--text); text-shadow: 0 0 4px var(--ground), 0 0 2px var(--ground), 0 0 1px var(--ground); pointer-events: none; }
.mk .name small { display: block; color: var(--muted); font-size: 11.5px; }
/* The map of MapLibre (spec 016): the rules of its own style sheet that it
   needs, written here, so the page keeps one style block */
.map-box > .map-gl { position: absolute; inset: 0; }
.map-box.gl { background: #101112; cursor: auto; touch-action: auto; }
.map-box.gl > svg, .map-box.gl > .map-marks { display: none; }
.maplibregl-map { overflow: hidden; -webkit-tap-highlight-color: transparent; }
.maplibregl-canvas { position: absolute; left: 0; top: 0; }
.maplibregl-canvas:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
.maplibregl-canvas-container.maplibregl-interactive { cursor: grab; user-select: none; }
.maplibregl-canvas-container.maplibregl-interactive:active { cursor: grabbing; }
.maplibregl-canvas-container.maplibregl-touch-zoom-rotate, .maplibregl-canvas-container.maplibregl-touch-zoom-rotate .maplibregl-canvas { touch-action: pan-x pan-y; }
.maplibregl-canvas-container.maplibregl-touch-drag-pan, .maplibregl-canvas-container.maplibregl-touch-drag-pan .maplibregl-canvas { touch-action: pinch-zoom; }
.maplibregl-canvas-container.maplibregl-touch-zoom-rotate.maplibregl-touch-drag-pan, .maplibregl-canvas-container.maplibregl-touch-zoom-rotate.maplibregl-touch-drag-pan .maplibregl-canvas { touch-action: none; }
.maplibregl-boxzoom { position: absolute; left: 0; top: 0; width: 0; height: 0; border: 1px dashed var(--accent); background: rgba(242, 168, 62, 0.1); }
.map-credit { display: none; position: absolute; left: 0; bottom: 0; margin: 0; padding: 3px 8px; font-size: 11px; color: var(--muted); background: rgba(21, 20, 18, 0.78); border-top-right-radius: 6px; }
.map-credit a { text-decoration-color: var(--dim); }
.map-box.gl .map-credit { display: block; }
.map-box.gl .map-hint { bottom: 30px; }
.map-tools { position: absolute; right: 10px; bottom: 10px; display: flex; flex-direction: column; gap: 4px; z-index: 2; }
.map-tools button { width: 30px; height: 30px; border-radius: 6px; background: var(--raised); border: 1px solid var(--dim); display: grid; place-items: center; font-size: 16px; }
.map-tools button:hover { background: var(--hover); }
.map-hint { position: absolute; left: 12px; bottom: 10px; color: var(--muted); font-size: 12px; pointer-events: none; text-shadow: 0 0 4px var(--ground); z-index: 2; }
.places { flex: 1; min-height: 0; overflow-y: auto; margin: 0 -8px; padding: 0 8px; }
.places ol { list-style: none; margin: 0; padding: 0; display: grid; gap: 2px; }
.places li { display: flex; align-items: center; gap: 6px; }
.places li .place { flex: 1; min-width: 0; }
.place { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 2px 10px; width: 100%; padding: 7px 8px; border-radius: 6px; }
.place:hover { background: var(--hover); }
.place.sel { background: rgba(242, 168, 62, 0.12); }
.place .who { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.place .what { grid-column: 1 / -1; color: var(--muted); font-size: 12px; }
.place .count { font: 12px var(--mono); color: var(--muted); }
.places .back { color: var(--accent); text-decoration: underline; font-size: 13px; margin: 0 0 8px; }
.places .open { color: var(--muted); font-size: 12px; text-decoration: underline; text-decoration-color: var(--dim); }

/* Who pays whom, floor by floor */
.matrix { display: grid; grid-template-columns: minmax(110px, 1.5fr) repeat(7, minmax(0, 1fr)); grid-auto-rows: minmax(34px, 1fr); gap: 3px; font-size: 12px; flex: 1; }
.matrix .corner { color: var(--muted); font-size: 11px; align-self: end; padding: 0 0 6px 2px; line-height: 1.3; }
.matrix .col { color: var(--muted); text-align: center; align-self: end; padding: 0 1px 6px; line-height: 1.2; font-size: 11.5px; }
.matrix .rowname { display: flex; align-items: center; padding-right: 8px; line-height: 1.2; }
.matrix .cell { border-radius: 5px; display: grid; place-items: center; font: 600 12.5px var(--sans); background: rgba(238, 234, 225, 0.035); color: var(--text); }
.matrix button.cell:hover { outline: 2px solid var(--text); outline-offset: -2px; }
.matrix .cell.dark { color: #1A1408; }
.matrix .cell.sel { outline: 2px solid var(--text); outline-offset: 1px; }
.matrix.has-sel .cell:not(.sel) { opacity: 0.45; }
.matrix .hl { color: var(--accent); }
.floor-list { display: grid; gap: 4px; align-content: start; overflow-y: auto; min-height: 0; flex: 1; }
.floor { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 1px 12px; padding: 8px 10px; border-radius: 8px; width: 100%; border: 1px solid transparent; }
.floor:hover { background: var(--hover); }
.floor.sel { border-color: rgba(242, 168, 62, 0.5); background: rgba(242, 168, 62, 0.08); }
.floor .who { font-weight: 600; }
.floor .count { font: 12px var(--mono); color: var(--muted); text-align: right; }
.floor .what { color: var(--muted); font-size: 12px; grid-column: 1 / -1; }

/* Deals by month */
.months { display: grid; grid-template-columns: 26px minmax(0, 1fr); grid-template-rows: minmax(150px, 1fr) auto; gap: 0 8px; flex: 1; }
.months .axis { position: relative; font: 11px var(--mono); color: var(--muted); }
.months .axis span { position: absolute; right: 0; translate: 0 50%; }
.months .plot { position: relative; display: flex; align-items: flex-end; gap: 3px; border-bottom: 1px solid var(--dim); }
.months .gl { position: absolute; left: 0; right: 0; height: 1px; background: var(--line); }
.months .col { flex: 1; min-width: 0; height: 100%; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; gap: 2px; position: relative; border-radius: 3px; }
.months button.col:hover { background: rgba(238, 234, 225, 0.06); }
.months .col .s { width: 100%; max-width: 24px; display: block; }
.months .col .s.cap { border-radius: 4px 4px 0 0; }
.months .col .top { font: 11px var(--mono); color: var(--muted); margin-bottom: 2px; }
.months .col.sel::after { content: ""; position: absolute; left: 15%; right: 15%; bottom: -5px; height: 2px; background: var(--accent); }
.months.has-sel .col:not(.sel) .s { opacity: 0.4; }
.months .ticks { grid-column: 2; display: flex; gap: 3px; font: 11px var(--mono); color: var(--muted); padding-top: 7px; }
.months .ticks span { flex: 1; min-width: 0; white-space: nowrap; }

/* The table */
.table-wrap { overflow: auto; margin: 0 -6px; flex: 1; min-height: 0; }
table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
th { text-align: left; font-weight: 500; color: var(--muted); font-size: 12px; padding: 6px; border-bottom: 1px solid var(--dim); white-space: nowrap; position: sticky; top: 0; background: var(--raised); }
th button:hover, th[aria-sort] button { color: var(--text); }
th[aria-sort="descending"] button::after { content: " ↓"; } th[aria-sort="ascending"] button::after { content: " ↑"; }
td { padding: 7px 6px; border-bottom: 1px solid var(--line); vertical-align: baseline; }
tbody tr:hover { background: var(--hover); }
td.day, td.num { font: 12.5px var(--mono); white-space: nowrap; }
td.num, th.num { text-align: right; }
td.deal button { font: 15px/1.3 var(--serif); text-decoration: underline; text-decoration-color: var(--dim); text-underline-offset: 3px; }
td.deal button:hover { text-decoration-color: var(--accent); }
td.meta { color: var(--muted); }
td .src { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; color: var(--muted); }
td .src i { width: 8px; height: 8px; border-radius: 2px; }
td.none { color: var(--dim); }

/* About the data */
.words { margin: 10px 0 0; display: grid; gap: 14px; }
.words dt { font: 17px/1.3 var(--serif); margin-bottom: 3px; }
.words dd { margin: 0; color: var(--quote); max-width: 68ch; }
.steps { list-style: none; margin: 4px 0 0; padding: 0; display: grid; gap: 0; }
.steps li { display: grid; grid-template-columns: 92px minmax(0, 1fr); gap: 0 14px; padding: 9px 0; border-bottom: 1px solid var(--line); }
.steps .val { font: 600 22px/1.2 var(--sans); letter-spacing: -0.02em; grid-row: span 2; text-align: right; }
.steps .note { color: var(--muted); font-size: 12.5px; }
.after { margin-top: 20px; }
.nots { margin: 8px 0 0; padding-left: 18px; color: var(--quote); display: grid; gap: 5px; }

/* The tabs and the footer */
.bottom { display: flex; align-items: center; gap: 10px 24px; padding: 0 24px; border-top: 1px solid var(--line); background: #121110; flex-wrap: wrap; }
.tabs { display: flex; gap: 2px; overflow-x: auto; }
.tabs a { padding: 11px 16px 10px; text-decoration: none; color: var(--muted); border-top: 2px solid transparent; white-space: nowrap; margin-top: -1px; }
.tabs a:hover { color: var(--text); background: var(--raised); }
.tabs a[aria-current="page"] { color: var(--text); border-top-color: var(--accent); background: var(--raised); }
footer { margin-left: auto; display: flex; gap: 4px 18px; flex-wrap: wrap; color: var(--muted); font-size: 12px; padding: 8px 0; }
footer .links { display: flex; gap: 14px; flex-wrap: wrap; }

/* The detail of a deal, a company or a floor */
.details { display: none; }
.drawer { position: fixed; top: 0; right: 0; bottom: 0; width: min(480px, 100vw); background: var(--raised); border-left: 1px solid var(--dim); box-shadow: -24px 0 60px rgba(0, 0, 0, 0.5); z-index: 20; overflow-y: auto; padding: 20px 26px 40px; translate: 105% 0; transition: translate 0.22s ease-out; visibility: hidden; }
.drawer.open { translate: 0 0; visibility: visible; }
.shade { position: fixed; inset: 0; background: rgba(10, 9, 8, 0.55); z-index: 19; opacity: 0; pointer-events: none; transition: opacity 0.2s; }
.shade.open { opacity: 1; pointer-events: auto; }
.drawer .close { float: right; margin: -4px -10px 0 12px; width: 32px; height: 32px; border-radius: 6px; display: grid; place-items: center; color: var(--muted); font-size: 18px; }
.drawer .close:hover { background: var(--hover); color: var(--text); }
.drawer .only { display: inline-block; margin: 0 0 14px; padding: 5px 12px; border-radius: 999px; background: var(--accent); color: #1A1408; font-weight: 600; font-size: 13px; }
.drawer h2 { font: 26px/1.15 var(--serif); font-weight: 400; margin: 0 0 8px; letter-spacing: 0; }
.drawer .amount { font: 30px/1.2 var(--serif); margin: 0 0 8px; }
.drawer .facts, .drawer .right, .drawer dt, .drawer .note { color: var(--muted); }
.drawer h3 { font: 600 12.5px var(--sans); color: var(--muted); margin: 22px 0 8px; }
.drawer p { margin: 0 0 10px; }
.drawer .quote { font: 14.5px/1.5 var(--serif); color: var(--quote); }
.drawer dl { margin: 0; } .drawer dl > div { margin: 0 0 12px; } .drawer dd { margin: 0 0 4px; }
.drawer .right { font-size: 12px; }
.drawer .date { white-space: nowrap; }
.drawer ul { list-style: none; margin: 0; padding: 0; }
.drawer li { padding: 5px 0; border-bottom: 1px solid var(--line); }
.drawer li a { display: grid; gap: 2px; text-decoration: none; }
.drawer li .who { text-decoration: underline; text-decoration-color: var(--dim); text-underline-offset: 3px; }
.drawer li .what, .drawer li .count { color: var(--muted); font-size: 12.5px; }
.drawer .companies li { display: flex; justify-content: space-between; gap: 12px; }
.drawer .bars li { display: grid; gap: 4px; }
.drawer .bars .head { display: flex; justify-content: space-between; }
.drawer .pips { display: flex; gap: 2px; flex-wrap: wrap; }
.drawer .pips span, .drawer .pip { width: 8px; height: 8px; border-radius: 2px; display: inline-block; }
.drawer .filing { background: var(--fill); } .drawer .listed { background: var(--listed); }
.drawer .pip { margin-right: 6px; }
.drawer li a .pip { display: none; }
.drawer section:focus { outline: none; }

.tip { position: fixed; z-index: 30; pointer-events: none; background: #0F0E0D; border: 1px solid var(--dim); border-radius: 7px; padding: 7px 10px; font-size: 12.5px; max-width: 300px; opacity: 0; transition: opacity 0.1s; box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5); left: 0; top: 0; }
.tip.on { opacity: 1; }
.tip b { display: block; font: 600 14px var(--sans); }
.tip span { color: var(--muted); display: block; }

/* A large screen: each page fills the window, and only a list scrolls */
@media (min-width: 1100px) and (min-height: 700px) {
  body { height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
  main { flex: 1; min-height: 0; }
  .page { height: 100%; }
  .page > .row { flex: 1; min-height: 0; }
  .card { min-height: 0; overflow: hidden; }
  .deals-top { flex: 0 0 330px; }
  .deals-top .c5 { overflow-y: auto; }
  .about-row .card { overflow-y: auto; }
}
@media (max-width: 1099px), (max-height: 699px) {
  .c3, .c4, .c5, .c6, .c7, .c8, .c9 { grid-column: span 12; }
  .map-box { height: 460px; flex: none; }
  .sankey { height: 520px; flex: none; }
  .table-wrap { max-height: 70vh; }
  .places { max-height: 420px; }
  body { padding-bottom: 46px; }
  .tabs { position: fixed; left: 0; right: 0; bottom: 0; z-index: 10; background: #121110; border-top: 1px solid var(--line); padding: 0 8px; }
  .bottom { border-top: 0; }
  footer { width: 100%; margin: 0; padding: 14px 0 20px; }
}
@media (max-width: 640px) {
  .top, .filters, main, .bottom { padding-left: 14px; padding-right: 14px; }
  .top nav { margin-left: 0; width: 100%; gap: 18px; }
  .long { display: none; } .short { display: inline; }
  .seg button { padding: 4px 9px; }
  .kpis { grid-template-columns: minmax(0, 1fr); gap: 8px; }
  .kpi .val { font-size: 25px; }
  .map-box { height: 380px; }
  .sankey { height: 460px; }
  .matrix { grid-template-columns: 70px repeat(7, minmax(0, 1fr)); gap: 2px; font-size: 11px; }
  .matrix .col { font-size: 9px; letter-spacing: -0.02em; }
  .matrix .cell { font-size: 11px; }
  td.st, th.st { display: none; }
  .tabs a { padding: 10px 11px 9px; }
  .steps li { grid-template-columns: 72px minmax(0, 1fr); }
}
@media (prefers-reduced-motion: reduce) { .drawer, .shade, .tip { transition: none; } }
"""
