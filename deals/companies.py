"""One key and one name for each company (spec 012).

A company is written in many ways: "Applied Digital Corp." in the SEC's
index, "Applied Digital Corporation" in a filing, "Applied Digital" in a
public list. The file deals/data/companies.csv holds one row per way of
writing, with the key of the company and the name the page shows for it.

Where a key comes from, in this order:

1. A row of the file. Claude puts a name under its group by hand, for
   example "Amazon Web Services, Inc." under Amazon, and such rows win.
2. The SEC's number of the company (CIK), where the daily index gives it for
   the company that files.
3. A name already in the file that differs only in case, punctuation or a
   legal ending such as "Inc." or "Corp.".
4. The SEC's list of companies with a ticker, where exactly one company of it
   has this name in the same sense.
5. Otherwise a key made from the name itself.

A party that is not named, such as "a developer of frontier AI models", and a
private person, stored as "an individual", get no key: they are no company
the page can name.
"""

import json
import re
from collections.abc import Callable
from pathlib import Path

from collector.files import read_rows, write_rows
from deals.files import (
    BY_CLAUDE,
    BY_INDEX,
    BY_NAME,
    BY_SEC_LIST,
    COMPANY_COLUMNS,
    UNNAMED,
)

# Words that say what kind of company it is, not which one
LEGAL_WORDS = {
    "the",
    "inc",
    "incorporated",
    "corp",
    "corporation",
    "co",
    "company",
    "ltd",
    "limited",
    "llc",
    "lp",
    "plc",
    "ag",
    "sa",
    "nv",
    "pbc",
    "pte",
}
# The first word of a description that names no company
UNNAMED_STARTS = ("a", "an", "certain", "undisclosed", "unnamed", "various")
NOT_STATED = "not stated"


def normalized(name: str) -> str:
    """The name without case, punctuation and legal endings, for comparing.

    "Applied Digital Corp." and "Applied Digital Corporation" both become
    "applieddigital".
    """
    # The SEC adds the state to some names, as in "BANK OF AMERICA CORP /DE/"
    text = re.sub(r"/[a-z]+/?", " ", name.lower().replace("&", " and "))
    words = re.sub(r"[^a-z0-9]+", " ", text).split()
    return "".join(word for word in words if word not in LEGAL_WORDS)


def is_unnamed(name: str) -> bool:
    """True for a party the text does not name, and for a private person."""
    text = name.strip()
    if not text or text.lower() == NOT_STATED:
        return True
    return text.split()[0].lower() in UNNAMED_STARTS


def key_of_cik(cik: str) -> str:
    return f"cik-{int(cik)}"


def key_of_name(name: str) -> str:
    return "name-" + "-".join(re.sub(r"[^a-z0-9]+", " ", name.lower()).split())


def sec_list(body: bytes) -> dict[str, str]:
    """The SEC's list of companies with a ticker, as a key for each name.

    A name that two companies share in the same sense is left out: in doubt,
    no key from the list.
    """
    found: dict[str, set[str]] = {}
    for company in json.loads(body).values():
        found.setdefault(normalized(company["title"]), set()).add(
            key_of_cik(company["cik_str"])
        )
    return {name: keys.pop() for name, keys in found.items() if len(keys) == 1}


def read_companies(path: Path) -> list[dict]:
    return read_rows(path)


def write_companies(rows: list[dict], path: Path) -> None:
    write_rows(rows, path, COMPANY_COLUMNS)


def shown_names(rows: list[dict]) -> dict[str, str]:
    """The one name the page shows for each key.

    The name of a row Claude wrote wins, otherwise the first row of the key.
    """
    shown: dict[str, str] = {}
    for row in rows:
        shown.setdefault(row["key"], row["shown"])
    for row in rows:
        if row["by"] == BY_CLAUDE:
            shown[row["key"]] = row["shown"]
    return shown


def add_names(
    rows: list[dict],
    names: list[tuple[str, str]],
    load_sec_list: Callable[[], dict[str, str]],
) -> list[dict]:
    """The rows of the file with a row for each name it does not hold yet.

    "names" holds each name with the CIK the daily index gives for it, or "".
    The SEC's list is loaded only if a name needs it. Every row of a key gets
    the one name the page shows for it.
    """
    rows = [dict(row) for row in rows]
    by_name = {row["name"]: row for row in rows}
    by_normalized = {}
    for row in rows:
        by_normalized.setdefault(normalized(row["name"]), row["key"])
    listed = None
    for name, cik in names:
        if name in by_name or is_unnamed(name):
            continue
        same = by_normalized.get(normalized(name))
        if cik:
            key, by = key_of_cik(cik), BY_INDEX
            if same and same.startswith("name-"):
                # The company files now: its rows take the SEC's number
                for other in rows:
                    if other["key"] == same and other["by"] != BY_CLAUDE:
                        other["key"] = key
                by_normalized = {
                    k: key if v == same else v for k, v in by_normalized.items()
                }
        elif same:
            key, by = same, BY_NAME
        else:
            if listed is None:
                listed = load_sec_list()
            if normalized(name) in listed:
                key, by = listed[normalized(name)], BY_SEC_LIST
            else:
                key, by = key_of_name(name), BY_NAME
        row = {"name": name, "key": key, "shown": name, "by": by}
        rows.append(row)
        by_name[name] = row
        by_normalized.setdefault(normalized(name), key)
    shown = shown_names(rows)
    for row in rows:
        row["shown"] = shown[row["key"]]
    return rows


def earlier_names(rows: list[dict]) -> dict[str, list[str]]:
    """For each value of the earlier deals, the names of companies it holds.

    A value that names no company holds none.
    """
    return {
        row["value"]: []
        if row["names"] == UNNAMED
        else [name.strip() for name in row["names"].split(";")]
        for row in rows
    }


def shown_of_names(rows: list[dict]) -> dict[str, str]:
    """For each name of the file, the name the page shows for its company."""
    return {row["name"]: row["shown"] for row in rows}


def value_text(value: str, earlier: dict[str, list[str]], shown: dict[str, str]) -> str:
    """A value of an earlier deal with the companies by their names on this site.

    A value that names no company, or one Claude has not read yet, stays in
    the words of its list.
    """
    names = earlier.get(value, [])
    if not names:
        return value
    texts = []
    for name in names:
        text = shown.get(name, name)
        if text not in texts:
            texts.append(text)
    return ", ".join(texts)
