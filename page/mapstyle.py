"""The style of the map of the start page: OpenStreetMap in look B.

Spec 016. MapLibre draws the map from page/site/map/world.pmtiles, the
basemap of Protomaps cut to zoom 6 (docs/map.md). This style says what it
draws and in which colours: land, water, borders, large roads and the names
of countries, states, cities and seas. Everything else in the file stays
undrawn. The companies and the lines between them are not part of it: the
script adds them from the data of the page.

Every address in the style is relative to the page, so the browser asks only
the site itself for the parts of the map and for the letters of the names.
A name is shown in English, or as written where it is in the Latin script;
the letters of these names lie in GLYPH_RANGES, which the site serves.
"""

MAP_FOLDER = "map"
TILES = f"{MAP_FOLDER}/world.pmtiles"
FONTS = f"{MAP_FOLDER}/fonts"
REGULAR = "Noto Sans Regular"
MEDIUM = "Noto Sans Medium"
# The ranges of letters the site serves, as the names in the map file and of
# the companies need them (docs/map.md, "The letters of the names")
GLYPH_RANGES = ["0-255", "256-511", "512-767", "7680-7935", "8192-8447"]
SOURCE = "osm"
# The layers of the map file that the style draws
BASEMAP_LAYERS = {"earth", "landcover", "water", "boundaries", "roads", "places"}
ATTRIBUTION = "© OpenStreetMap contributors"
COPYRIGHT = "https://www.openstreetmap.org/copyright"
PROTOMAPS = "https://protomaps.com"

# The colours of look B for the map
WATER = "#101112"
LAND = "#1E1D1A"
COAST = "#2B2925"
ICE = "#24231F"
TOWN = "#25231F"
BORDER = "#4A463F"
STATE = "#34322D"
ROAD = "#36332E"
SMALL_ROAD = "#2C2A26"
COUNTRY_NAME = "#8A8478"
STATE_NAME = "#5E5A52"
CITY_NAME = "#A29C8F"
SEA_NAME = "#4B5157"
HALO = "#151412"

# A name in English, or else as written where it is in the Latin script
NAME = [
    "coalesce",
    ["get", "name:en"],
    ["case", ["==", ["get", "script"], "Latin"], ["get", "name"], ""],
]


def by_zoom(*stops: float) -> list:
    """A value that grows in a straight line between zoom levels: zoom, value,
    zoom, value and so on."""
    return ["interpolate", ["linear"], ["zoom"], *stops]


def line(
    layer_id: str, source_layer: str, test: list, color: str, width, **more
) -> dict:
    layer = {
        "id": layer_id,
        "type": "line",
        "source": SOURCE,
        "source-layer": source_layer,
        "filter": test,
        "layout": {"line-cap": "round", "line-join": "round"},
        "paint": {"line-color": color, "line-width": width},
    }
    layer["paint"].update(more.pop("paint", {}))
    layer.update(more)
    return layer


def label(
    layer_id: str, source_layer: str, test: list, font: str, size, color: str, **more
) -> dict:
    layout = {
        "text-field": NAME,
        "text-font": [font],
        "text-size": size,
        "text-max-width": 8,
        "symbol-sort-key": ["coalesce", ["get", "sort_key"], ["get", "min_zoom"], 99],
    }
    layout.update(more.pop("layout", {}))
    layer = {
        "id": layer_id,
        "type": "symbol",
        "source": SOURCE,
        "source-layer": source_layer,
        "filter": test,
        "layout": layout,
        "paint": {"text-color": color, "text-halo-color": HALO, "text-halo-width": 1.2},
    }
    layer.update(more)
    return layer


def is_kind(*kinds: str) -> list:
    """A feature of one of these kinds, such as "country" or "sea"."""
    return ["in", ["get", "kind"], ["literal", list(kinds)]]


def map_style() -> dict:
    """The style of the map, as MapLibre reads it."""
    shown_from = ["<=", ["coalesce", ["get", "min_zoom"], 0], ["+", ["zoom"], 1]]
    layers = [
        {"id": "water", "type": "background", "paint": {"background-color": WATER}},
        {
            "id": "earth",
            "type": "fill",
            "source": SOURCE,
            "source-layer": "earth",
            "paint": {"fill-color": LAND},
        },
        {
            "id": "ice-and-towns",
            "type": "fill",
            "source": SOURCE,
            "source-layer": "landcover",
            "filter": is_kind("glacier", "urban_area"),
            "paint": {
                "fill-color": ["match", ["get", "kind"], "glacier", ICE, TOWN],
            },
        },
        {
            "id": "lakes",
            "type": "fill",
            "source": SOURCE,
            "source-layer": "water",
            "filter": [
                "all",
                ["==", ["geometry-type"], "Polygon"],
                ["!=", ["get", "kind"], "reef"],
            ],
            "paint": {"fill-color": WATER},
        },
        line(
            "coast",
            "earth",
            ["==", ["geometry-type"], "Polygon"],
            COAST,
            by_zoom(0, 0.4, 6, 0.8),
        ),
        line(
            "states",
            "boundaries",
            ["==", ["get", "kind"], "region"],
            STATE,
            by_zoom(3, 0.4, 6, 0.8),
            minzoom=3,
            paint={"line-dasharray": [2, 2]},
        ),
        line(
            "small-roads",
            "roads",
            ["==", ["get", "kind"], "major_road"],
            SMALL_ROAD,
            by_zoom(5, 0.3, 8, 1),
        ),
        line(
            "roads",
            "roads",
            ["==", ["get", "kind"], "highway"],
            ROAD,
            by_zoom(3, 0.3, 6, 0.9, 9, 2),
        ),
        line(
            "borders",
            "boundaries",
            [
                "all",
                is_kind("country", "unrecognized_country"),
                ["!=", ["get", "disputed"], True],
            ],
            BORDER,
            by_zoom(0, 0.5, 6, 1.1),
        ),
        line(
            "disputed-borders",
            "boundaries",
            ["==", ["get", "disputed"], True],
            BORDER,
            by_zoom(0, 0.5, 6, 1.1),
            paint={"line-dasharray": [2, 2]},
        ),
        label(
            "seas",
            "water",
            ["all", ["==", ["geometry-type"], "Point"], is_kind("ocean", "sea")],
            REGULAR,
            by_zoom(1, 10, 6, 13),
            SEA_NAME,
            layout={"text-letter-spacing": 0.2, "text-max-width": 6},
        ),
        label(
            "states-names",
            "places",
            ["all", ["==", ["get", "kind"], "region"], shown_from],
            REGULAR,
            by_zoom(3, 9.5, 6, 11),
            STATE_NAME,
            minzoom=3,
            layout={"text-transform": "uppercase", "text-letter-spacing": 0.1},
        ),
        label(
            "cities",
            "places",
            ["all", ["==", ["get", "kind"], "locality"], shown_from],
            REGULAR,
            by_zoom(2, 10.5, 6, 12.5, 9, 14),
            CITY_NAME,
            minzoom=2,
        ),
        label(
            "countries",
            "places",
            ["==", ["get", "kind"], "country"],
            MEDIUM,
            by_zoom(1, 9.5, 6, 13),
            COUNTRY_NAME,
            layout={"text-transform": "uppercase", "text-letter-spacing": 0.12},
        ),
    ]
    return {
        "version": 8,
        "name": "AI Money Wire, look B",
        "glyphs": FONTS + "/{fontstack}/{range}.pbf",
        "sources": {
            SOURCE: {
                "type": "vector",
                "url": "pmtiles://" + TILES,
                "attribution": ATTRIBUTION,
            }
        },
        "layers": layers,
    }
