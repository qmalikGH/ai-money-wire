"""The check of package 014, "Database" (spec 014, "How to check").

Usage:
    python -m database.check

One line per rule, ending in "ok", "FAILED" or "not checked". It reads the
database (SUPABASE_URL and a secret key, as every program), the migrations,
the copy in data/ and the history of git. It sends no request to the SEC,
asks no model and changes nothing.

The rules, numbered as the criteria of the spec:

1. The tables of the database have the columns, types and keys of the
   migrations in database/migrations/, as the database's REST interface
   describes them.
2. A request with the publishable key gets no row of any table. Checked
   where SUPABASE_PUBLISHABLE_KEY holds that key. In a cloud session the
   network puts the secret key into every request to the database, whatever
   key a program sends: the line is "not checked" there, and Row Level
   Security is checked in Supabase's dashboard or through its connector.
3. The copy in data/ at the commit of the load holds every row of the 19
   files and of the notes of waiting batches at that commit, with the same
   values, and no other row (also criterion 13). The commit of the load is
   the last commit that holds the files; while they are not deleted, HEAD.
6. The copy in data/ matches the database.
12. No file of the repository holds a secret key.
16. No value of any table holds the SEC contact string or anything that
    looks like an e-mail address. What was found is never printed, only
    where.
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from database.export import COPY_FOLDER
from database.load import PENDING_FOLDER, file_rows
from database.store import FolderStore, StoreError, SupabaseStore, open_store
from database.tables import TABLES, sorted_rows
from extraction.check import ending, exit_code
from source_check.check import EMAIL

ROOT = Path(__file__).parent.parent
MIGRATIONS = ROOT / "database" / "migrations"

# The 19 files of the spec's table "The tables, and the files they replace"
MOVED = [path for spec in TABLES for path in spec.files]

# The type of a column in the migrations, and the format the REST interface
# gives it in its description
FORMATS = {
    "text": "text",
    "integer": "int32",
    "bigint": "int64",
    "numeric": "numeric",
    "date": "date",
    "timestamptz": "timestamp with time zone",
    "jsonb": "jsonb",
}

# Supabase's secret keys start like this; the text is split so that this file
# does not match itself
SECRET_KEY = re.compile("sb_" + r"secret_[A-Za-z0-9_\-]{10,}")
# A key no project has. Where the database answers it, the network has put a
# key of its own in its place
WRONG_KEY = "sb_publishable_not-a-key-of-this-project"


def result(problems: list[str], detail: str) -> tuple[bool, str]:
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def git(*args: str, root: Path = ROOT) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=True
    ).stdout.strip()


# Rule 1: the tables against the migrations


def migrated_tables(folder: Path = MIGRATIONS) -> tuple[dict[str, dict], set[str]]:
    """Each table of the migrations, and the tables with Row Level Security on.

    A table is its columns with their types, its primary key in the order of
    its columns, and for each column that names a row of another table, that
    table.
    """
    sql = "\n".join(path.read_text() for path in sorted(Path(folder).glob("*.sql")))
    found = {}
    for name, body in re.findall(r"create table (\w+) \((.*?)\n\);", sql, re.DOTALL):
        columns, primary, foreign = {}, set(), {}
        for line in body.strip().splitlines():
            line = line.strip().rstrip(",")
            composite = re.fullmatch(r"primary key \((.*)\)", line)
            if composite:
                primary = {column.strip() for column in composite.group(1).split(",")}
                continue
            column, kind = line.split()[:2]
            column = column.strip('"')
            columns[column] = kind
            if "primary key" in line:
                primary = {column}
            named = re.search(r"references (\w+)", line)
            if named:
                foreign[column] = named.group(1)
        key = tuple(column for column in columns if column in primary)
        found[name] = {"columns": columns, "primary": key, "foreign": foreign}
    rls = set(re.findall(r"alter table (\w+) enable row level security;", sql))
    return found, rls


def described_tables(description: dict) -> dict[str, dict]:
    """Each table as the REST interface describes it, in the form of migrated_tables."""
    found = {}
    for name, definition in description.get("definitions", {}).items():
        columns, primary, foreign = {}, [], {}
        for column, kind in definition.get("properties", {}).items():
            columns[column] = kind.get("format", "")
            note = kind.get("description") or ""
            if "<pk/>" in note:
                primary.append(column)
            named = re.search(r"<fk table='(\w+)'", note)
            if named:
                foreign[column] = named.group(1)
        found[name] = {
            "columns": columns,
            "primary": tuple(primary),
            "foreign": foreign,
        }
    return found


def tables_match(described: dict[str, dict], migrated: dict[str, dict]):
    problems = []
    if set(described) != set(migrated):
        extra = ", ".join(sorted(set(described) - set(migrated))) or "none"
        lacking = ", ".join(sorted(set(migrated) - set(described))) or "none"
        problems.append(
            f"tables only in the database: {extra}; only in the migrations: {lacking}"
        )
    for name in sorted(set(described) & set(migrated)):
        want, got = migrated[name], described[name]
        columns = {
            column: FORMATS.get(kind, kind) for column, kind in want["columns"].items()
        }
        if list(got["columns"].items()) != list(columns.items()):
            problems.append(f"{name}: the columns or their types")
        if got["primary"] != want["primary"]:
            problems.append(f"{name}: the primary key")
        if got["foreign"] != want["foreign"]:
            problems.append(f"{name}: the foreign keys")
    return result(
        problems,
        f"{len(migrated)} tables with the columns, types and keys of the migrations",
    )


# Rule 2: the publishable key


def publishable_key_sees_nothing(url: str, publishable_key: str, send=None):
    try:
        SupabaseStore(url, WRONG_KEY, send).rows("writer")
    except StoreError:
        pass
    else:
        return None, "the network of this machine puts its own key into every request"
    if not publishable_key:
        return None, "SUPABASE_PUBLISHABLE_KEY is not set"
    seen = SupabaseStore(url, publishable_key, send)
    problems = []
    for spec in TABLES:
        try:
            rows = seen.rows(spec.name)
        except StoreError:
            # A refusal shows no row either
            continue
        if rows:
            problems.append(f"{spec.name}: {len(rows)} rows")
    return result(
        problems, f"the publishable key gets no row of the {len(TABLES)} tables"
    )


# Rule 3: the load


def load_commit(root: Path = ROOT) -> str:
    """The last commit that holds the 19 files: the commit of the load.

    It needs the history of git: a clone of only the newest commit does not
    know the commit that deleted the files.
    """
    deleted = git(
        "log", "--diff-filter=D", "--format=%H", "-1", "--", MOVED[0], root=root
    )
    return git("rev-parse", f"{deleted}^1" if deleted else "HEAD", root=root)


def write_files_at(commit: str, folder: Path, root: Path = ROOT) -> list[str]:
    """Writes the 19 files, the notes of waiting batches and the copy as they
    were at a commit into a folder. Returns the paths that were missing."""
    folders = [*MOVED, str(PENDING_FOLDER), COPY_FOLDER.name]
    listed = git("ls-tree", "-r", "--name-only", commit, "--", *folders, root=root)
    names = listed.splitlines()
    wanted = [
        name
        for name in names
        if name in MOVED
        or name.startswith(f"{COPY_FOLDER.name}/")
        or (name.startswith(f"{PENDING_FOLDER}/pending-") and name.endswith(".json"))
    ]
    for name in wanted:
        content = subprocess.run(
            ["git", "show", f"{commit}:{name}"],
            cwd=root,
            capture_output=True,
            check=True,
        ).stdout
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(content)
    missing = [path for path in MOVED if path not in wanted]
    if not any(name.startswith(f"{COPY_FOLDER.name}/") for name in wanted):
        missing.append(f"{COPY_FOLDER.name}/")
    return missing


def load_matches(commit: str, root: Path = ROOT):
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        missing = write_files_at(commit, folder, root)
        if missing:
            return False, f"at {commit[:7]} missing: " + ", ".join(missing)
        expected = file_rows(folder)
        copy = FolderStore(folder / COPY_FOLDER.name)
        problems = []
        for spec in TABLES:
            want = sorted_rows(spec, expected.get(spec.name, []))
            got = copy.rows(spec.name)
            if got != want:
                problems.append(
                    f"{spec.name}: {len(got)} rows in the copy, {len(want)} in the files"
                )
        notes = len(expected.get("pending_batches", []))
        count = sum(len(rows) for rows in expected.values()) - notes
    return result(
        problems,
        f"at {commit[:7]}, the copy holds the {count} rows of the {len(MOVED)} files "
        f"and {notes} notes of waiting batches, and no other row",
    )


# Rule 6: the copy against the database


def copy_matches(tables: dict[str, list[dict]], folder: Path = COPY_FOLDER):
    copy = FolderStore(folder)
    problems = [name for name, rows in tables.items() if copy.rows(name) != rows]
    count = sum(len(rows) for rows in tables.values())
    return result(
        problems, f"{count} rows in the {len(tables)} tables, the same in data/"
    )


# Rule 12: no key in the repository


def no_secret_key(root: Path = ROOT):
    listed = git("ls-files", "--cached", "--others", "--exclude-standard", root=root)
    names = listed.splitlines()
    found = [
        name
        for name in names
        if (root / name).is_file()
        and SECRET_KEY.search((root / name).read_text(errors="ignore"))
    ]
    return result(
        found, f"{len(names)} files of the repository, none with a secret key"
    )


# Rule 16: no contact string and no e-mail address


def no_contact(tables: dict[str, list[dict]], contact: str):
    places = set()
    count = 0
    for name, rows in tables.items():
        for row in rows:
            for column, value in row.items():
                count += 1
                if (contact and contact in value) or EMAIL.search(value):
                    places.add(f"{name}.{column}")
    searched = "the contact string or an e-mail address"
    if not contact:
        searched = "an e-mail address (SEC_USER_AGENT is not set)"
    return result(
        [f"found in {place}" for place in sorted(places)],
        f"{count} values, none with {searched}",
    )


def checked(store, url: str, publishable_key: str, contact: str):
    tables = {spec.name: store.rows(spec.name) for spec in TABLES}
    migrated, rls = migrated_tables()
    described = described_tables(store.description())
    rls_problems = sorted(set(migrated) - rls)
    return [
        ("1 the tables of the migrations", tables_match(described, migrated)),
        (
            "2 Row Level Security in the migrations",
            result(rls_problems, f"on for each of the {len(migrated)} tables"),
        ),
        ("2 the publishable key", publishable_key_sees_nothing(url, publishable_key)),
        ("3 and 13 the load", load_matches(load_commit())),
        ("6 the copy", copy_matches(tables)),
        ("12 no key in the repository", no_secret_key()),
        ("16 no contact string, no e-mail address", no_contact(tables, contact)),
    ]


def main() -> int:
    try:
        results = checked(
            open_store(),
            os.environ.get("SUPABASE_URL", ""),
            os.environ.get("SUPABASE_PUBLISHABLE_KEY", ""),
            os.environ.get("SEC_USER_AGENT", "").strip(),
        )
    except StoreError as problem:
        print(f"database: {problem} ... FAILED")
        return 1
    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {ending(ok)}")
    return exit_code(results)


if __name__ == "__main__":
    sys.exit(main())
