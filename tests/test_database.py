"""Tests of package 014: the tables and the store (spec 014).

No test reaches Supabase: the REST interface is a stand-in that records each
request and answers from rows the test gives it.
"""

import json
import re
import subprocess
import urllib.error
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import pytest

from collector import files as collector_files
from collector.files import write_rows
from daily import files as daily_files
from database import check
from database.export import export
from database.load import file_rows, load
from database.store import (
    STAND_IN_KEY,
    FolderStore,
    StoreError,
    SupabaseStore,
    _quoted,
    plan,
)
from database.tables import TABLES, TYPES, table, text_of
from deals import files as deals_files
from earlier import merge
from extraction import files as extraction_files
from extraction import names
from fields import files as fields_files
from source_check import sec_client

REPOSITORY = Path(__file__).parent.parent
MIGRATIONS = REPOSITORY / "database" / "migrations"
URL = "https://example.supabase.co"
KEY = "test-key-not-a-real-one"


# The tables against the migrations


def test_tables_are_those_of_the_migrations():
    migrated, rls = check.migrated_tables()
    assert set(migrated) == {spec.name for spec in TABLES}
    assert rls == set(migrated)
    for spec in TABLES:
        columns = migrated[spec.name]["columns"]
        own = [column for column in columns if column != "id"]
        assert tuple(own) == spec.columns, spec.name
        for column in spec.columns:
            assert columns[column] in TYPES[spec.type_of(column)], (spec.name, column)
        # The column "id" keeps the order of tables in writing order
        assert ("id" in columns) == spec.in_writing_order, spec.name
        primary = migrated[spec.name]["primary"]
        assert primary == (spec.key or ("id",)), spec.name


def test_tables_are_in_the_order_of_their_foreign_keys():
    sql = (MIGRATIONS / "001_tables.sql").read_text()
    position = {spec.name: number for number, spec in enumerate(TABLES)}
    for name, body in re.findall(r"create table (\w+) \((.*?)\n\);", sql, re.DOTALL):
        for named in re.findall(r"references (\w+)", body):
            assert position[named] < position[name], (name, named)


# Values as text


def test_text_of_keeps_the_text_of_the_files():
    assert text_of("int", "3054") == "3054"
    assert text_of("int", 3054) == "3054"
    assert text_of("decimal", "8.6e-05") == "8.6e-05"
    assert text_of("decimal", Decimal("0.000086")) == "8.6e-05"
    assert text_of("decimal", "1.0135") == "1.0135"
    assert text_of("decimal", "2500000000") == "2500000000"
    assert text_of("date", "2026-12-05") == "2026-12-05"
    assert (
        text_of("time", "2026-12-06T16:18:52.35+00:00")
        == "2026-12-06T16:18:52.350+00:00"
    )
    assert (
        text_of("time", "2026-12-06T16:18:52+00:00") == "2026-12-06T16:18:52.000+00:00"
    )
    assert text_of("text", "a, b") == "a, b"
    assert text_of("int", "") == ""
    assert text_of("decimal", None) == ""


def test_a_whole_decimal_loses_its_point_but_not_its_value():
    assert text_of("decimal", "0.0") == "0"
    assert text_of("decimal", 0.0) == "0"
    assert float(text_of("decimal", "0.0")) == 0.0


def test_a_note_is_json_with_sorted_keys():
    assert text_of("json", {"b": 1, "a": [1, 2]}) == '{"a": [1, 2], "b": 1}'
    assert text_of("json", '{"b": 1, "a": 2}') == '{"a": 2, "b": 1}'


def test_a_number_that_is_not_one_is_refused():
    with pytest.raises(ValueError):
        text_of("int", "12.5")


# The plan of a replace


def test_plan_deletes_what_is_gone_and_writes_what_changed():
    spec = table("filings")
    a = filing("a", "2026-12-01")
    b = filing("b", "2026-12-01")
    c = filing("c", "2026-12-02")
    changed_b = dict(b, status="failed")
    deleted, written, anew = plan(spec, [a, b], [changed_b, c])
    assert deleted == [("a",)]
    assert written == [changed_b, c]
    assert not anew


