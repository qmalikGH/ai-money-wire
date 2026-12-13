"""The one place through which programs read and write the tables (spec 014).

Two kinds of store, with the same functions:

- SupabaseStore: the database at Supabase, through its REST interface over
  HTTPS, with Python's standard library. Its address comes from SUPABASE_URL,
  its key from SUPABASE_SECRET_KEY.
- FolderStore: a folder of CSV files, one per table, named after the table.
  The tests use it, and the copy in data/ is one.

A program gets each table as a list of rows, every value as text, as it got
them from the files (database/tables.py). It writes a table whole with
"replace", or adds rows at the end of a table with "add". "replace" sends
only the rows that changed. It takes several tables at once, so that rows
are written after the rows they name and deleted before them.

A key is never printed, logged or written to a file.
"""

import csv
import json
import os
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote, urlencode

from database.tables import (
    LOCK,
    TABLES,
    Table,
    key_of,
    sorted_rows,
    table,
    text_of,
    text_row,
)

# A lock older than this is left over from a run that stopped, and is taken
# (spec 014, criterion 9)
LOCK_HOURS = 6

# Rows per request. Supabase returns at most 1,000 rows per request unless
# its settings say otherwise; the store counts the rows, so it notices fewer
PAGE_ROWS = 1000
WRITE_ROWS = 500
DELETE_KEYS = 50
TIMEOUT_SECONDS = 60

# Without a key in SUPABASE_SECRET_KEY, a program sends this in its place. In
# a cloud session the proxy puts the key of the environment there. Anywhere
# else Supabase refuses it, and the program stops
STAND_IN_KEY = "proxy-injected"


class StoreError(RuntimeError):
    """The database could not be reached, or refused a request."""


def open_store() -> "SupabaseStore":
    """The database, from SUPABASE_URL and SUPABASE_SECRET_KEY."""
    return SupabaseStore(
        os.environ.get("SUPABASE_URL", ""),
        os.environ.get("SUPABASE_SECRET_KEY", ""),
    )


@contextmanager
def holding_lock(store, program: str):
    """Holds the lock while the program writes, and frees it afterwards.

    Stops with a StoreError if another program holds it (spec 014, In scope 6).
    """
    holder = f"{program}-{datetime.now(UTC):%Y%m%dT%H%M%SZ}"
    if not store.take_lock(holder):
        raise StoreError("another program is writing to the database; nothing was done")
    try:
        yield holder
    finally:
        store.release_lock(holder)


def checked_keys(spec: Table, rows: list[dict[str, str]]) -> None:
    """Stops if two rows have the same key, as the database would."""
    keys = [key_of(spec, row) for row in rows]
    if len(set(keys)) != len(keys):
        raise StoreError(f"{spec.name}: two rows with the same key")


def plan(
    spec: Table, old: list[dict[str, str]], new: list[dict[str, str]]
) -> tuple[list[tuple[str, ...]], list[dict[str, str]], bool]:
    """What "replace" does to one table: the keys to delete, the rows to write,
    and whether the table is emptied and written anew.

    A table in writing order is written anew when its rows would come out in
    another order: the rows it keeps must stay in their order, and new rows
    come after them.
    """
    checked_keys(spec, new)
    old_rows = {key_of(spec, row): row for row in old}
    new_keys = [key_of(spec, row) for row in new]
    if spec.in_writing_order:
        kept = [key for key in old_rows if key in set(new_keys)]
        added = [key for key in new_keys if key not in old_rows]
        if new_keys != kept + added:
            return list(old_rows), list(new), True
    deleted = [key for key in old_rows if key not in set(new_keys)]
    changed = [row for row in new if old_rows.get(key_of(spec, row)) != row]
    return deleted, changed, False


