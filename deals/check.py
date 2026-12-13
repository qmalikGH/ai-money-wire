"""Tests package 012 against criteria 1 to 5 and 8 of its spec.

Usage:
    python -m deals.check

Reads the files in deals/data/, the rows of the page and the earlier deals,
and docs/deals.md. Criterion 6, the page, is checked by page.check, and
criterion 7, the daily run, by the tests. Prints one line per criterion,
ending in "ok" or "FAILED". The exit code is 1 if any criterion failed.

It puts the rows into deals once more in a temporary folder. That needs no
request: every name is in the file of names already. If a name were not,
the line says so and fails. Needs no network and no key.
"""

import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

from collector.files import read_rows
from deals.companies import earlier_names, is_unnamed
from deals.files import (
    CACHE_FOLDER,
    COMPANIES_NAME,
    DEAL_FILINGS_NAME,
    DEALS_NAME,
    EARLIER_NAMES_NAME,
    MAX_SEC_REQUESTS,
    PACKAGE_FOLDER,
    REQUESTS_PATH,
    RESULTS_PATH,
)
from deals.group import (
    Folders,
    ListMissing,
    earlier_values,
    page_rows,
    stored_fields,
    update,
)
from extraction.check import (
    ending,
    exit_code,
    no_api_keys,
    no_contact_details,
    repository_files,
)

ROOT = PACKAGE_FOLDER.parent
# The requests this package sent. The daily run's requests for the SEC's list
# are logged in the same file, under runs named "daily-..."
PACKAGE_RUN = "deals-"
SEC_HOSTS = {"www.sec.gov"}
# A program that imports the SDK of the model
USES_MODEL = re.compile(r"^\s*(import|from)\s+anthropic\b", re.MULTILINE)
# The parts of docs/deals.md that hold Claude's reading (criterion 5)
READING_HEADINGS = (
    "## Deals with more than one filing",
    "## Rows that share a company and stay apart",
    "## Wrong merges",
    "## Missing merges",
    "## What the rule would need",
)


def result(problems: list[str], detail: str) -> tuple[bool, str]:
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def no_list() -> dict[str, str]:
    """Stands in for the SEC's list: the check sends no request."""
    raise ListMissing("a name is not in the file of names, so it needs the SEC's list")


def named_companies(folders: Folders) -> set[str]:
    """Every name of a company in a row of the page or in an earlier deal."""
    rows = page_rows(folders)
    fields = stored_fields(folders.fields)
    names = {row["company"] for row in rows}
    names |= {
        fields[row["accession"]]["other_party"]
        for row in rows
        if row["accession"] in fields
    }
    earlier = earlier_names(read_rows(Path(folders.deals) / EARLIER_NAMES_NAME))
    for value in earlier_values(folders.earlier_deals):
        names |= set(earlier.get(value, []))
    return names


def partition(folder: Path) -> set[frozenset]:
    """The deals of a folder, each as the set of its filings."""
    deals: dict[str, set] = {}
    for row in read_rows(folder / DEAL_FILINGS_NAME):
        deals.setdefault(row["deal"], set()).add(row["accession"])
    return {frozenset(accessions) for accessions in deals.values()}


def copy_of(folders: Folders, names: tuple[str, ...], into: Path) -> Folders:
    """The folders, with the given files of deals/data copied into a new folder."""
    for name in names:
        source = Path(folders.deals) / name
        if source.exists():
            shutil.copy(source, into / name)
    return Folders(
        deals=into,
        collector=folders.collector,
        extraction=folders.extraction,
        fields=folders.fields,
        instructions=folders.instructions,
        earlier_deals=folders.earlier_deals,
    )


# Criterion 1