def test_plan_keeps_the_writing_order_or_writes_anew():
    spec = table("companies")
    one, two, three = (company(name) for name in ("One", "Two", "Three"))
    # A new row at the end, a changed one in its place: no rewrite
    changed_one = dict(one, shown="One Inc.")
    deleted, written, anew = plan(spec, [one, two], [changed_one, two, three])
    assert (deleted, written, anew) == ([], [changed_one, three], False)
    # A new row before an old one: the table is written anew
    deleted, written, anew = plan(spec, [one, two], [three, one, two])
    assert anew
    assert deleted == [("One",), ("Two",)]
    assert written == [three, one, two]


def test_plan_refuses_two_rows_with_one_key():
    spec = table("filings")
    with pytest.raises(StoreError):
        plan(spec, [], [filing("a", "2026-12-01"), filing("a", "2026-12-02")])


# A folder of CSV files


def test_folder_store_gives_rows_in_the_order_of_the_files(tmp_path):
    store = FolderStore(tmp_path)
    store.replace(
        {
            "filings": [filing("b", "2026-12-02"), filing("a", "2026-12-02")],
            "companies": [company("Zeta"), company("Alpha")],
        }
    )
    assert [row["accession"] for row in store.rows("filings")] == ["a", "b"]
    # Companies keep the order in which they were written
    assert [row["name"] for row in store.rows("companies")] == ["Zeta", "Alpha"]


def test_folder_store_writes_the_files_as_the_programs_did(tmp_path):
    rows = [
        {"name": 'A "quoted", name', "key": "cik-1", "shown": "A", "by": "index"},
        {"name": "B", "key": "name-b", "shown": "B", "by": "name"},
    ]
    store = FolderStore(tmp_path / "store")
    store.replace({"companies": rows})
    write_rows(rows, tmp_path / "file.csv", ["name", "key", "shown", "by"])
    assert store.path("companies").read_bytes() == (tmp_path / "file.csv").read_bytes()


def test_folder_store_adds_to_a_log_and_refuses_to_replace_it(tmp_path):
    store = FolderStore(tmp_path)
    store.add("sec_requests", [request_row("run-1"), request_row("run-2")])
    store.add("sec_requests", [request_row("run-3")])
    assert [row["run"] for row in store.rows("sec_requests")] == [
        "run-1",
        "run-2",
        "run-3",
    ]
    with pytest.raises(StoreError):
        store.replace({"sec_requests": []})


def test_folder_store_lock(tmp_path):
    store = FolderStore(tmp_path)
    now = datetime(2026, 12, 13, 12, tzinfo=UTC)
    assert store.take_lock("first", now)
    assert not store.take_lock("second", now + timedelta(hours=5))
    # A lock older than six hours is left over and taken
    assert store.take_lock("second", now + timedelta(hours=7))
    store.release_lock("first")
    assert store.rows("writer")[0]["holder"] == "second"
    store.release_lock("second")
    assert store.rows("writer") == []


# The REST interface, with a stand-in


class FakeRest:
    """Answers like Supabase's REST interface, from rows a test gives it."""

    def __init__(self, tables: dict[str, list[dict]] | None = None, page_rows=1000):
        self.tables = tables or {}
        self.page_rows = page_rows
        self.requests = []
        # Answers a test sets for one method and table: (status, body)
        self.answers: dict[tuple[str, str], list[tuple[int, object]]] = {}

    def __call__(self, method, address, headers, data):
        parts = urlsplit(address)
        name = parts.path.rsplit("/", 1)[-1]
        query = dict(parse_qsl(parts.query))
        body = json.loads(data) if data else None
        self.requests.append((method, name, query, body, headers))
        waiting = self.answers.get((method, name))
        if waiting:
            status, answer = waiting.pop(0)
            return status, {}, json.dumps(answer).encode()
        if method == "GET":
            rows = self.tables.get(name, [])
            start = int(query.get("offset", 0))
            page = rows[start : start + min(int(query["limit"]), self.page_rows)]
            end = f"{start}-{start + len(page) - 1}" if page else "*"
            return (
                200,
                {"content-range": f"{end}/{len(rows)}"},
                json.dumps(page).encode(),
            )
        return 201, {}, b""

    def sent(self, method):
        return [
            (name, query, body)
            for m, name, query, body, _ in self.requests
            if m == method
        ]


def test_rows_are_read_page_by_page():
    rows = [filing(f"{number:05}", "2026-12-01") for number in range(2500)]
    rest = FakeRest({"filings": rows})
    store = SupabaseStore(URL, KEY, send=rest)
    assert store.rows("filings") == rows
    offsets = [query["offset"] for _, query, _ in rest.sent("GET")]
    assert offsets == ["0", "1000", "2000"]
    _, query, _ = rest.sent("GET")[0]
    assert query["select"] == ",".join(table("filings").columns)
    assert query["order"] == "accession"


