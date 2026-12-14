"""The public lists that put a company's seat on the map (spec 015, In scope 8).

    python -m page.places make FOLDER   writes the reduced lists into page/geo/
                                        from the files downloaded into FOLDER

The rule is docs/seats.md. The three lists are in the public domain, and each
was downloaded once:

- page/geo/zip_points.csv: the inner point of each ZIP Code Tabulation Area of
  the United States, from the Census Bureau's Gazetteer file of 2024,
  2024_Gaz_zcta_national.txt
- page/geo/places.csv: the populated places of Natural Earth 5.1.2 at 1:10
  million, ne_10m_populated_places_simple.geojson, the largest first
- page/geo/land.json: the land of Natural Earth 5.1.2 at 1:110 million,
  ne_110m_land.geojson, without Antarctica

Every latitude and longitude is rounded to 0.01 degree, about a kilometre. On
the map one unit is about 0.55 degree, so the rounding cannot be seen.

point_of() turns a row of the table company_seats into a point:

0. Where Claude named a place of the lists in the column listed_as, that place.
1. In the United States, the postcode: the inner point of its ZIP area, or, for
   a postcode that is no ZIP area, such as one of a post office box, the mean
   of the areas with the same first three digits.
2. Elsewhere, and in the United States without a postcode: the place of
   Natural Earth with the city's name in the seat's country, the largest if
   there are several.
3. Otherwise no point: the company stands under "No seat yet".
"""

import csv
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

GEO_FOLDER = Path(__file__).parent / "geo"
ZIP_POINTS = GEO_FOLDER / "zip_points.csv"
PLACES = GEO_FOLDER / "places.csv"
LAND = GEO_FOLDER / "land.json"

# The downloaded files, by their names at the Census Bureau and Natural Earth
CENSUS_FILE = "2024_Gaz_zcta_national.txt"
PLACES_FILE = "ne_10m_populated_places_simple.geojson"
LAND_FILE = "ne_110m_land.geojson"

# The United States as Natural Earth names them, and as the page writes them
UNITED_STATES = "United States of America"
UNITED_STATES_SHORT = "United States"
# A seat in the United States has the two letters of its state as its region.
# The SEC's codes for other countries and for the provinces of Canada hold a
# digit, such as "L3" for Israel or "A6" for Ontario.
US_STATE = re.compile(r"[A-Z]{2}")
# Where the SEC names a country differently from Natural Earth
SEC_COUNTRY_NAMES = {
    "KOREA, REPUBLIC OF": "South Korea",
    "TAIWAN, PROVINCE OF CHINA": "Taiwan",
    "HONG KONG": "Hong Kong S.A.R.",
    "RUSSIAN FEDERATION": "Russia",
    "VIET NAM": "Vietnam",
    "UNITED STATES": UNITED_STATES,
}


# Reading the downloads and writing the reduced lists


def rounded(value: float) -> float:
    return round(float(value), 2)


def zip_rows(census_text: str) -> list[tuple[str, float, float]]:
    """The postcode and inner point of each ZIP area of the Gazetteer file."""
    lines = census_text.splitlines()
    header = [name.strip() for name in lines[0].split("\t")]
    code, lat, lon = (header.index(name) for name in ("GEOID", "INTPTLAT", "INTPTLONG"))
    rows = []
    for line in lines[1:]:
        if not line.strip():
            continue
        fields = [field.strip() for field in line.split("\t")]
        rows.append((fields[code], rounded(fields[lat]), rounded(fields[lon])))
    return sorted(rows)


def place_rows(geojson: dict) -> list[tuple[str, str, float, float]]:
    """The name, country, latitude and longitude of each populated place, the
    largest first, so that the first of two places of one name is the larger."""
    places = sorted(
        geojson["features"],
        key=lambda place: (
            -place["properties"]["pop_max"],
            place["properties"]["nameascii"],
        ),
    )
    return [
        (
            place["properties"]["nameascii"],
            place["properties"]["adm0name"],
            rounded(place["properties"]["latitude"]),
            rounded(place["properties"]["longitude"]),
        )
        for place in places
    ]


def land_rings(geojson: dict) -> list[list[list[float]]]:
    """Every ring of the land as longitude and latitude, without Antarctica.
    A ring inside another, such as the Caspian Sea, is a hole in it."""
    rings = []
    for land in geojson["features"]:
        outer = land["geometry"]["coordinates"][0]
        if max(lat for _, lat in outer) < -60:
            continue
        for ring in land["geometry"]["coordinates"]:
            rings.append([[rounded(lon), rounded(lat)] for lon, lat in ring])
    return rings


