"""The floors of the AI stack and the seats of the companies, as the start page
reads them.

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