def test_rows_continue_when_the_database_gives_smaller_pages():
    rows = [filing(f"{number:05}", "2026-12-01") for number in range(25)]
    rest = FakeRest({"filings": rows}, page_rows=10)
    assert len(SupabaseStore(URL, KEY, send=rest).rows("filings")) == 25


def test_a_table_in_writing_order_is_read_by_its_id():
    rest = FakeRest({"companies": [company("Zeta"), company("Alpha")]})
    names = [
        row["name"] for row in SupabaseStore(URL, KEY, send=rest).rows("companies")
    ]
    assert names == ["Zeta", "Alpha"]
    assert rest.sent("GET")[0][1]["order"] == "id"


def test_fewer_rows_than_counted_stop_the_program():
    rest = FakeRest()
    rest.answers[("GET", "filings")] = [(200, [filing("a", "2026-12-01")]), (200, [])]

    def send(method, address, headers, data):
        status, _, body = rest(method, address, headers, data)
        return status, {"content-range": "0-0/2"}, body

    with pytest.raises(StoreError, match="read 1 of 2"):
        SupabaseStore(URL, KEY, send=send).rows("filings")


def test_replace_sends_only_what_changed():
    a, b = filing("a", "2026-12-01"), filing("b", "2026-12-01")
    rest = FakeRest({"filings": [a, b]})
    c = filing("c", "2026-12-02")
    SupabaseStore(URL, KEY, send=rest).replace({"filings": [b, c]})
    assert rest.sent("DELETE") == [("filings", {"accession": 'in.("a")'}, None)]
    [(_, query, body)] = rest.sent("POST")
    assert query == {"on_conflict": "accession"}
    assert body == [sent(c)]
    headers = rest.requests[-1][4]
    assert headers["Prefer"] == "resolution=merge-duplicates,return=minimal"


def test_replace_deletes_children_first_and_writes_parents_first():
    rest = FakeRest(
        {
            "filings": [filing("a", "2026-12-01")],
            "answers": [answer("a")],
        }
    )
    store = SupabaseStore(URL, KEY, send=rest)
    store.replace({"answers": [answer("b")], "filings": [filing("b", "2026-12-02")]})
    order = [(method, name) for method, name, *_ in rest.requests if method != "GET"]
    assert order == [
        ("DELETE", "answers"),
        ("DELETE", "filings"),
        ("POST", "filings"),
        ("POST", "answers"),
    ]
    _, query, _ = rest.sent("DELETE")[0]
    assert query == {
        "or": '(and(accession.eq."a",model.eq."haiku",instructions.eq."v1"))'
    }


def test_replace_writes_a_table_anew_when_its_order_changes():
    rest = FakeRest({"companies": [company("One"), company("Two")]})
    SupabaseStore(URL, KEY, send=rest).replace(
        {"companies": [company("Three"), company("One"), company("Two")]}
    )
    assert rest.sent("DELETE") == [("companies", {"name": "not.is.null"}, None)]
    [(_, query, body)] = rest.sent("POST")
    assert query == {}
    assert [row["name"] for row in body] == ["Three", "One", "Two"]


def test_an_empty_value_is_sent_as_null():
    rest = FakeRest()
    SupabaseStore(URL, KEY, send=rest).add("sec_requests", [request_row("r", bytes="")])
    [(_, _, body)] = rest.sent("POST")
    assert body[0]["bytes"] is None
    assert body[0]["run"] == "r"


def test_a_note_is_sent_as_json():
    rest = FakeRest()
    note = {"batch": "msgbatch_1", "accessions": ["a"]}
    store = SupabaseStore(URL, KEY, send=rest)
    store.replace(
        {"pending_batches": [{"model": "haiku", "filings": "2026-12", "note": note}]}
    )
    [(_, _, body)] = rest.sent("POST")
    assert body[0]["note"] == note


def test_values_in_a_filter_are_quoted():
    assert _quoted('Acme, "Inc." (US)') == '"Acme, \\"Inc.\\" (US)"'
    assert _quoted("back\\slash") == '"back\\\\slash"'


# The lock, through the REST interface