def make(folder: Path) -> None:
    """Writes the three reduced lists into page/geo/."""
    GEO_FOLDER.mkdir(exist_ok=True)
    census = (folder / CENSUS_FILE).read_text(encoding="utf-8")
    with ZIP_POINTS.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["zip", "lat", "lon"])
        writer.writerows(zip_rows(census))
    places = json.loads((folder / PLACES_FILE).read_text(encoding="utf-8"))
    with PLACES.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["name", "country", "lat", "lon"])
        writer.writerows(place_rows(places))
    land = json.loads((folder / LAND_FILE).read_text(encoding="utf-8"))
    LAND.write_text(
        json.dumps(land_rings(land), separators=(",", ":")) + "\n", encoding="utf-8"
    )


# From a seat to a point


@dataclass
class Lists:
    """The reduced lists, read once."""

    zips: dict[str, tuple[float, float]]
    prefixes: dict[str, tuple[float, float]]
    places: dict[tuple[str, str], tuple[float, float]]


def read_lists(zip_path: Path = ZIP_POINTS, places_path: Path = PLACES) -> Lists:
    with zip_path.open(newline="", encoding="utf-8") as file:
        zips = {
            row["zip"]: (float(row["lat"]), float(row["lon"]))
            for row in csv.DictReader(file)
        }
    by_prefix: dict[str, list[tuple[float, float]]] = {}
    for code, point in zips.items():
        by_prefix.setdefault(code[:3], []).append(point)
    prefixes = {
        prefix: (
            sum(lat for lat, _ in points) / len(points),
            sum(lon for _, lon in points) / len(points),
        )
        for prefix, points in by_prefix.items()
    }
    places: dict[tuple[str, str], tuple[float, float]] = {}
    with places_path.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            name = (row["name"].lower(), row["country"].lower())
            # The largest comes first and keeps the name
            places.setdefault(name, (float(row["lat"]), float(row["lon"])))
    return Lists(zips, prefixes, places)


def country_of(seat: dict) -> str:
    """The country of a seat, as Natural Earth names it."""
    if US_STATE.fullmatch(seat["region"]):
        return UNITED_STATES
    name = seat["country"].strip()
    if name.upper().endswith(", CANADA"):
        return "Canada"
    if name.upper() in SEC_COUNTRY_NAMES:
        return SEC_COUNTRY_NAMES[name.upper()]
    return name.title() if name.isupper() else name


def city_of(seat: dict) -> str:
    """The city of a seat as the page writes it: the SEC writes in capitals."""
    city = seat["city"].strip()
    return city.title() if city.isupper() else city


def seat_text(seat: dict) -> str:
    """The seat in words, such as "Redmond, WA, United States"."""
    country = country_of(seat)
    if country == UNITED_STATES:
        return ", ".join(
            part
            for part in (city_of(seat), seat["region"], UNITED_STATES_SHORT)
            if part
        )
    city = city_of(seat)
    # Singapore and Hong Kong are a city and a country at once
    if city and country.startswith(city):
        return city
    return ", ".join(part for part in (city, country) if part)


def point_of(seat: dict, lists: Lists) -> tuple[float, float, str] | None:
    """The latitude and longitude of a seat, and from which list it comes,
    or None when no list places it (docs/seats.md, "From a seat to a point")."""
    country = country_of(seat)
    if seat.get("listed_as"):
        place = lists.places.get((seat["listed_as"].lower(), country.lower()))
        return (*place, f"place {seat['listed_as']}, {country}") if place else None
    code = re.sub(r"\D", "", seat["postcode"])[:5]
    if country == UNITED_STATES and len(code) == 5:
        if code in lists.zips:
            return (*lists.zips[code], f"ZIP area {code}")
        if code[:3] in lists.prefixes:
            return (*lists.prefixes[code[:3]], f"ZIP areas {code[:3]}")
    place = lists.places.get((city_of(seat).lower(), country.lower()))
    if place:
        return (*place, f"place {city_of(seat)}, {country}")
    return None


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] != "make":
        print(__doc__.split("\n\n")[0], file=sys.stderr)
        return 2
    make(Path(argv[2]))
    for path in (ZIP_POINTS, PLACES, LAND):
        print(f"{path}: {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
