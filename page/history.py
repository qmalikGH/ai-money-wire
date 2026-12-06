"""Checks the history of the repository before it becomes public (spec 005).

Usage:
    python -m page.history

Run it in the repository that becomes public, ai-money-wire, whose branch
main is a copy of the main of this project's private repository. Criterion 10
reads every commit of main and every version of every file in it. Criterion
11 compares each copied commit with its original. For that, the main of the
private repository must be fetched as archive/main:

    git remote add archive https://github.com/qmalikGH/AI-Money-Map.git
    git fetch archive main

Prints one line per rule, ending in "ok" or "FAILED". The exit code is 1 if
any rule failed. It never prints an address or a number it finds, only where
it is. Needs no key, and no network once the archive is fetched.
"""

import re
import subprocess
import sys
from pathlib import Path

from extraction.check import contact_detail_in

ROOT = Path(__file__).parent.parent
PUBLIC_BRANCH = "main"
ARCHIVE_BRANCH = "archive/main"
ARCHIVE_ADDRESS = "https://github.com/qmalikGH/AI-Money-Map.git"

# The addresses that reach nobody: Anthropic's for the commits of Claude,
# GitHub's for the commits GitHub makes, and the one GitHub gives each account
NO_REPLY = re.compile(
    r"noreply@anthropic\.com|noreply@github\.com"
    r"|(\d+\+)?[\w.-]+@users\.noreply\.github\.com"
)
# The made-up number that an earlier version of tests/test_extraction.py used
# to test the detector of package 004 (criterion 10). Built from two parts, so
# this file holds no number.
MADE_UP_NUMBER = "(212) 555-" + "2368"
MADE_UP_NUMBER_FILE = "tests/test_extraction.py"


def git(root: Path, *args: str, stdin: str = "") -> bytes:
    """What a git command prints, run in the repository at root."""
    return subprocess.run(
        ["git", *args], cwd=root, input=stdin.encode(), capture_output=True, check=True
    ).stdout


def read_objects(root: Path, names: list[str]) -> dict[str, tuple[str, bytes]]:
    """The kind and the content of each object, read with one call of git."""
    output = git(root, "cat-file", "--batch", stdin="".join(f"{n}\n" for n in names))
    objects, position = {}, 0
    for name in names:
        end_of_header = output.index(b"\n", position)
        _, kind, size = output[position:end_of_header].decode().split()
        start = end_of_header + 1
        objects[name] = (kind, output[start : start + int(size)])
        # git ends each content with a newline that is not part of it
        position = start + int(size) + 1
    return objects


def parse_commit(content: bytes) -> dict:
    """The tree, the parents, the author, the committer and the message."""
    header, _, message = content.decode(errors="replace").partition("\n\n")
    commit = {"parents": [], "message": message}
    for line in header.splitlines():
        # A line that starts with a space continues a signature, which a copy
        # does not keep
        if line.startswith(" "):
            continue
        key, _, value = line.partition(" ")
        if key == "tree":
            commit["tree"] = value
        elif key == "parent":
            commit["parents"].append(value)
        elif key in ("author", "committer"):
            name, _, rest = value.partition(" <")
            address, _, date = rest.partition("> ")
            commit[key] = {"name": name, "address": address, "date": date}
    return commit


def read_commits(root: Path, branch: str) -> dict[str, dict]:
    """Every commit in the history of the branch, by its name."""
    names = git(root, "rev-list", branch).decode().split()
    return {
        name: parse_commit(content)
        for name, (_, content) in read_objects(root, names).items()
    }


def has_branch(root: Path, branch: str) -> bool:
    found = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", branch],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return found.returncode == 0


def result(problems: list[str], detail: str) -> tuple[bool, str]:
    """A line of the check: ok without problems, else the problems after the detail."""
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


# Criterion 10


def reaches_someone(line: str, path: str = "") -> bool:
    """Whether a line holds an e-mail address or a telephone number that may
    reach someone.

    The detector of package 004 lets addresses at example.com and the numbers
    555-0100 to 555-0199 pass. Here the no-reply addresses pass as well, and
    the made-up number in the file where the test of the detector used it.
    """
    line = NO_REPLY.sub("", line)
    if path == MADE_UP_NUMBER_FILE:
        line = line.replace(MADE_UP_NUMBER, "")
    return contact_detail_in(line)


def addresses_are_no_reply(commits: dict[str, dict]) -> tuple[bool, str]:
    """Every author and every committer carries a no-reply address."""
    other = [
        name[:7]
        for name, commit in commits.items()
        if not all(
            NO_REPLY.fullmatch(commit[role]["address"])
            for role in ("author", "committer")
        )
    ]
    problems = (
        [f"{len(other)} carry another address: {', '.join(other)}"] if other else []
    )
    return result(problems, f"{len(commits)} commits")