def test_the_lock_is_taken_when_free():
    rest = FakeRest()
    assert SupabaseStore(URL, KEY, send=rest).take_lock("daily-1")
    [(name, _, body)] = rest.sent("POST")
    assert name == "writer"
    assert body[0]["holder"] == "daily-1"


def test_a_lock_held_by_another_run_is_not_taken():
    now = datetime(2026, 12, 13, 12, tzinfo=UTC)
    rest = FakeRest()
    rest.answers[("POST", "writer")] = [(409, {"code": "23505"})]
    rest.answers[("GET", "writer")] = [
        (200, [{"holder": "other", "since": "2026-12-13T08:00:00+00:00"}])
    ]
    assert not SupabaseStore(URL, KEY, send=rest).take_lock("daily-1", now)
    assert rest.sent("PATCH") == []


def test_a_lock_older_than_six_hours_is_taken_unless_another_run_was_faster():
    now = datetime(2026, 12, 13, 12, tzinfo=UTC)
    for patched, taken in (([{"holder": "daily-1"}], True), ([], False)):
        rest = FakeRest()
        rest.answers[("POST", "writer")] = [(409, {"code": "23505"})]
        rest.answers[("GET", "writer")] = [
            (200, [{"holder": "other", "since": "2026-12-13T05:00:00+00:00"}])
        ]
        rest.answers[("PATCH", "writer")] = [(200, patched)]
        assert SupabaseStore(URL, KEY, send=rest).take_lock("daily-1", now) is taken
        [(_, query, body)] = rest.sent("PATCH")
        assert query == {"since": "eq.2026-12-13T05:00:00+00:00"}
        assert body["holder"] == "daily-1"


def test_the_lock_is_released_only_by_its_holder():
    rest = FakeRest()
    SupabaseStore(URL, KEY, send=rest).release_lock("daily-1")
    assert rest.sent("DELETE") == [("writer", {"holder": "eq.daily-1"}, None)]


# Errors and keys


def test_a_database_that_cannot_be_reached_stops_the_program():
    def send(method, address, headers, data):
        raise urllib.error.URLError("no connection")

    with pytest.raises(StoreError, match="cannot be reached"):
        SupabaseStore(URL, KEY, send=send).rows("filings")


def test_a_refusal_stops_the_program_without_showing_the_key():
    def send(method, address, headers, data):
        return 401, {}, b'{"message":"Invalid API key"}'

    with pytest.raises(StoreError) as error:
        SupabaseStore(URL, KEY, send=send).rows("filings")
    assert "401" in str(error.value)
    assert KEY not in str(error.value)


def test_the_key_goes_in_the_header_apikey_only():
    rest = FakeRest()
    SupabaseStore(URL, KEY, send=rest).rows("filings")
    headers = rest.requests[0][4]
    assert headers["apikey"] == KEY
    assert "Authorization" not in headers


def test_without_a_key_the_stand_in_is_sent():
    rest = FakeRest()
    SupabaseStore(URL, "", send=rest).rows("filings")
    assert rest.requests[0][4]["apikey"] == STAND_IN_KEY


def test_an_address_that_is_not_https_is_refused():
    for url in ("", "http://example.supabase.co"):
        with pytest.raises(StoreError):
            SupabaseStore(url, KEY)


def test_no_key_stands_in_the_repository():
    ok, detail = check.no_secret_key()
    assert ok, detail


# Rows for the tests


def filing(accession, day, status="fetched"):
    row = dict.fromkeys(table("filings").columns, "")
    row.update(
        day=day,
        accession=accession,
        form="8-K",
        cik="1",
        company="Acme",
        status=status,
        documents="8-K",
        characters="100",
    )
    return row


def company(name):
    return {"name": name, "key": f"name-{name.lower()}", "shown": name, "by": "name"}


def answer(accession):
    row = dict.fromkeys(table("answers").columns, "")
    row.update(
        accession=accession,
        model="haiku",
        instructions="v1",
        status="answered",
        label="no",
        tokens_in="10",
        tokens_out="2",
    )
    return row


def request_row(run, bytes="100"):
    return {
        "run": run,
        "sent_at": "2026-12-13T10:00:00.000+00:00",
        "host": "www.sec.gov",
        "address": "https://www.sec.gov/x",
        "status": "200",
        "bytes": bytes,
        "sha256": "abc",
    }


