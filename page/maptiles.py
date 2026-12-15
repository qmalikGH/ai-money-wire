"""Read the map file of the start page: what its tiles hold, as text.

Spec 016. page/site/map/world.pmtiles holds the basemap of Protomaps, cut
from OpenStreetMap, as one PMTiles archive of vector tiles (docs/map.md).
Its tiles are compressed, so a search of its bytes finds nothing it holds
and, by chance, things it does not hold. This program opens the archive
and its tiles with Python's standard library, so page.check can search
what the map really holds, and can tell which names the map may show.

The archive: a header of 127 bytes, directories of entries that point to
the tiles, and the tiles, each compressed with gzip
(https://github.com/protomaps/PMTiles/blob/main/spec/v3/spec.md). A tile:
layers of features in the format of Mapbox Vector Tiles, written as
Protocol Buffers (https://github.com/mapbox/vector-tile-spec).
"""

import gzip
import struct
from collections.abc import Iterator
from pathlib import Path

MAGIC = b"PMTiles"
HEADER_SIZE = 127
GZIP = 2
# The kind of a feature in a vector tile
GEOMETRY = {1: "Point", 2: "LineString", 3: "Polygon"}


def varint(data: bytes, at: int) -> tuple[int, int]:
    """A number written in 7-bit groups, and where the next one starts."""
    value, shift = 0, 0
    while True:
        byte = data[at]
        at += 1
        value |= (byte & 0x7F) << shift
        if byte < 0x80:
            return value, at
        shift += 7


def fields(data: bytes) -> Iterator[tuple[int, int | bytes]]:
    """The fields of a message of Protocol Buffers: number and value."""
    at = 0
    while at < len(data):
        key, at = varint(data, at)
        number, wire = key >> 3, key & 7
        if wire == 0:
            value, at = varint(data, at)
        elif wire == 1:
            value, at = data[at : at + 8], at + 8
        elif wire == 2:
            size, at = varint(data, at)
            value, at = data[at : at + size], at + size
        elif wire == 5:
            value, at = data[at : at + 4], at + 4
        else:
            raise ValueError(f"wire type {wire} is not one of a vector tile")
        yield number, value


def header(data: bytes) -> dict:
    """The parts of the header that say where the directories and tiles are."""
    if data[:7] != MAGIC or data[7] != 3:
        raise ValueError("not an archive of PMTiles, version 3")
    numbers = struct.unpack_from("<11Q", data, 8)
    names = [
        "root_offset",
        "root_length",
        "metadata_offset",
        "metadata_length",
        "leaves_offset",
        "leaves_length",
        "tiles_offset",
        "tiles_length",
        "addressed_tiles",
        "tile_entries",
        "tile_contents",
    ]
    head = dict(zip(names, numbers))
    head["internal_compression"] = data[97]
    head["tile_compression"] = data[98]
    head["min_zoom"], head["max_zoom"] = data[100], data[101]
    if head["internal_compression"] != GZIP or head["tile_compression"] != GZIP:
        raise ValueError("this reader opens only parts compressed with gzip")
    return head


def directory(packed: bytes) -> list[tuple[int, int, int]]:
    """The entries of a directory: run length, offset and length. An entry with
    a run length of 0 points to a directory of leaves."""
    data = gzip.decompress(packed)
    count, at = varint(data, 0)
    columns = []
    for _ in range(4):
        column = []
        for _ in range(count):
            value, at = varint(data, at)
            column.append(value)
        columns.append(column)
    _, runs, lengths, offsets = columns
    entries = []
    for place in range(count):
        if place > 0 and offsets[place] == 0:
            offset = entries[-1][1] + entries[-1][2]
        else:
            offset = offsets[place] - 1
        entries.append((runs[place], offset, lengths[place]))
    return entries


def tile_places(data: bytes, head: dict) -> list[tuple[int, int]]:
    """Where each tile lies in the part of the tiles: offset and length, each
    once, though one tile can stand for many squares of the map."""
    places = set()
    pending = [(head["root_offset"], head["root_length"])]
    while pending:
        offset, length = pending.pop()
        for run, at, size in directory(data[offset : offset + length]):
            if run == 0:
                pending.append((head["leaves_offset"] + at, size))
            else:
                places.add((at, size))
    return sorted(places)


def value_of(packed: bytes) -> str | float | int | bool:
    """A value of a feature: text, number or truth."""
    for number, value in fields(packed):
        if number == 1:
            return bytes(value).decode("utf-8")
        if number == 2:
            return struct.unpack("<f", value)[0]
        if number == 3:
            return struct.unpack("<d", value)[0]
        if number in (4, 5):
            return value
        if number == 6:
            return (value >> 1) ^ -(value & 1)
        if number == 7:
            return bool(value)
    raise ValueError("a value without a type")


def layer_features(packed: bytes) -> Iterator[tuple[str, str, dict]]:
    """The features of one layer of a tile: layer, kind and properties."""
    name, keys, values, features = "", [], [], []
    for number, value in fields(packed):
        if number == 1:
            name = bytes(value).decode("utf-8")
        elif number == 2:
            features.append(value)
        elif number == 3:
            keys.append(bytes(value).decode("utf-8"))
        elif number == 4:
            values.append(value_of(value))
    for feature in features:
        kind, tags = "", []
        for number, value in fields(feature):
            if number == 2:
                at = 0
                while at < len(value):
                    tag, at = varint(value, at)
                    tags.append(tag)
            elif number == 3:
                kind = GEOMETRY.get(value, "")
        properties = {keys[k]: values[v] for k, v in zip(tags[::2], tags[1::2])}
        yield name, kind, properties


def features(path: Path) -> Iterator[tuple[str, str, dict]]:
    """Every feature of every tile of the archive: layer, kind and properties.
    A feature that runs over several tiles comes once from each."""
    data = path.read_bytes()
    head = header(data)
    start = head["tiles_offset"]
    for offset, length in tile_places(data, head):
        tile = gzip.decompress(data[start + offset : start + offset + length])
        for number, layer in fields(tile):
            if number == 3:
                yield from layer_features(layer)


def metadata(path: Path) -> str:
    """The metadata of the archive, a text in JSON: its name, version,
    attribution and the description of its layers."""
    data = path.read_bytes()
    head = header(data)
    start = head["metadata_offset"]
    return gzip.decompress(data[start : start + head["metadata_length"]]).decode()


def texts(path: Path) -> set[str]:
    """Every name of a property and every text value in the tiles of the
    archive, and its metadata."""
    found = {metadata(path)}
    for _, _, properties in features(path):
        for key, value in properties.items():
            found.add(key)
            if isinstance(value, str):
                found.add(value)
    return found
