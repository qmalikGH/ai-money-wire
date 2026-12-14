"""The stack of the start page: the seven floors of the AI stack, each a map
of the world, one above the other (spec 015, "How the stack is drawn").

Each floor is a map of the world, seen from the front at a slant, and lies
above the floor below it with room between them. A company is a dot at its
seat on the map of its floor. A company whose seat no list places stands in a
small grid right of its floor, under "No seat yet". A wire leads from the
company that pays to the company that receives: between two floors it bends
to one side, on one floor it is an arc above the map.

The seats come from the table company_seats, and page/places.py turns each
into a point with the lists in page/geo/ (docs/seats.md). The coast lines
come from page/geo/land.json, the land of Natural Earth at 1:110 million, in
the public domain. Each floor draws the land on its sheet, simplified to what
the picture can show, and cut off at the edges of the sheet. The projection
is the plain one: east and north on the map are longitude and latitude on
the globe.

Every floor, dot and wire is a link to its panel on the same page. The
picture is for the pointer: its links are left out of the order of the Tab
key, because the panels hold the same links in the order of reading. The
classes of each part say what it belongs to, so the script
(page/site/explorer.js) can light the parts of a selection without knowing
any data: "is-<id>" marks the part that is the selection itself, and
"of-<id>" a part that belongs to it. The id is the address of a panel, such
as "floor-cloud", "cik-1018724", "deal-0001628280-26-077444",
"earlier-<deal of a list>" or "flow-<floor>-<floor>" for the deals from one
floor to another.

The picture runs nothing and fetches nothing. Its only references, url(#...),
point to its own gradients and to the edges of its own sheets.
"""

import json
import math
from html import escape
from pathlib import Path

from deals.floors import FLOORS, NOT_PLACED
from page.map import is_final
from page.places import LAND, Lists, point_of, seat_text

# The key of the floor of companies that Claude has not placed yet
UNPLACED = "unplaced"

# The map: how wide it is drawn, and the latitudes of its north and south
# edge. Antarctica and the far north are left out.
MAP_WIDTH = 660
NORTH = 78
SOUTH = -56
MAP_HEIGHT = MAP_WIDTH * (NORTH - SOUTH) / 360
# How flat a sheet is seen, how far its north edge stands right of its south
# edge, the room from one floor to the next, and the thickness of a sheet
SQUASH = 0.42
SHIFT = 72
GAP = 128
THICK = 6
# Room for the names of the floors on the left, around the picture, and on
# the right for the companies without a seat
LEFT = 178
TOP = 24
TRAY = 126
BOTTOM = 26
# How far a point of a coast may lie from the simplified line, in the picture
LEAVE = 0.45
# A dot, the least room between two dots, and the steps of the spiral on which
# a dot looks for room near its seat
DOT = 3.4
ROOM = 2 * DOT + 1.6
SPIRAL = 2.6
# The grid of the companies without a seat
TRAY_COLUMNS = 6
TRAY_STEP = 11
# How far a wire between two floors bends, and how high an arc on one floor
# rises, as a share of its length
BEND = 0.14
RISE = 0.3
HEAD_LENGTH = 6.5
HEAD_WIDTH = 3.1
# A company in this many deals of the picture or more carries its name at rest
NAMED_FROM = 3
LETTER = 6.9


def seat_points(seat_rows: list[dict], lists: Lists) -> dict[str, dict]:
    """The seat of each company that the lists place: its latitude and
    longitude, and the seat in words."""
    found = {}
    for seat in seat_rows:
        point = point_of(seat, lists)
        if point:
            lat, lon, _ = point
            found[seat["key"]] = {"lat": lat, "lon": lon, "place": seat_text(seat)}
    return found


def number(value: float) -> str:
    return f"{value:.1f}".removesuffix(".0")