def sent(row):
    return {column: (value if value != "" else None) for column, value in row.items()}


# The load and the copy


def files_at(root: Path) -> None:
    """The 19 files with a header each, two filings, and a note of a batch that waits."""
    for spec in TABLES:
        for name in spec.files:
            write_rows([], root / name, list(spec.columns))
    write_rows(
        [filing("a", "2026-12-01"), filing("b", "2026-12-02")],
        root / "collector/data/filings-2026-12.csv",
        list(table("filings").columns),
    )
    write_rows(
        [request_row("collect-2", bytes="1")],
        root / "collector/data/requests-2026-12.csv",
        list(table("sec_requests").columns),
    )
    early = dict(request_row("answer-1"), sent_at="2026-12-13T09:00:00.000+00:00")
    write_rows(
        [early],
        root / "extraction/data/requests-2026-12.csv",
        list(table("sec_requests").columns),
    )
    note = {"batch": "msgbatch_1", "accessions": ["a"], "in_part": []}
    (root / "extraction/data/pending-haiku-2026-12-10.json").write_text(
        json.dumps(note)
    )


def test_the_load_writes_every_file_into_its_table(tmp_path):
    files_at(tmp_path / "repository")
    store = FolderStore(tmp_path / "database")
    counts = load(store, file_rows(tmp_path / "repository"))
    assert counts["filings"] == 2
    assert counts["sec_requests"] == 2
    assert len(counts) == len(TABLES)
    # The request logs as one table, in the order they were sent
    assert [row["run"] for row in store.rows("sec_requests")] == [
        "answer-1",
        "collect-2",
    ]
    [pending] = store.rows("pending_batches")
    assert (pending["model"], pending["filings"]) == ("haiku", "2026-12-10")
    assert json.loads(pending["note"])["batch"] == "msgbatch_1"


def test_the_load_writes_only_into_empty_tables(tmp_path):
    files_at(tmp_path / "repository")
    store = FolderStore(tmp_path / "database")
    load(store, file_rows(tmp_path / "repository"))
    with pytest.raises(StoreError, match="only into empty tables"):
        load(store, file_rows(tmp_path / "repository"))
    assert len(store.rows("sec_requests")) == 2


def test_the_copy_holds_every_table_as_the_files_did(tmp_path):
    files_at(tmp_path / "repository")
    store = FolderStore(tmp_path / "database")
    load(store, file_rows(tmp_path / "repository"))
    counts = export(store, tmp_path / "data")
    assert sorted(path.stem for path in (tmp_path / "data").glob("*.csv")) == sorted(
        spec.name for spec in TABLES
    )
    assert counts["filings"] == 2
    filings = (tmp_path / "data" / "filings.csv").read_bytes()
    assert (
        filings
        == (tmp_path / "repository/collector/data/filings-2026-12.csv").read_bytes()
    )


# The columns of the programs


@pytest.mark.parametrize(
    "name, columns",
    [
        ("filings", collector_files.FILING_COLUMNS),
        ("collector_runs", collector_files.RUN_COLUMNS),
        ("answers", extraction_files.ANSWER_COLUMNS),
        ("answer_runs", extraction_files.RUN_COLUMNS),
        ("field_runs", extraction_files.RUN_COLUMNS),
        ("name_checks", names.LOG_COLUMNS),
        ("field_name_checks", names.LOG_COLUMNS),
        ("fields", fields_files.ANSWER_COLUMNS),
        ("companies", deals_files.COMPANY_COLUMNS),
        ("earlier_names", deals_files.EARLIER_NAME_COLUMNS),
        ("deals", deals_files.DEAL_COLUMNS),
        ("deal_filings", deals_files.DEAL_FILING_COLUMNS),
        ("earlier_deals", merge.DEAL_COLUMNS),
        ("daily_runs", daily_files.RUN_COLUMNS),
        ("sec_requests", sec_client.LOG_COLUMNS),
    ],
)
def test_a_table_has_the_columns_its_programs_write(name, columns):
    assert table(name).columns == tuple(columns)


# No program opens one of the 19 files (criterion 4)

# The two programs that name the files on purpose: the tables say which files
# they replace, and the load reads them once
NAMING_THE_FILES = {"database/tables.py", "database/load.py"}
# The closed measurements keep their request logs under this name. Only the
# programs of the packages whose log moved must not name it
KEPT_NAME = "requests.csv"


