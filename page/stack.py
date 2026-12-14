"""The stack of the start page: the floors of the AI stack, a dot for each
company and a wire for each deal between two of them (spec 015).

The picture is an SVG that the build writes into the page, as the map of
spec 013 was. The floors are plates seen from above at a fixed angle, two to
one, the top floor in front. Each floor shows the strip along its two front
edges that the floor above leaves free, and its companies stand on that strip
as dots, in rows, in the order of their keys. A wire leads from the company
that pays to the company that receives. Between two companies of one floor it
is an arc above that floor. The positions never change with a selection, so a
wire always stays at its dots.

Every floor, dot and wire is a link to its panel on the same page. The
picture is for the pointer: its links are left out of the order of the Tab
key, because the panels hold the same links in the order of reading. The
classes of each part say what it belongs to, so the script
(page/site/explorer.js) can light the parts of a selection without knowing
any data: "is-<id>" marks the part that is the selection itself, and
"of-<id>" a part that belongs to it. The id is the address of a panel, such
as "floor-cloud", "cik-1018724", "deal-0001628280-26-077444" or
"earlier-<deal of a list>".

The picture runs nothing and fetches nothing. Its only references, url(#...),
point to its own gradients.
"""

import math
from html import escape

from deals.floors import FLOORS, NOT_PLACED
from page.map import is_final

# The key of the floor of companies that Claude has not placed yet
UNPLACED = "unplaced"

# The side of a floor as seen from above, how much flatter than wide a floor
# is drawn, the space between two floors, and the thickness of a plate
SIDE = 280
RATIO = 2.4
GAP = 76
THICK = 8
# The strip of a floor that the floor above leaves free: as deep as the space
# between them, measured on the floor
STRIP = GAP * RATIO / 2
# The rows of dots on the free strip: how far each lies behind the front edges,
# and how far from the left and the right corner a row starts. The top floor
# is free all over, so its rows spread over its whole plate.
ROWS = (20, 50, 80)
TOP_ROWS = (20, 62, 104, 146)
CORNER = 18
# The least room between two dots of a row, and the radius of a dot
SPACING = 24
DOT = 4.2
# Room for the names of the floors on the left, and around the picture
LEFT = 190
TOP = 30
RIGHT = 50
BOTTOM = 36
# How far a wire between two floors bends out, as a share of its length, and
# how high an arc on one floor rises
BEND = 0.2
RISE = 0.32
# The tip of a wire at the company that receives
HEAD_LENGTH = 7.0
HEAD_WIDTH = 3.4


def number(value: float) -> str:
    return f"{value:.1f}".removesuffix(".0")


def floor_list(keys: list[str], floor_of: dict[str, str]) -> list[tuple[str, str]]:
    """The floors from top to bottom, with "Not placed yet" while a key has none."""
    floors = list(FLOORS)
    if any(key not in floor_of for key in keys):
        floors.append((UNPLACED, NOT_PLACED))
    return floors


def members(keys: list[str], floor_of: dict[str, str], floors) -> dict[str, list]:
    """The keys on each floor, in the order of their keys."""
    on = {floor: [] for floor, _ in floors}
    for key in sorted(keys):
        on[floor_of.get(key, UNPLACED)].append(key)
    return on


def origin(index: int) -> tuple[float, float]:
    """The back corner of a floor in the picture. The first floor is on top."""
    return LEFT + SIDE, TOP + index * GAP


def at(index: int, x: float, y: float) -> tuple[float, float]:
    """A point of a floor, x along its right edge and y along its left edge."""
    ox, oy = origin(index)
    return ox + x - y, oy + (x + y) / RATIO


def corners(index: int, drop: float = 0) -> dict[str, tuple[float, float]]:
    points = {
        "back": at(index, 0, 0),
        "right": at(index, SIDE, 0),
        "front": at(index, SIDE, SIDE),
        "left": at(index, 0, SIDE),
    }
    return {name: (x, y + drop) for name, (x, y) in points.items()}