def messages_hold_no_address(commits: dict[str, dict]) -> tuple[bool, str]:
    """No commit message holds an address or a number, except no-reply ones."""
    found = [
        f"{name[:7]} line {number}"
        for name, commit in commits.items()
        for number, line in enumerate(commit["message"].splitlines(), start=1)
        if reaches_someone(line)
    ]
    return result(found, f"{len(commits)} messages")


def files_hold_no_contact_details(root: Path, branch: str) -> tuple[bool, str]:
    """No version of any file in the history holds an address or a number."""
    named = {}
    for line in git(root, "rev-list", "--objects", branch).decode().splitlines():
        name, _, path = line.partition(" ")
        if path:
            named[name] = path
    found, versions = [], 0
    for name, (kind, content) in read_objects(root, list(named)).items():
        if kind != "blob":
            continue
        versions += 1
        text = content.decode(errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            if reaches_someone(line, named[name]):
                found.append(f"{named[name]} line {number} (version {name[:7]})")
    return result(found, f"{versions} versions of files")


# Criterion 11


def same_content(copy: dict, original: dict) -> bool:
    """The same files, message, names and dates. The addresses may differ."""
    return all(
        [
            copy["tree"] == original["tree"],
            copy["message"] == original["message"],
            copy["author"]["name"] == original["author"]["name"],
            copy["author"]["date"] == original["author"]["date"],
            copy["committer"]["name"] == original["committer"]["name"],
            copy["committer"]["date"] == original["committer"]["date"],
        ]
    )


def copy_of(commits: dict[str, dict], original: dict) -> str | None:
    """The commit that is the copy of the original, or None."""
    for name, commit in commits.items():
        if same_content(commit, original):
            return name
    return None


def compare_with_archive(
    copies: dict[str, dict], originals: dict[str, dict], archive_tip: str
) -> tuple[bool, str]:
    """Each original commit has its copy, with the same parents in the same order.

    Starts at the copy of the newest commit of the archive and follows the
    parents of both side by side. Only addresses may differ, only one address
    of the archive is replaced, and only by a no-reply address.
    """
    copy_tip = copy_of(copies, originals[archive_tip])
    if copy_tip is None:
        return False, f"no commit of {PUBLIC_BRANCH} is a copy of {archive_tip[:7]}"
    todo = [(copy_tip, archive_tip)]
    compared, replaced, old_addresses, problems = set(), set(), set(), []
    while todo:
        copy_name, original_name = todo.pop()
        if original_name in compared:
            continue
        compared.add(original_name)
        copy, original = copies[copy_name], originals[original_name]
        if not same_content(copy, original):
            problems.append(f"{copy_name[:7]} is not a copy of {original_name[:7]}")
        if len(copy["parents"]) != len(original["parents"]):
            problems.append(
                f"{copy_name[:7]} has other parents than {original_name[:7]}"
            )
        for role in ("author", "committer"):
            old, new = original[role]["address"], copy[role]["address"]
            if old != new:
                replaced.add(original_name)
                old_addresses.add(old)
                if not NO_REPLY.fullmatch(new):
                    problems.append(f"{copy_name[:7]}: the new address is no no-reply")
        todo += zip(copy["parents"], original["parents"])
    if len(compared) != len(originals):
        problems.append(f"only {len(compared)} of the {len(originals)} commits reached")
    if len(old_addresses) > 1:
        problems.append(f"{len(old_addresses)} different addresses were replaced")
    detail = (
        f"{len(compared)} commits of the archive compared with their copies, "
        f"the address replaced in {len(replaced)}"
    )
    return result(problems, detail)


def main() -> int:
    commits = read_commits(ROOT, PUBLIC_BRANCH)
    results = [
        ("10 the addresses of the commits", addresses_are_no_reply(commits)),
        ("10 the commit messages", messages_hold_no_address(commits)),
        (
            "10 every version of every file",
            files_hold_no_contact_details(ROOT, PUBLIC_BRANCH),
        ),
    ]
    if has_branch(ROOT, ARCHIVE_BRANCH):
        originals = read_commits(ROOT, ARCHIVE_BRANCH)
        tip = git(ROOT, "rev-parse", ARCHIVE_BRANCH).decode().strip()
        comparison = compare_with_archive(commits, originals, tip)
    else:
        missing = (
            f"{ARCHIVE_BRANCH} is missing. Fetch it with: git remote add archive "
            f"{ARCHIVE_ADDRESS} && git fetch archive main"
        )
        comparison = (False, missing)
    results.append(("11 the copy and the archive", comparison))
    for name, (ok, detail) in results:
        print(f"{name}: {detail} ... {'ok' if ok else 'FAILED'}")
    return 0 if all(ok for _, (ok, _) in results) else 1


if __name__ == "__main__":
    sys.exit(main())
