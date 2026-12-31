"""What more than one part of the start page needs, and no other file holds.

These functions stood in page/dashboard.py and page/details.py, the programs
of the report of 2026-12-14, until the report was removed (spec 024, part B).
Since spec 025 a deal in another currency counts with its dollars.
"""

import base64
import hashlib
import json

from page.map import is_final


def counts_in_sums(fact: dict) -> bool:
    """A deal counts in the sums when it is final, names who pays whom, and has
    an amount in dollars, stated or converted from another currency (spec
    025). An amount "up to" counts in full."""
    return (
        is_final(fact["status"])
        and fact["payer"] is not None
        and fact["receiver"] is not None
        and fact["usd"] is not None
    )


def crossings(ring: list[tuple[float, float]], lat: float) -> list[float]:
    """The longitudes at which the edges of a ring cross a line of latitude."""
    found = []
    for (lon1, lat1), (lon2, lat2) in zip(ring, ring[1:] + ring[:1]):
        if (lat1 <= lat < lat2) or (lat2 <= lat < lat1):
            found.append(lon1 + (lat - lat1) / (lat2 - lat1) * (lon2 - lon1))
    return sorted(found)


def json_block(data: dict) -> str:
    """The data as JSON that no "<" in a value can end early."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c")


def style_hash(style: str) -> str:
    """The hash with which the Content Security Policy allows the style block."""
    digest = hashlib.sha256(style.encode()).digest()
    return "sha256-" + base64.b64encode(digest).decode()
