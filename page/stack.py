"""The floors of the AI stack and the seats of the companies, as the details
and the report read them.

Until 2026-12-14 this file drew the stack of the start screen of spec 015:
seven floors, each a map of the world. That picture was removed with the
start screen, when the report of page/dashboard.py became the start page.
The seats come from the table company_seats, and page/places.py turns each
into a point with the lists in page/geo/ (docs/seats.md).
"""

from deals.floors import FLOORS, NOT_PLACED
from page.places import Lists, point_of, seat_text

# The key of the floor of companies that Claude has not placed yet
UNPLACED = "unplaced"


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


def floor_list(keys: list[str], floor_of: dict[str, str]) -> list[tuple[str, str]]:
    """The floors from top to bottom, with "Not placed yet" while a key has none."""
    floors = list(FLOORS)
    if any(key not in floor_of for key in keys):
        floors.append((UNPLACED, NOT_PLACED))
    return floors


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
