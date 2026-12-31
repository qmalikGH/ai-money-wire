"""The tables of the database, for Python (spec 014).

The same tables as in database/migrations/: their names, their columns in the
order of the files they replace, the type of each column, the columns that
name a row, and the order in which a program gets the rows. A test checks
this file against the migrations.

Every value goes in and out as text, as in the files: an empty value is "",
a number is written as the files write it. "text_of" turns a value into that
text, whether it comes from a program or from the database, so the two can be
compared.
"""

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal

# The types of the columns, and the type each has in the migrations. "int"
# stands for both "integer" and "bigint"
TYPES = {
    "text": ("text",),
    "int": ("integer", "bigint"),
    "decimal": ("numeric",),
    "date": ("date",),
    "time": ("timestamptz",),
    "json": ("jsonb",),
}


@dataclass(frozen=True)
class Table:
    name: str
    columns: tuple[str, ...]
    # The columns that are not text, with their type
    types: dict[str, str] = field(default_factory=dict)
    # The columns that name a row. A log has none: rows are only added, and
    # a program never writes it whole
    key: tuple[str, ...] = ()
    # The columns a program gets the rows sorted by, as text. Empty: in the
    # order they were written, which the column "id" of the table keeps
    order: tuple[str, ...] = ()
    # True if the rows are sorted from the last to the first
    reverse: bool = False
    # The files this table replaces (spec 014, "The tables, and the files
    # they replace")
    files: tuple[str, ...] = ()

    def type_of(self, column: str) -> str:
        return self.types.get(column, "text")

    @property
    def is_log(self) -> bool:
        return not self.key

    @property
    def in_writing_order(self) -> bool:
        return not self.order


RUN_LOG = {
    "listed": "int",
    "answered": "int",
    "failed": "int",
    "sec_requests": "int",
    "tokens_in": "int",
    "tokens_out": "int",
    "cost": "decimal",
}
NAME_CHECK_COLUMNS = (
    "run",
    "accession",
    "model",
    "instructions",
    "verdict",
    "tokens_in",
    "tokens_out",
    "cost",
)
NAME_CHECK_TYPES = {"tokens_in": "int", "tokens_out": "int", "cost": "decimal"}
RUN_COLUMNS = (
    "run",
    "filings",
    "model",
    "listed",
    "answered",
    "failed",
    "sec_requests",
    "tokens_in",
    "tokens_out",
    "cost",
    "note",
)
FIELD_COLUMNS = (
    "accession",
    "model",
    "instructions",
    "state",
    "reason",
    *(
        f"{name}{part}"
        for name in ("other_party", "who_pays", "kind")
        for part in ("", "_quote", "_document", "_check")
    ),
    "amount_stated",
    "amount",
    "amount_unit",
    "amount_quote",
    "amount_document",
    "amount_check",
    "status",
    "status_quote",
    "status_document",
    "status_check",
    "further_agreements",
    "tokens_in",
    "tokens_out",
)