class SupabaseStore:
    def __init__(self, url: str, key: str, send=None):
        if not url.startswith("https://"):
            raise StoreError("SUPABASE_URL is not set to an https:// address")
        self._base = url.rstrip("/") + "/rest/v1/"
        self._key = key or STAND_IN_KEY
        # send(method, address, headers, body) -> (status, headers, body),
        # with the names of the headers in small letters. Tests put in their own
        self._send = send or _send

    # Reading

    def rows(
        self, name: str, at_least: dict[str, str] | None = None
    ) -> list[dict[str, str]]:
        """Every row of a table, page by page, in the order a program gets them.

        With at_least, only the rows whose column holds at least that value,
        for example {"sent_at": "2026-12-12T10:00:00.000+00:00"}.
        """
        spec = table(name)
        order = "id" if spec.in_writing_order else ",".join(spec.key)
        where = [(column, f"gte.{value}") for column, value in (at_least or {}).items()]
        found: list[dict] = []
        total = None
        while total is None or len(found) < total:
            query = [
                ("select", ",".join(spec.columns)),
                *where,
                ("order", order),
                ("limit", str(PAGE_ROWS)),
                ("offset", str(len(found))),
            ]
            _, headers, body = self._request("GET", name, query, prefer="count=exact")
            if total is None:
                total = _row_count(name, headers)
            page = json.loads(body, parse_float=Decimal)
            if not page:
                break
            found += page
        if len(found) < total:
            raise StoreError(f"{name}: read {len(found)} of {total} rows")
        return sorted_rows(spec, [text_row(spec, row) for row in found])

    def description(self) -> dict:
        """What the REST interface says of the tables: their columns, types and keys."""
        _, _, body = self._request("GET", "", [], accept="application/openapi+json")
        return json.loads(body)

    # Writing

    def replace(self, tables: dict[str, list[dict]]) -> None:
        """Writes each table so that it holds these rows and no other."""
        plans = []
        for spec in TABLES:
            if spec.name in tables:
                if spec.is_log:
                    raise StoreError(f"{spec.name} is a log: rows are only added")
                new = [text_row(spec, row) for row in tables[spec.name]]
                plans.append((spec, *plan(spec, self.rows(spec.name), new)))
        for spec, deleted, _, anew in reversed(plans):
            if anew:
                # Supabase refuses a DELETE without a filter
                self._request("DELETE", spec.name, [(spec.key[0], "not.is.null")])
            else:
                for start in range(0, len(deleted), DELETE_KEYS):
                    some = deleted[start : start + DELETE_KEYS]
                    self._request("DELETE", spec.name, [_matching(spec, some)])
        for spec, _, changed, anew in plans:
            self._write(spec, changed, upsert=not anew)

    def add(self, name: str, rows: list[dict]) -> None:
        """Adds rows at the end of a table."""
        spec = table(name)
        self._write(spec, [text_row(spec, row) for row in rows], upsert=False)

    def _write(self, spec: Table, rows: list[dict[str, str]], upsert: bool) -> None:
        query = [("on_conflict", ",".join(spec.key))] if upsert else []
        prefer = (
            "resolution=merge-duplicates,return=minimal" if upsert else "return=minimal"
        )
        for start in range(0, len(rows), WRITE_ROWS):
            body = [_sent(spec, row) for row in rows[start : start + WRITE_ROWS]]
            self._request("POST", spec.name, query, body=body, prefer=prefer)

    # The lock

    def take_lock(self, holder: str, now: datetime | None = None) -> bool:
        """True if this program holds the lock now. A lock left over is taken."""
        now = now or datetime.now(UTC)
        row = {"holder": holder, "since": now.isoformat(timespec="milliseconds")}
        status, _, _ = self._request(
            "POST", LOCK.name, [], body=[row], prefer="return=minimal", allow=(409,)
        )
        if status != 409:
            return True
        _, _, body = self._request("GET", LOCK.name, [("select", "holder,since")])
        held = json.loads(body)
        if not held:
            return False
        since = held[0]["since"]
        if datetime.fromisoformat(since) > now - timedelta(hours=LOCK_HOURS):
            return False
        # Taken only if no other program took it in the meantime
        _, _, body = self._request(
            "PATCH",
            LOCK.name,
            [("since", f"eq.{since}")],
            body=row,
            prefer="return=representation",
        )
        return bool(json.loads(body))

    def release_lock(self, holder: str) -> None:
        self._request("DELETE", LOCK.name, [("holder", f"eq.{holder}")])

    # Requests

    def _request(
        self,
        method: str,
        path: str,
        query: list[tuple[str, str]],
        body=None,
        prefer: str = "",
        allow: tuple[int, ...] = (),
        accept: str = "application/json",
    ) -> tuple[int, dict, bytes]:
        address = self._base + path
        if query:
            address += "?" + urlencode(query, quote_via=quote, safe=",()")
        headers = {"apikey": self._key, "Accept": accept}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if prefer:
            headers["Prefer"] = prefer
        data = json.dumps(body).encode() if body is not None else None
        try:
            status, answer_headers, answer = self._send(method, address, headers, data)
        except (urllib.error.URLError, OSError) as error:
            raise StoreError(f"the database cannot be reached: {error}") from None
        if status >= 400 and status not in allow:
            text = answer[:300].decode("utf-8", "replace")
            raise StoreError(f"the database refused {method} {path}: {status} {text}")
        return status, answer_headers, answer