def criterion_1(folders: Folders) -> tuple[bool, str]:
    """Every row of the page belongs to exactly one deal, every deal holds a filing."""
    on_page = {row["accession"] for row in page_rows(folders)}
    filings = read_rows(Path(folders.deals) / DEAL_FILINGS_NAME)
    deals = read_rows(Path(folders.deals) / DEALS_NAME)
    in_deals = Counter(row["accession"] for row in filings)
    of_deal = Counter(row["deal"] for row in filings)
    problems = []
    without = sorted(a for a in on_page if in_deals[a] == 0)
    if without:
        problems.append(f"{len(without)} rows have no deal: {', '.join(without)}")
    twice = sorted(a for a, count in in_deals.items() if count > 1)
    if twice:
        problems.append(f"{len(twice)} rows stand in two deals: {', '.join(twice)}")
    not_on_page = sorted(set(in_deals) - on_page)
    if not_on_page:
        problems.append(
            f"{len(not_on_page)} filings of a deal are not rows of the page"
        )
    listed = {row["deal"]: int(row["filings"]) for row in deals}
    if set(listed) != set(of_deal):
        problems.append("deals.csv and deal-filings.csv do not hold the same deals")
    if any(listed.get(deal) != count for deal, count in of_deal.items()):
        problems.append("a deal in deals.csv counts its filings wrong")
    numbers = {row["deal"] for row in filings if row["deal"] != row["accession"]}
    own = {row["deal"] for row in filings if row["deal"] == row["accession"]}
    if numbers - own:
        problems.append(
            "a deal's number is not the accession number of one of its filings"
        )
    several = sum(count > 1 for count in of_deal.values())
    detail = (
        f"{len(on_page)} rows of the page in {len(of_deal)} deals, {several} of them "
        "with more than one filing"
    )
    return result(problems, detail)


# Criterion 2


def criterion_2(folders: Folders) -> tuple[bool, str]:
    """One key per company, one key per name, none for an unnamed party."""
    companies = read_rows(Path(folders.deals) / COMPANIES_NAME)
    problems = []
    twice = [name for name, n in Counter(r["name"] for r in companies).items() if n > 1]
    if twice:
        problems.append(f"{len(twice)} names stand in the file more than once")
    shown: dict[str, set] = {}
    for row in companies:
        shown.setdefault(row["key"], set()).add(row["shown"])
    if any(len(names) > 1 for names in shown.values()):
        problems.append("a key has more than one name on the page")
    in_file = {row["name"] for row in companies}
    named = named_companies(folders)
    unnamed = {name for name in named if is_unnamed(name)}
    missing = sorted(named - unnamed - in_file)
    if missing:
        problems.append(f"{len(missing)} names have no key")
    if any(is_unnamed(name) for name in in_file):
        problems.append("an unnamed party or a private person has a key")
    from_sec = sum(key.startswith("cik-") for key in shown)
    detail = (
        f"{len(companies)} names under {len(shown)} keys, {from_sec} of them the "
        f"SEC's number; {len(named) - len(unnamed)} names of the rows and the earlier "
        f"deals each with a key, {len(unnamed)} unnamed parties without one"
    )
    return result(problems, detail)


# Criteria 3 and 4


def criterion_3(folders: Folders) -> tuple[bool, str]:
    """The rows put into deals once more, from the files, make the same deals."""
    with tempfile.TemporaryDirectory() as folder:
        fresh = copy_of(folders, (COMPANIES_NAME, EARLIER_NAMES_NAME), Path(folder))
        try:
            update(fresh, no_list)
        except ListMissing as problem:
            return False, str(problem)
        again, numbers_again = partition(Path(folder)), deal_numbers(Path(folder))
    stored = partition(Path(folders.deals))
    problems = []
    if again != stored:
        problems.append(
            f"{len(stored - again)} stored deals differ from the deals made once more"
        )
    same_numbers = numbers_again == deal_numbers(Path(folders.deals))
    detail = (
        f"{len(again)} deals made once more from the rows, the same filings in each; "
        f"the numbers {'are the same' if same_numbers else 'differ'}"
    )
    return result(problems, detail)


def deal_numbers(folder: Path) -> dict[str, str]:
    return {
        row["accession"]: row["deal"] for row in read_rows(folder / DEAL_FILINGS_NAME)
    }


def criterion_4(folders: Folders) -> tuple[bool, str]:
    """A second run right after the first changes no file."""
    names = (COMPANIES_NAME, EARLIER_NAMES_NAME, DEALS_NAME, DEAL_FILINGS_NAME)
    with tempfile.TemporaryDirectory() as folder:
        again = copy_of(folders, names, Path(folder))
        try:
            done = update(again, no_list)
        except ListMissing as problem:
            return False, str(problem)
        changed = [
            name
            for name in names
            if (Path(folder) / name).read_bytes()
            != (Path(folders.deals) / name).read_bytes()
        ]
    problems = [f"{name} changed" for name in changed]
    detail = (
        f"a second run: {done['new_deals']} new deals, {done['joined_deals']} deals "
        f"with a new filing, {len(names) - len(changed)} of {len(names)} files unchanged"
    )
    return result(problems, detail)