# In the order in which rows must be written: a table comes after the tables
# its rows name. They are deleted in the opposite order
TABLES = (
    Table(
        "filings",
        (
            "day",
            "accession",
            "form",
            "cik",
            "company",
            "status",
            "reason",
            "documents",
            "characters",
            "main_characters",
        ),
        types={
            "day": "date",
            "cik": "int",
            "characters": "int",
            "main_characters": "int",
        },
        key=("accession",),
        order=("day", "accession"),
        files=("collector/data/filings-2026-12.csv",),
    ),
    Table(
        "listed_days",
        ("day", "forms"),
        types={"day": "date"},
        key=("day",),
        order=("day",),
        files=("collector/data/listed-days.csv",),
    ),
    Table(
        "collector_runs",
        ("run", "day", "listed", "fetched", "failed", "requests", "note"),
        types={
            "day": "date",
            "listed": "int",
            "fetched": "int",
            "failed": "int",
            "requests": "int",
        },
        key=("run",),
        files=("collector/data/runs.csv",),
    ),
    Table(
        "answers",
        (
            "accession",
            "model",
            "instructions",
            "status",
            "reason",
            "label",
            "quote",
            "document",
            "quote_check",
            "tokens_in",
            "tokens_out",
        ),
        types={"tokens_in": "int", "tokens_out": "int"},
        key=("accession", "model", "instructions"),
        order=("accession", "model", "instructions"),
        files=("extraction/data/answers-2026-12.csv",),
    ),
    Table(
        "answer_runs",
        RUN_COLUMNS,
        types=RUN_LOG,
        key=("run",),
        files=("extraction/data/runs.csv",),
    ),
    Table(
        "name_checks",
        NAME_CHECK_COLUMNS,
        types=NAME_CHECK_TYPES,
        files=("extraction/data/name-checks.csv",),
    ),
    Table(
        "pending_batches",
        ("model", "filings", "note"),
        types={"note": "json"},
        key=("model", "filings"),
        order=("model", "filings"),
    ),
    Table(
        "fields",
        FIELD_COLUMNS,
        types={"amount": "decimal", "tokens_in": "int", "tokens_out": "int"},
        key=("accession",),
        order=("accession",),
        files=("fields/data/fields-2026-12.csv",),
    ),
    Table(
        "field_runs",
        RUN_COLUMNS,
        types=RUN_LOG,
        key=("run",),
        files=("fields/data/runs.csv",),
    ),
    Table(
        "field_name_checks",
        NAME_CHECK_COLUMNS,
        types=NAME_CHECK_TYPES,
        files=("fields/data/name-checks.csv",),
    ),
    Table(
        "companies",
        ("name", "key", "shown", "by"),
        key=("name",),
        files=("deals/data/companies.csv",),
    ),
    Table(
        "deals",
        ("deal", "companies", "filings", "first_day", "last_day"),
        types={"filings": "int", "first_day": "date", "last_day": "date"},
        key=("deal",),
        order=("first_day", "deal"),
        files=("deals/data/deals.csv",),
    ),
    Table(
        "deal_filings",
        ("deal", "accession", "day", "filer", "other_party"),
        types={"day": "date"},
        key=("accession",),
        order=("day", "accession"),
        files=("deals/data/deal-filings.csv",),
    ),
    Table(
        "earlier_names",
        ("value", "names"),
        key=("value",),
        order=("value",),
        files=("deals/data/earlier-names.csv",),
    ),
    Table(
        "earlier_deals",
        (
            "deal",
            "list",
            "announced",
            "provider",
            "buyer",
            "financiers",
            "kind",
            "amount_usd",
            "status",
            "also_in",
            "sec_sources",
        ),
        types={"announced": "date", "amount_usd": "int"},
        key=("deal",),
        order=("announced", "deal"),
        reverse=True,
        files=("earlier/data/deals.csv",),
    ),
    Table(
        "daily_runs",
        (
            "run",
            "started_by",
            "first_day",
            "last_day",
            "fetched",
            "answered",
            "new_rows",
            "new_deals",
            "joined_deals",
            "failed",
            "sec_requests",
            "cost",
            "cost_8k",
            "cost_6k",
            "cost_10q",
            "outcome",
            "note",
        ),
        types={
            "first_day": "date",
            "last_day": "date",
            "fetched": "int",
            "answered": "int",
            "new_rows": "int",
            "new_deals": "int",
            "joined_deals": "int",
            "failed": "int",
            "sec_requests": "int",
            "cost": "decimal",
            "cost_8k": "decimal",
            "cost_6k": "decimal",
            "cost_10q": "decimal",
        },
        key=("run",),
        files=("daily/data/runs.csv",),
    ),
    Table(
        "sec_requests",
        ("run", "sent_at", "host", "address", "status", "bytes", "sha256"),
        types={"sent_at": "time", "bytes": "int"},
        files=(
            "collector/data/requests-2026-12.csv",
            "extraction/data/requests-2026-12.csv",
            "fields/data/requests.csv",
            "deals/data/requests.csv",
        ),
    ),
    # The lock: at most one row
    Table("writer", ("holder", "since"), types={"since": "time"}),
    # The floor of each company in the AI stack (spec 015). It replaces no
    # file: the rows were written into the database first
    Table(
        "company_floors",
        ("key", "floor", "why", "by"),
        key=("key",),
        order=("key",),
    ),
    # The seat of each company (spec 015, In scope 8). It replaces no file
    Table(
        "company_seats",
        ("key", "city", "region", "country", "postcode", "listed_as", "by", "why"),
        key=("key",),
        order=("key",),
    ),
    # The exchange rates of the amounts in other currencies (spec 025). It
    # replaces no file
    Table(
        "exchange_rates",
        ("day", "currency", "rate_day", "per_euro", "dollars_per_euro"),
        types={
            "day": "date",
            "rate_day": "date",
            "per_euro": "decimal",
            "dollars_per_euro": "decimal",
        },
        key=("day", "currency"),
        order=("day", "currency"),
    ),
)

BY_NAME = {table.name: table for table in TABLES}

# The table of the lock. Only database.store writes it, through its own
# functions (spec 014, In scope 6)
LOCK = BY_NAME["writer"]


def table(name: str) -> Table:
    return BY_NAME[name]


def text_of(kind: str, value) -> str:
    """A value as the text the files hold, from a program or from the database.

    A number is written without a point when it is whole, otherwise in
    Python's shortest form: "0.0" becomes "0", "0.000086" becomes "8.6e-05".
    The value stays the same. A time is written in UTC to the millisecond.
    """
    if value is None or value == "":
        return ""
    if kind == "int":
        return str(int(value))
    if kind == "decimal":
        number = Decimal(str(value))
        if number == number.to_integral_value():
            return str(int(number))
        return repr(float(number))
    if kind == "time":
        moment = datetime.fromisoformat(str(value))
        return moment.astimezone(UTC).isoformat(timespec="milliseconds")
    if kind == "json":
        if isinstance(value, str):
            value = json.loads(value)
        return json.dumps(value, sort_keys=True)
    return str(value)


def text_row(table: Table, row: dict) -> dict[str, str]:
    """A row with every column of the table as text. A missing column is ""."""
    return {
        column: text_of(table.type_of(column), row.get(column))
        for column in table.columns
    }


def sorted_rows(table: Table, rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """The rows in the order a program gets them. A table in writing order keeps theirs."""
    if table.in_writing_order:
        return list(rows)
    return sorted(
        rows,
        key=lambda row: tuple(row[column] for column in table.order),
        reverse=table.reverse,
    )


def key_of(table: Table, row: dict[str, str]) -> tuple[str, ...]:
    return tuple(row[column] for column in table.key)