def _send(
    method: str, address: str, headers: dict, data: bytes | None
) -> tuple[int, dict, bytes]:
    request = urllib.request.Request(address, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as answer:
            found = {name.lower(): value for name, value in answer.headers.items()}
            return answer.status, found, answer.read()
    except urllib.error.HTTPError as error:
        found = {name.lower(): value for name, value in error.headers.items()}
        return error.code, found, error.read()


def _row_count(name: str, headers: dict) -> int:
    """The number of rows of a table, from an answer like "0-999/3054"."""
    count = headers.get("content-range", "").rpartition("/")[2]
    if not count.isdigit():
        raise StoreError(f"{name}: the database did not say how many rows it holds")
    return int(count)


def _sent(spec: Table, row: dict[str, str]) -> dict:
    """A row as the database gets it: "" as null, a note as JSON, all else as text."""
    sent = {}
    for column, value in row.items():
        if value == "":
            sent[column] = None
        elif spec.type_of(column) == "json":
            sent[column] = json.loads(value)
        else:
            sent[column] = value
    return sent


def _quoted(value: str) -> str:
    """A value inside a filter of the REST interface, in double quotes."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _matching(spec: Table, keys: list[tuple[str, ...]]) -> tuple[str, str]:
    """A filter that matches the rows with these keys."""
    if len(spec.key) == 1:
        values = ",".join(_quoted(key[0]) for key in keys)
        return spec.key[0], f"in.({values})"
    each = [
        "and("
        + ",".join(
            f"{column}.eq.{_quoted(value)}"
            for column, value in zip(spec.key, key, strict=True)
        )
        + ")"
        for key in keys
    ]
    return "or", "(" + ",".join(each) + ")"


class FolderStore:
    """A folder of CSV files, one per table, written as the programs wrote theirs."""

    def __init__(self, folder: Path):
        self.folder = Path(folder)

    def path(self, name: str) -> Path:
        return self.folder / f"{name}.csv"

    def rows(
        self, name: str, at_least: dict[str, str] | None = None
    ) -> list[dict[str, str]]:
        spec = table(name)
        path = self.path(name)
        if not path.exists():
            return []
        with path.open(newline="", encoding="utf-8") as file:
            found = [text_row(spec, row) for row in csv.DictReader(file)]
        for column, value in (at_least or {}).items():
            # As text: a time is always written in UTC to the millisecond
            value = text_of(spec.type_of(column), value)
            found = [row for row in found if row[column] >= value]
        return sorted_rows(spec, found)

    def replace(self, tables: dict[str, list[dict]]) -> None:
        for spec in TABLES:
            if spec.name in tables:
                if spec.is_log:
                    raise StoreError(f"{spec.name} is a log: rows are only added")
                new = [text_row(spec, row) for row in tables[spec.name]]
                checked_keys(spec, new)
                self.write(spec.name, new)

    def add(self, name: str, rows: list[dict]) -> None:
        spec = table(name)
        path = self.path(name)
        is_new_file = not path.exists()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=spec.columns, lineterminator="\n")
            if is_new_file:
                writer.writeheader()
            writer.writerows(text_row(spec, row) for row in rows)

    def write(self, name: str, rows: list[dict]) -> None:
        """The whole file, logs too. A side file first, so a stopped run leaves no half file."""
        spec = table(name)
        rows = sorted_rows(spec, [text_row(spec, row) for row in rows])
        path = self.path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        with part.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=spec.columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        part.replace(path)

    def take_lock(self, holder: str, now: datetime | None = None) -> bool:
        now = now or datetime.now(UTC)
        held = self.rows(LOCK.name)
        if held:
            since = datetime.fromisoformat(held[0]["since"])
            if since > now - timedelta(hours=LOCK_HOURS):
                return False
        row = {"holder": holder, "since": now.isoformat(timespec="milliseconds")}
        self.write(LOCK.name, [row])
        return True

    def release_lock(self, holder: str) -> None:
        held = self.rows(LOCK.name)
        if held and held[0]["holder"] == holder:
            self.write(LOCK.name, [])