# Criterion 5


def criterion_5(
    folders: Folders, results: Path = ROOT / RESULTS_PATH
) -> tuple[bool, str]:
    """docs/deals.md lists Claude's reading, with every deal of several filings."""
    if not results.exists():
        return False, f"{RESULTS_PATH} is missing"
    text = results.read_text()
    found = [heading for heading in READING_HEADINGS if heading in text]
    problems = [f"no part {h!r}" for h in READING_HEADINGS if h not in found]
    of_deal = Counter(
        row["deal"] for row in read_rows(Path(folders.deals) / DEAL_FILINGS_NAME)
    )
    several = sorted(deal for deal, count in of_deal.items() if count > 1)
    named = [deal for deal in several if deal in text]
    if len(named) < len(several):
        problems.append(
            f"{len(several) - len(named)} deals with more than one filing are not named"
        )
    detail = (
        f"{RESULTS_PATH}: {len(found)} of {len(READING_HEADINGS)} parts, "
        f"{len(named)} of {len(several)} deals with more than one filing named"
    )
    return result(problems, detail)


# Criterion 8


def names_from_sources(folders: Folders) -> list[str]:
    """Names in the file of names that come from none of the three sources.

    A name comes from the SEC's daily index, from the fields of a row (whose
    other party was checked for the name of a person, spec 009), or from
    Claude's reading of the earlier lists (earlier-names.csv, spec 010
    checked them for persons). Any other name could be a person's.
    """
    filers = {
        row["company"]
        for path in Path(folders.collector).glob("filings-*.csv")
        for row in read_rows(path)
    }
    parties = {row["other_party"] for row in stored_fields(folders.fields).values()}
    earlier = earlier_names(read_rows(Path(folders.deals) / EARLIER_NAMES_NAME))
    listed = {name for names in earlier.values() for name in names}
    companies = read_rows(Path(folders.deals) / COMPANIES_NAME)
    return [
        row["name"] for row in companies if row["name"] not in filers | parties | listed
    ]


def criterion_8(folders: Folders) -> tuple[bool, str]:
    problems = []
    requests = [
        row for row in read_rows(REQUESTS_PATH) if row["run"].startswith(PACKAGE_RUN)
    ]
    if len(requests) > MAX_SEC_REQUESTS:
        problems.append(f"{len(requests)} requests")
    if any(row["host"] not in SEC_HOSTS for row in requests):
        problems.append("a request to a host that is not the SEC")
    cache_left = CACHE_FOLDER.exists() and any(CACHE_FOLDER.iterdir())
    if cache_left:
        problems.append("the cache is not deleted")
    programs = sorted(PACKAGE_FOLDER.glob("*.py"))
    if any(USES_MODEL.search(path.read_text()) for path in programs):
        problems.append("a program of the package uses the model")
    strangers = names_from_sources(folders)
    if strangers:
        problems.append(f"{len(strangers)} names come from no known source")
    paths = repository_files(ROOT)
    for ok, detail in (no_contact_details(paths, ROOT), no_api_keys(paths, ROOT)):
        if not ok:
            problems.append(detail)
    detail = (
        f"{len(requests)} requests to the SEC of at most {MAX_SEC_REQUESTS}; "
        f"{len(programs)} programs of the package checked for the model; every name "
        "from the SEC's index, the checked fields or the earlier lists; the cache "
        f"{'is still there' if cache_left else 'is deleted'}; {len(paths)} files "
        "checked for keys and contact details"
    )
    return result(problems, detail)


def main() -> int:
    folders = Folders()
    results = [
        ("1 every row in exactly one deal", criterion_1(folders)),
        ("2 one key per company", criterion_2(folders)),
        ("3 the same deals once more", criterion_3(folders)),
        ("4 a second run changes no file", criterion_4(folders)),
        ("5 Claude's reading", criterion_5(folders)),
        (
            "8 no model, the requests, the cache, no secret, no person",
            criterion_8(folders),
        ),
    ]
    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {ending(ok)}")
    return exit_code(results)


if __name__ == "__main__":
    sys.exit(main())