def row_point(inset: float, along: float) -> tuple[float, float]:
    """A point of a row of dots, "along" counted from its start at the left.

    The row runs along the front left edge to the front corner, then along the
    front right edge to the right corner.
    """
    first = SIDE - inset - CORNER
    if along <= first:
        return CORNER + along, SIDE - inset
    return SIDE - inset, SIDE - inset - (along - first)


def row_length(inset: float) -> float:
    return 2 * (SIDE - inset - CORNER)


# Along an edge, one step of a floor is this long in the picture
STEP = math.sqrt(1 + (1 / RATIO) ** 2)


def row_insets(index: int, count: int) -> list[float]:
    """The rows a floor's dots stand in: as few as hold them with room."""
    rows = TOP_ROWS if index == 0 else ROWS
    for used in range(1, len(rows) + 1):
        insets = list(rows[:used]) if used > 1 else [rows[len(rows) // 2 - 1]]
        room = sum(row_length(inset) * STEP / SPACING for inset in insets)
        if count <= room * 0.6 or used == len(rows):
            return insets
    return list(rows)


def dot_places(index: int, keys: list[str]) -> dict[str, tuple[float, float]]:
    """Where the dot of each key stands in the picture.

    The keys come in the order in which they stand from left to right. They
    take turns between the rows, so each row runs through the whole order.
    """
    insets = row_insets(index, len(keys))
    places = {}
    for row, inset in enumerate(insets):
        on_row = keys[row :: len(insets)]
        length = row_length(inset)
        for place, key in enumerate(on_row):
            along = (
                (place + 0.5 + 0.5 * row / len(insets)) * length / (len(on_row) + 0.5)
            )
            places[key] = at(index, *row_point(inset, along))
    return places


def size(floors: int) -> tuple[float, float]:
    """The width and height of the picture."""
    height = TOP + 2 * SIDE / RATIO + (floors - 1) * GAP + THICK + BOTTOM
    return LEFT + 2 * SIDE + RIGHT, height


# How many times the dots are put in order, from the top floor to the bottom
ROUNDS = 4


def all_places(
    floors: list[tuple[str, str]], on: dict[str, list[str]], partners: dict[str, set]
) -> dict[str, tuple[float, float]]:
    """Where every dot stands, each near the companies it has deals with.

    The dots of a floor start in the order of their keys. Then, in a few
    rounds, the dots of each floor are put in the order of the mean place from
    left to right of their partners, so fewer wires cross. A dot without a
    partner keeps its place, and equal places go by key.
    """
    order = {floor: list(on[floor]) for floor, _ in floors}

    def placed() -> dict[str, tuple[float, float]]:
        places = {}
        for index, (floor, _) in enumerate(floors):
            places |= dot_places(index, order[floor])
        return places

    for _ in range(ROUNDS):
        for floor, _ in floors:
            places = placed()

            def mean_place(key: str, places=places) -> tuple[float, str]:
                xs = [places[partner][0] for partner in partners.get(key, ())]
                return (sum(xs) / len(xs) if xs else places[key][0], key)

            order[floor] = sorted(order[floor], key=mean_place)
    return placed()


# The wires


def wire_path(
    start: tuple[float, float], end: tuple[float, float], same_floor: bool
) -> tuple[str, tuple[float, float]]:
    """The curve of a wire and its control point.

    On one floor the wire rises above it as an arc. Between two floors it
    bends away from the middle of the stack, so it does not run along the
    front corners.
    """
    (x1, y1), (x2, y2) = start, end
    middle_x, middle_y = (x1 + x2) / 2, (y1 + y2) / 2
    length = math.hypot(x2 - x1, y2 - y1) or 1.0
    if same_floor:
        control = (middle_x, middle_y - RISE * length - 10)
    else:
        # The perpendicular of the line, turned away from the middle
        nx, ny = -(y2 - y1) / length, (x2 - x1) / length
        centre_x = LEFT + SIDE
        if (nx >= 0) != (middle_x >= centre_x):
            nx, ny = -nx, -ny
        control = (middle_x + nx * BEND * length, middle_y + ny * BEND * length)
    cx, cy = control
    path = (
        f"M{number(x1)} {number(y1)}Q{number(cx)} {number(cy)} "
        f"{number(x2)} {number(y2)}"
    )
    return path, control


def head_path(control: tuple[float, float], end: tuple[float, float]) -> str:
    """The tip of a wire at the company that receives, along the curve."""
    (cx, cy), (x, y) = control, end
    length = math.hypot(x - cx, y - cy) or 1.0
    ux, uy = (x - cx) / length, (y - cy) / length
    tip_x, tip_y = x - ux * (DOT + 1.5), y - uy * (DOT + 1.5)
    base_x, base_y = tip_x - ux * HEAD_LENGTH, tip_y - uy * HEAD_LENGTH
    side_x, side_y = -uy * HEAD_WIDTH, ux * HEAD_WIDTH
    points = [
        (tip_x, tip_y),
        (base_x + side_x, base_y + side_y),
        (base_x - side_x, base_y - side_y),
    ]
    return "M" + "L".join(f"{number(px)} {number(py)}" for px, py in points) + "Z"


# The picture


def points_text(points) -> str:
    return " ".join(f"{number(x)},{number(y)}" for x, y in points)


def classes(*names: str) -> str:
    return escape(" ".join(name for name in names if name))


def floor_part(index: int, floor: str, name: str, count: int) -> list[str]:
    """One plate with its name, as a link to the panel of the floor."""
    top = corners(index)
    low = corners(index, THICK)
    plate = [top["back"], top["right"], top["front"], top["left"]]
    left_side = [top["left"], top["front"], low["front"], low["left"]]
    right_side = [top["front"], top["right"], low["right"], low["front"]]
    shadow = [(x, y + 14) for x, y in plate]
    label_x, label_y = top["left"][0] - 22, top["left"][1]
    companies = f"{count} compan{'y' if count == 1 else 'ies'}"
    return [
        (
            f'<a href="#floor-{floor}" class="{classes("floor", "is-floor-" + floor)}" '
            'tabindex="-1">'
        ),
        f"<title>{escape(name)}: {companies}</title>",
        f'<polygon class="shadow" points="{points_text(shadow)}"/>',
        f'<polygon class="side left" points="{points_text(left_side)}"/>',
        f'<polygon class="side right" points="{points_text(right_side)}"/>',
        f'<polygon class="plate" points="{points_text(plate)}" fill="url(#plate)"/>',
        f'<polygon class="lift" points="{points_text(plate)}" fill="url(#lift)"/>',
        (
            f'<polyline class="edge" points="'
            f'{points_text([top["left"], top["front"], top["right"]])}"/>'
        ),
        (
            f'<text class="floor-name" x="{number(label_x)}" y="{number(label_y - 3)}">'
            f"{escape(name)}</text>"
        ),
        (
            f'<text class="floor-count" x="{number(label_x)}" y="{number(label_y + 15)}">'
            f"{companies}</text>"
        ),
        "</a>",
    ]


def wire_part(wire: dict, start, end, same_floor: bool) -> list[str]:
    """One deal between two companies, as a link to the panel of the deal."""
    path, control = wire_path(start, end, same_floor)
    kind = "filing" if wire["from_filing"] else "listed"
    open_deal = "" if is_final(wire["status"]) else "open"
    names = [
        "wire",
        kind,
        open_deal,
        "is-" + wire["id"],
        *sorted({"of-" + wire["payer"], "of-" + wire["receiver"]}),
        *sorted(
            {"of-floor-" + wire["payer_floor"], "of-floor-" + wire["receiver_floor"]}
        ),
    ]
    return [
        f'<a href="#{escape(wire["id"])}" class="{classes(*names)}" tabindex="-1">',
        f"<title>{escape(wire['title'])}</title>",
        f'<path class="hit" d="{path}"/>',
        f'<path class="glow" d="{path}"/>',
        f'<path class="line" d="{path}"/>',
        f'<path class="head" d="{head_path(control, end)}"/>',
        "</a>",
    ]


def dot_part(key: str, place, name: str, floor: str, belongs: list[str]) -> list[str]:
    """One company, as a link to its panel."""
    x, y = number(place[0]), number(place[1])
    names = ["dot", "is-" + key, "of-floor-" + floor, *("of-" + b for b in belongs)]
    return [
        (
            f'<a href="#{escape(key)}" class="{classes(*names)}" tabindex="-1">'
            f"<title>{escape(name)}</title>"
            f'<circle class="halo" cx="{x}" cy="{y}" r="11"/>'
            f'<circle class="core" cx="{x}" cy="{y}" r="{number(DOT)}"/></a>'
        )
    ]


def label_part(key: str, place, name: str, belongs: list[str]) -> str:
    """The name of a company, shown while it, a partner or one of its deals is
    selected.

    It stands on the side of the dot away from the right edge of the picture.
    """
    x, y = place
    to_left = x > LEFT + SIDE * 1.4
    anchor = ' text-anchor="end"' if to_left else ""
    label_x = x - 9 if to_left else x + 9
    names = ["label", "is-" + key, *("of-" + part for part in belongs)]
    return (
        f'<text class="{classes(*names)}" x="{number(label_x)}" y="{number(y + 4)}"'
        f"{anchor}>{escape(name)}</text>"
    )


def stack_svg(
    keys: list[str],
    floor_of: dict[str, str],
    names: dict[str, str],
    wires: list[dict],
    deals_of: dict[str, list[str]],
) -> list[str]:
    """The whole picture.

    "wires" holds the deals that name two companies and who pays, each with
    its panel's id, its title, its payer and receiver and whether it comes
    from a filing. "deals_of" holds the ids of the deals of each company, with
    or without a wire.
    """
    floors = floor_list(keys, floor_of)
    on = members(keys, floor_of, floors)
    index_of = {floor: index for index, (floor, _) in enumerate(floors)}
    counterparts: dict[str, set[str]] = {key: set() for key in keys}
    for wire in wires:
        counterparts[wire["payer"]].add(wire["receiver"])
        counterparts[wire["receiver"]].add(wire["payer"])
    places = all_places(floors, on, counterparts)
    width, height = size(len(floors))
    companies = len(keys)
    lines = [
        (
            f'<svg class="stack" viewBox="0 0 {number(width)} {number(height)}" '
            'role="group" aria-labelledby="stack-title">'
        ),
        (
            f'<title id="stack-title">The AI stack: {companies} companies on '
            f"{len(floors)} floors, and {len(wires)} deals between two of them</title>"
        ),
        "<defs>",
        '<linearGradient id="plate" x1="0.5" y1="0" x2="0.5" y2="1">',
        '<stop offset="0" stop-color="#34312B"/>',
        '<stop offset="1" stop-color="#24221E"/>',
        "</linearGradient>",
        '<radialGradient id="lift" cx="0.5" cy="0.62" r="0.62">',
        '<stop offset="0" stop-color="#F2A83E" stop-opacity="0.16"/>',
        '<stop offset="1" stop-color="#F2A83E" stop-opacity="0.03"/>',
        "</radialGradient>",
        "</defs>",
        '<g class="floors">',
    ]
    # The bottom floor first, so each floor above covers the back of the one below
    for floor, name in reversed(floors):
        lines += floor_part(index_of[floor], floor, name, len(on[floor]))
    lines += ["</g>", '<g class="wires">']
    for wire in wires:
        same = wire["payer_floor"] == wire["receiver_floor"]
        lines += wire_part(wire, places[wire["payer"]], places[wire["receiver"]], same)
    lines += ["</g>", '<g class="dots">']
    for key in sorted(keys):
        floor = floor_of.get(key, UNPLACED)
        belongs = sorted(counterparts[key]) + deals_of.get(key, [])
        lines += dot_part(key, places[key], names[key], floor, belongs)
    lines += ["</g>", '<g class="labels" aria-hidden="true">']
    for key in sorted(keys):
        belongs = sorted(counterparts[key]) + deals_of.get(key, [])
        lines.append(label_part(key, places[key], names[key], belongs))
    lines += ["</g>", "</svg>"]
    return lines