def program_texts() -> dict[str, str]:
    """The text of every program and workflow of the repository, by its path."""
    paths = [
        path
        for folder in sorted(REPOSITORY.iterdir())
        if folder.is_dir() and not folder.name.startswith(".")
        if folder.name != "tests"
        for path in sorted(folder.rglob("*.py"))
    ]
    paths += sorted((REPOSITORY / ".github" / "workflows").glob("*.yml"))
    texts = {
        path.relative_to(REPOSITORY).as_posix(): path.read_text() for path in paths
    }
    return {name: text for name, text in texts.items() if name not in NAMING_THE_FILES}


def name_pattern(name: str) -> re.Pattern:
    """A file's name as a program would write it: in quotes, or built per month."""
    monthly = re.fullmatch(r"(.+)-\d{4}-\d{2}\.csv", name)
    if monthly:
        return re.compile(re.escape(monthly.group(1)) + r"-(\{|\*|\d{4})")
    return re.compile("[\"']" + re.escape(name) + "[\"']")


def test_no_program_names_one_of_the_moved_files():
    moved = [path for spec in TABLES for path in spec.files]
    assert len(moved) == 19
    texts = program_texts()
    assert "daily/run.py" in texts and ".github/workflows/daily.yml" in texts
    found = []
    for path in moved:
        package, name = path.split("/")[0], path.split("/")[-1]
        pattern = name_pattern(name)
        for program, text in texts.items():
            if path in text:
                found.append(f"{program}: {path}")
            elif pattern.search(text) and (
                name != KEPT_NAME or program.startswith(f"{package}/")
            ):
                found.append(f"{program}: {name}")
    assert found == []


def test_the_search_finds_a_moved_file_as_a_program_would_name_it():
    assert name_pattern("filings-2026-12.csv").search('f"filings-{month}.csv"')
    assert name_pattern("filings-2026-12.csv").search('glob("filings-*.csv")')
    assert not name_pattern("answers-2026-12.csv").search('"answers-sets.csv"')
    assert name_pattern("runs.csv").search('DATA_FOLDER / "runs.csv"')
    # The address of a public list that ends in the same name is no file here
    assert not name_pattern("deals.csv").search('"https://example.com/deals.csv"')


# The check of the package


def described(migrated: dict[str, dict]) -> dict:
    """A description of these tables as the REST interface gives it."""
    definitions = {}
    for name, spec in migrated.items():
        properties = {}
        for column, kind in spec["columns"].items():
            properties[column] = {"format": check.FORMATS[kind]}
            notes = []
            if column in spec["primary"]:
                notes.append("This is a Primary Key.<pk/>")
            if column in spec["foreign"]:
                other = spec["foreign"][column]
                notes.append(
                    f"This is a Foreign Key to `{other}.{column}`."
                    f"<fk table='{other}' column='{column}'/>"
                )
            if notes:
                properties[column]["description"] = "Note:\n" + "\n".join(notes)
        definitions[name] = {"properties": properties, "type": "object"}
    return {"definitions": definitions}


def test_the_check_compares_the_tables_of_the_database_with_the_migrations():
    migrated, _ = check.migrated_tables()
    assert migrated["answers"]["primary"] == ("accession", "model", "instructions")
    assert migrated["deal_filings"]["foreign"] == {
        "deal": "deals",
        "accession": "filings",
    }
    description = described(migrated)
    assert check.tables_match(check.described_tables(description), migrated)[0]

    definitions = description["definitions"]
    definitions["answers"]["properties"]["tokens_in"]["format"] = "text"
    del definitions["deal_filings"]["properties"]["deal"]["description"]
    del definitions["writer"]
    ok, detail = check.tables_match(check.described_tables(description), migrated)
    assert not ok
    assert "answers: the columns or their types" in detail
    assert "deal_filings: the foreign keys" in detail
    assert "only in the migrations: writer" in detail


def refusing_wrong_keys(rest):
    """Supabase's answer to a key it does not know, where no network replaces it."""

    def send(method, address, headers, data):
        if headers["apikey"] == check.WRONG_KEY:
            return 401, {}, b'{"message": "Invalid API key"}'
        return rest(method, address, headers, data)

    return send