def floor_list(keys: list[str], floor_of: dict[str, str]) -> list[tuple[str, str]]:
    """The floors from top to bottom, with "Not placed yet" while a key has none."""
    floors = list(FLOORS)
    if any(key not in floor_of for key in keys):
        floors.append((UNPLACED, NOT_PLACED))
    return floors


def classes(*names: str) -> str:
    return escape(" ".join(name for name in names if name))


def flow_id(payer_floor: str, receiver_floor: str) -> str:
    """The address of the panel of a stream."""
    return f"flow-{payer_floor}-{receiver_floor}"


def flows_of(wires: list[dict], floors: list[tuple[str, str]]) -> dict:
    """The wires of each stream, from the floor of the payer to the floor of
    the receiver, in the order of the floors."""
    order = {floor: index for index, (floor, _) in enumerate(floors)}
    flows: dict[tuple[str, str], list[dict]] = {}
    for wire in wires:
        flows.setdefault((wire["payer_floor"], wire["receiver_floor"]), []).append(wire)
    return dict(
        sorted(flows.items(), key=lambda item: (order[item[0][0]], order[item[0][1]]))
    )


def map_point(lat: float, lon: float) -> tuple[float, float]:
    """A place on the flat map, before it is laid on a floor. A seat beyond
    the north or south edge stands on the edge."""
    lat = min(max(lat, SOUTH), NORTH)
    return (lon + 180) / 360 * MAP_WIDTH, (NORTH - lat) / (NORTH - SOUTH) * MAP_HEIGHT


def unwrapped(ring: list[list[float]]) -> list[tuple[float, float]]:
    """A ring whose longitudes run on across the line of 180 degrees, instead
    of jumping from one edge of the map to the other."""
    points = []
    offset = 0.0
    for index, (lon, lat) in enumerate(ring):
        if index and abs(lon + offset - points[-1][0]) > 180:
            offset += 360 if points[-1][0] > lon + offset else -360
        points.append((lon + offset, lat))
    return points


def sheet_top(index: int) -> float:
    """Where the north edge of a floor stands in the picture."""
    return TOP + index * GAP


def lay(index: int, u: float, v: float) -> tuple[float, float]:
    """A point of the flat map, laid on the sheet of a floor."""
    return (
        LEFT + SHIFT + u - SHIFT * v / MAP_HEIGHT,
        sheet_top(index) + SQUASH * v,
    )


def simplified(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """A line with the points left out that lie closer than LEAVE to it (the
    method of Douglas and Peucker). The first and the last point stay."""
    if len(points) < 3:
        return points
    (x1, y1), (x2, y2) = points[0], points[-1]
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    farthest, index = -1.0, 0
    for place in range(1, len(points) - 1):
        px, py = points[place]
        if length:
            distance = abs(dy * px - dx * py + x2 * y1 - y2 * x1) / length
        else:
            distance = math.hypot(px - x1, py - y1)
        if distance > farthest:
            farthest, index = distance, place
    if farthest <= LEAVE:
        return [points[0], points[-1]]
    return simplified(points[: index + 1])[:-1] + simplified(points[index:])


def land_rings(path: Path = LAND) -> list[list[tuple[float, float]]]:
    """The coast lines of the whole world, laid on the top floor and simplified.

    A land that crosses the line of 180 degrees, such as Russia or Fiji, is
    laid twice, once from each edge of the map. The edge of each sheet cuts
    off what lies beyond it.
    """
    rings = []
    for ring in json.loads(path.read_text(encoding="utf-8")):
        ring = unwrapped(ring)
        shifts = [0]
        if min(lon for lon, _ in ring) < -180:
            shifts.append(360)
        if max(lon for lon, _ in ring) > 180:
            shifts.append(-360)
        for shift in shifts:
            points = [
                lay(
                    0,
                    (lon + shift + 180) / 360 * MAP_WIDTH,
                    (NORTH - lat) / (NORTH - SOUTH) * MAP_HEIGHT,
                )
                for lon, lat in ring
            ]
            # Two halves, so that the first point of a closed ring is no
            # different from the others
            half = len(points) // 2
            points = (
                simplified(points[: half + 1])[:-1]
                + simplified(points[half:] + points[:1])[:-1]
            )
            if len(points) > 2:
                rings.append(points)
    return rings


def land_path(rings, index: int) -> str:
    """The coast lines on the sheet of a floor, as one path."""
    drop = sheet_top(index) - sheet_top(0)
    parts = []
    for ring in rings:
        points = []
        for x, y in ring:
            point = f"{number(x)} {number(y + drop)}"
            if not points or points[-1] != point:
                points.append(point)
        if len(points) > 2:
            parts.append("M" + "L".join(points) + "Z")
    return "".join(parts)


def size(floors: int) -> tuple[float, float]:
    """The width and height of the picture."""
    width = LEFT + SHIFT + MAP_WIDTH + TRAY
    height = TOP + (floors - 1) * GAP + SQUASH * MAP_HEIGHT + THICK + BOTTOM
    return width, height


# The dots


def spread(wanted: list[tuple[str, float, float]]) -> dict[str, tuple[float, float]]:
    """Where the dots of one floor stand: each at its seat, or if another dot
    stands there already, at the first free place on a spiral around it.

    The spiral is flat like the sheet, so a crowd of dots lies on the map.
    "wanted" holds the keys in the order in which they take their place.
    """
    places: dict[str, tuple[float, float]] = {}
    for key, x, y in wanted:
        step = 0
        while True:
            radius = SPIRAL * math.sqrt(step)
            angle = step * 2.399963
            px = x + radius * math.cos(angle)
            py = y + radius * math.sin(angle) * 0.62
            if all(math.hypot(px - qx, py - qy) >= ROOM for qx, qy in places.values()):
                places[key] = (px, py)
                break
            step += 1
    return places


def tray_point(index: int, place: int) -> tuple[float, float]:
    """The place of a company without a seat in the grid right of its floor."""
    row, column = divmod(place, TRAY_COLUMNS)
    x0 = LEFT + SHIFT + MAP_WIDTH + 26
    return x0 + column * TRAY_STEP, sheet_top(index) + 30 + row * TRAY_STEP


def all_places(floors, keys, floor_of, seats, deals_in) -> dict[str, tuple]:
    """Where every dot stands. The companies with the most deals take their
    seats first."""
    places = {}
    for index, (floor, _) in enumerate(floors):
        on = sorted(
            (key for key in keys if floor_of.get(key, UNPLACED) == floor),
            key=lambda key: (-deals_in[key], key),
        )
        wanted = []
        for key in on:
            if key in seats:
                x, y = lay(index, *map_point(seats[key]["lat"], seats[key]["lon"]))
                wanted.append((key, x, y))
        places |= spread(wanted)
        unseated = sorted(key for key in on if key not in seats)
        for place, key in enumerate(unseated):
            places[key] = tray_point(index, place)
    return places


# The wires


def wire_path(start, end, same_floor: bool) -> tuple[str, tuple[float, float]]:
    """The curve of a wire and its control point.

    On one floor the wire rises above the map as an arc. Between two floors it
    bends to its right, so a wire down and a wire up between the same two
    places do not lie on each other.
    """
    (x1, y1), (x2, y2) = start, end
    middle_x, middle_y = (x1 + x2) / 2, (y1 + y2) / 2
    length = math.hypot(x2 - x1, y2 - y1) or 1.0
    if same_floor:
        control = (middle_x, middle_y - RISE * length - 8)
    else:
        nx, ny = -(y2 - y1) / length, (x2 - x1) / length
        control = (middle_x + nx * BEND * length, middle_y + ny * BEND * length)
    cx, cy = control
    path = (
        f"M{number(x1)} {number(y1)}Q{number(cx)} {number(cy)} "
        f"{number(x2)} {number(y2)}"
    )
    return path, control


def head_path(control, end) -> str:
    """The tip of a wire at the company that receives, along the curve."""
    (cx, cy), (x, y) = control, end
    length = math.hypot(x - cx, y - cy) or 1.0
    ux, uy = (x - cx) / length, (y - cy) / length
    tip_x, tip_y = x - ux * (DOT + 1.2), y - uy * (DOT + 1.2)
    base_x, base_y = tip_x - ux * HEAD_LENGTH, tip_y - uy * HEAD_LENGTH
    side_x, side_y = -uy * HEAD_WIDTH, ux * HEAD_WIDTH
    points = [
        (tip_x, tip_y),
        (base_x + side_x, base_y + side_y),
        (base_x - side_x, base_y - side_y),
    ]
    return "M" + "L".join(f"{number(px)} {number(py)}" for px, py in points) + "Z"


# The parts of the picture


def sheet(index: int) -> list[tuple[float, float]]:
    """The corners of the sheet of a floor: north-west, north-east, south-east
    and south-west."""
    return [
        lay(index, 0, 0),
        lay(index, MAP_WIDTH, 0),
        lay(index, MAP_WIDTH, MAP_HEIGHT),
        lay(index, 0, MAP_HEIGHT),
    ]


def points_text(points) -> str:
    return " ".join(f"{number(x)},{number(y)}" for x, y in points)


def floor_part(
    index: int,
    floor: str,
    name: str,
    count: int,
    unseated: int,
    belongs: list[str],
    land: str,
) -> list[str]:
    """One sheet with its map and its name, as a link to the panel of the floor."""
    corners = sheet(index)
    _, _, south_east, south_west = corners
    front = [
        south_west,
        south_east,
        (south_east[0], south_east[1] + THICK),
        (south_west[0], south_west[1] + THICK),
    ]
    shadow = [(x + 4, y + 16) for x, y in corners]
    label_x = south_west[0] - 16
    label_y = sheet_top(index) + SQUASH * MAP_HEIGHT * 0.5
    companies = f"{count} compan{'y' if count == 1 else 'ies'}"
    names = ["floor", "is-floor-" + floor, *("of-" + b for b in belongs)]
    lines = [
        f'<a href="#floor-{floor}" class="{classes(*names)}" tabindex="-1">',
        f"<title>{escape(name)}: {companies}</title>",
        f'<polygon class="shadow" points="{points_text(shadow)}"/>',
        f'<polygon class="side" points="{points_text(front)}"/>',
        f'<polygon class="plate" points="{points_text(corners)}" fill="url(#sea)"/>',
        f'<path class="land" d="{land}" clip-path="url(#edge-{floor})"/>',
        f'<polygon class="lift" points="{points_text(corners)}" fill="url(#lift)"/>',
        f'<polygon class="edge" points="{points_text(corners)}"/>',
        (
            f'<text class="floor-name" x="{number(label_x)}" y="{number(label_y - 3)}">'
            f"{escape(name)}</text>"
        ),
        (
            f'<text class="floor-count" x="{number(label_x)}" y="{number(label_y + 15)}">'
            f"{companies}</text>"
        ),
    ]
    if unseated:
        x, y = tray_point(index, 0)
        lines.append(
            f'<text class="tray-name" x="{number(x - DOT)}" y="{number(y - 11)}">'
            "No seat yet</text>"
        )
    return [*lines, "</a>"]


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
        "of-" + flow_id(wire["payer_floor"], wire["receiver_floor"]),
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


def dot_part(key: str, place, title: str, floor: str, belongs: list[str]) -> str:
    """One company, as a link to its panel."""
    x, y = number(place[0]), number(place[1])
    names = ["dot", "is-" + key, "of-floor-" + floor, *("of-" + b for b in belongs)]
    return (
        f'<a href="#{escape(key)}" class="{classes(*names)}" tabindex="-1">'
        f"<title>{escape(title)}</title>"
        f'<circle class="halo" cx="{x}" cy="{y}" r="10"/>'
        f'<circle class="core" cx="{x}" cy="{y}" r="{number(DOT)}"/></a>'
    )


def label_places(place, name: str) -> list[tuple]:
    """The places a name can stand at its dot, each with the box it covers and
    whether it needs a thin line to its dot.

    First right or left beside the dot, then above and below it, then further
    out, a line higher or lower, with a thin line. Far west the name looks for
    room on the left first, over the sea, and far east too.
    """
    x, y = place
    width = LETTER * len(name)
    seaward = x < LEFT + SHIFT + MAP_WIDTH * 0.3 or x > LEFT + SHIFT + MAP_WIDTH * 0.72
    sides = (-1, 1) if seaward else (1, -1)
    places = []
    for side, away, dy in [(side, 8, 0) for side in sides] + [
        (side, away, dy)
        for away in (30, 52)
        for dy in (0, -13, 13, -26, 26)
        for side in sides
    ]:
        text_x = x + side * away
        left = text_x if side > 0 else text_x - width
        box = (left - 2, y + dy - 7, left + width + 2, y + dy + 7)
        anchor = "start" if side > 0 else "end"
        places.append((text_x, y + dy + 4, anchor, box, away > 8))
        if away == 8 and side == sides[1]:
            for dy in (-12, 16):
                box = (x - width / 2 - 2, y + dy - 11, x + width / 2 + 2, y + dy + 3)
                places.append((x, y + dy, "middle", box, False))
    return places


def overlaps(box, other) -> bool:
    return not (
        box[2] <= other[0]
        or other[2] <= box[0]
        or box[3] <= other[1]
        or other[3] <= box[1]
    )


def label_spots(named: list[str], others: list[str], places, names) -> dict:
    """Where the name of each company stands.

    The companies with the most deals come first, then every other name,
    which shows only with a selection. Each name stands at the first of its
    places that covers no name placed before it and no dot of the companies
    with the most deals; if there is none, beside its dot.
    """
    dots = [
        (places[k][0] - DOT, places[k][1] - DOT, places[k][0] + DOT, places[k][1] + DOT)
        for k in named
    ]
    chosen: dict[str, tuple] = {}
    for key in [*named, *others]:
        options = label_places(places[key], names[key])
        taken = [option[3] for option in chosen.values()] + dots
        free = [o for o in options if not any(overlaps(o[3], box) for box in taken)]
        chosen[key] = (free or options)[0]
    return chosen


def label_part(key, place, name, belongs, spot, named: bool) -> str:
    """The name of a company, shown while it, a partner or one of its deals is
    selected, and always for the companies with the most deals. A name that
    stands away from its dot has a thin line to it."""
    x, y, anchor, _, leader = spot
    names = ["label", "named" if named else "", "is-" + key]
    names += ["of-" + part for part in belongs]
    end = "" if anchor == "start" else f' text-anchor="{anchor}"'
    line = ""
    if leader:
        side = 1 if anchor == "start" else -1
        dot_x, dot_y = place
        line = (
            f'<path class="leader" d="M{number(dot_x + side * (DOT + 1.5))} '
            f'{number(dot_y)}L{number(x - side * 3)} {number(y - 4)}"/>'
        )
    return (
        f'<g class="{classes(*names)}">{line}'
        f'<text x="{number(x)}" y="{number(y)}"{end}>{escape(name)}</text></g>'
    )


def world_svg(
    keys: list[str],
    floor_of: dict[str, str],
    names: dict[str, str],
    wires: list[dict],
    deals_of: dict[str, list[str]],
    seats: dict[str, dict],
) -> list[str]:
    """The whole picture."""
    floors = floor_list(keys, floor_of)
    index_of = {floor: index for index, (floor, _) in enumerate(floors)}
    counterparts: dict[str, set[str]] = {key: set() for key in keys}
    deals_in = {key: 0 for key in keys}
    for wire in wires:
        counterparts[wire["payer"]].add(wire["receiver"])
        counterparts[wire["receiver"]].add(wire["payer"])
        deals_in[wire["payer"]] += 1
        deals_in[wire["receiver"]] += 1
    places = all_places(floors, keys, floor_of, seats, deals_in)
    rings = land_rings()
    width, height = size(len(floors))
    flows = flows_of(wires, floors)
    flows_at: dict[str, list[str]] = {key: [] for key in keys}
    flows_on: dict[str, list[str]] = {floor: [] for floor, _ in floors}
    for pair, flow in flows.items():
        for key in sorted({w["payer"] for w in flow} | {w["receiver"] for w in flow}):
            flows_at[key].append(flow_id(*pair))
        for floor in dict.fromkeys(pair):
            flows_on[floor].append(flow_id(*pair))
    named = sorted(
        (key for key in keys if deals_in[key] >= NAMED_FROM),
        key=lambda key: (-deals_in[key], key),
    )
    others = sorted(
        (key for key in keys if key not in named), key=lambda k: (-deals_in[k], k)
    )
    spots = label_spots(named, others, places, names)
    lines = [
        (
            f'<svg class="stack world" viewBox="0 0 {number(width)} {number(height)}" '
            'role="group" aria-labelledby="stack-title">'
        ),
        (
            f'<title id="stack-title">The AI stack as {len(floors)} maps of the '
            f"world: {len(keys)} companies at their seats, and {len(wires)} deals "
            "between two of them</title>"
        ),
        "<defs>",
        '<linearGradient id="sea" x1="0.5" y1="0" x2="0.5" y2="1">',
        '<stop offset="0" stop-color="#1B1A17"/>',
        '<stop offset="1" stop-color="#201F1B"/>',
        "</linearGradient>",
        '<radialGradient id="lift" cx="0.5" cy="0.6" r="0.7">',
        '<stop offset="0" stop-color="#F2A83E" stop-opacity="0.12"/>',
        '<stop offset="1" stop-color="#F2A83E" stop-opacity="0.02"/>',
        "</radialGradient>",
        *(
            f'<clipPath id="edge-{floor}"><polygon points="{points_text(sheet(index))}"/>'
            "</clipPath>"
            for index, (floor, _) in enumerate(floors)
        ),
        "</defs>",
        '<g class="floors">',
    ]
    for floor, name in reversed(floors):
        on = [key for key in keys if floor_of.get(key, UNPLACED) == floor]
        unseated = sum(key not in seats for key in on)
        lines += floor_part(
            index_of[floor],
            floor,
            name,
            len(on),
            unseated,
            flows_on[floor],
            land_path(rings, index_of[floor]),
        )
    lines += ["</g>", '<g class="wires">']
    for wire in wires:
        same = wire["payer_floor"] == wire["receiver_floor"]
        lines += wire_part(wire, places[wire["payer"]], places[wire["receiver"]], same)
    lines += ["</g>", '<g class="dots">']
    for key in sorted(keys):
        floor = floor_of.get(key, UNPLACED)
        belongs = sorted(counterparts[key]) + deals_of.get(key, []) + flows_at[key]
        seat = seats[key]["place"] if key in seats else "no seat yet"
        lines.append(
            dot_part(key, places[key], f"{names[key]}, {seat}", floor, belongs)
        )
    lines += ["</g>", '<g class="labels" aria-hidden="true">']
    for key in sorted(keys):
        belongs = sorted(counterparts[key]) + deals_of.get(key, [])
        if key in named:
            belongs += [*flows_at[key], "floor-" + floor_of.get(key, UNPLACED)]
        lines.append(
            label_part(key, places[key], names[key], belongs, spots[key], key in named)
        )
    lines += ["</g>", "</svg>"]
    return lines