def test_the_publishable_key_is_tried_only_where_a_wrong_key_is_refused():
    # A network that puts its own key into every request answers a wrong key
    ok, detail = check.publishable_key_sees_nothing(URL, "sb_publishable_x", FakeRest())
    assert ok is None and "its own key" in detail

    send = refusing_wrong_keys(FakeRest())
    ok, detail = check.publishable_key_sees_nothing(URL, "", send)
    assert ok is None and "SUPABASE_PUBLISHABLE_KEY" in detail
    # Row Level Security without a policy: the key gets no row
    assert check.publishable_key_sees_nothing(URL, "sb_publishable_x", send)[0]

    send = refusing_wrong_keys(FakeRest({"filings": [filing("a", "2026-12-01")]}))
    ok, detail = check.publishable_key_sees_nothing(URL, "sb_publishable_x", send)
    assert not ok and "filings: 1 rows" in detail


def committed(root: Path, message: str) -> str:
    """Commits everything in a repository of the test; returns the commit."""
    if not (root / ".git").exists():
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com"]
        + ["commit", "-q", "-m", message],
        cwd=root,
        check=True,
    )
    return check.git("rev-parse", "HEAD", root=root)


def test_the_load_is_checked_at_the_last_commit_that_holds_the_files(tmp_path):
    root = tmp_path / "repository"
    files_at(root)
    load(FolderStore(root / "data"), file_rows(root))
    loaded = committed(root, "the load")
    assert check.load_commit(root) == loaded
    ok, detail = check.load_matches(loaded, root)
    assert ok, detail
    assert "the 4 rows of the 19 files and 1 notes of waiting batches" in detail

    # The files leave, and a later run adds a row to the copy
    for path in check.MOVED:
        (root / path).unlink()
    (root / "extraction/data/pending-haiku-2026-12-10.json").unlink()
    FolderStore(root / "data").add("sec_requests", [request_row("daily-3")])
    committed(root, "the files leave")
    assert check.load_commit(root) == loaded
    assert check.load_matches(check.load_commit(root), root)[0]


def test_the_check_finds_a_copy_that_differs_from_the_files(tmp_path):
    root = tmp_path / "repository"
    files_at(root)
    load(FolderStore(root / "data"), file_rows(root))
    FolderStore(root / "data").write("filings", [filing("a", "2026-12-01")])
    commit = committed(root, "a row missing")
    ok, detail = check.load_matches(commit, root)
    assert not ok and "filings: 1 rows in the copy, 2 in the files" in detail

    other = tmp_path / "without-copy"
    files_at(other)
    ok, detail = check.load_matches(committed(other, "no copy"), other)
    assert not ok and detail.endswith("missing: data/")


def test_the_check_compares_the_copy_with_the_database(tmp_path):
    store = FolderStore(tmp_path / "database")
    store.replace({"filings": [filing("a", "2026-12-01")]})
    export(store, tmp_path / "data")
    tables = {spec.name: store.rows(spec.name) for spec in TABLES}
    assert check.copy_matches(tables, tmp_path / "data")[0]
    store.replace({"filings": [filing("a", "2026-12-01"), filing("b", "2026-12-02")]})
    tables = {spec.name: store.rows(spec.name) for spec in TABLES}
    ok, detail = check.copy_matches(tables, tmp_path / "data")
    assert not ok and detail.endswith(". filings")


def test_the_check_finds_a_secret_key_in_a_file(tmp_path):
    root = tmp_path / "repository"
    root.mkdir()
    (root / "notes.txt").write_text("sb_" + "secret_" + "x" * 20)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    ok, detail = check.no_secret_key(root)
    assert not ok and detail.endswith(". notes.txt")


def test_the_check_finds_a_contact_without_showing_it():
    quoted = dict(answer("a"), quote="Write to ir@example.com for details")
    ok, detail = check.no_contact({"answers": [quoted]}, "")
    assert not ok and "found in answers.quote" in detail
    assert "ir@example.com" not in detail and "SEC_USER_AGENT is not set" in detail

    contact = "Some Agent at home"
    ok, detail = check.no_contact({"daily_runs": [{"note": f"as {contact}"}]}, contact)
    assert not ok and "found in daily_runs.note" in detail and contact not in detail
    assert check.no_contact({"filings": [filing("a", "2026-12-01")]}, contact)[0]


def test_the_check_without_a_database_ends_in_one_line(capsys):
    assert check.main() == 1
    out = capsys.readouterr().out
    assert out.startswith("database: ") and out.endswith("... FAILED\n")
    assert len(out.splitlines()) == 1
