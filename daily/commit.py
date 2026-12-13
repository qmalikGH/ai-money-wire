"""Commit what the daily run wrote, and nothing else (spec 008, criterion 10).

Usage:
    python -m daily.commit

The workflow .github/workflows/daily.yml calls it after the daily run. It
commits the changed files if every one of them is a file the run may change:
data, logs, the numbers file, the page. If any other file changed, it commits
nothing and ends with exit code 1. It does not push. The workflow does that.

The commit is made in the name of GitHub's account for workflows, and its
message starts with "run:".
"""

import subprocess
import sys
from pathlib import Path

from daily.files import RUN_LOG_PATH
from extraction.files import read_rows
from source_check.sec_client import PROJECT_FOLDER

# What a commit of the daily run may change
ALLOWED_FOLDERS = (
    "collector/data/",
    "extraction/data/",
    "fields/data/",
    "deals/data/",
    "daily/data/",
    "page/site/",
)
ALLOWED_FILES = ("docs/extraction-numbers.md",)

# GitHub's account for workflows. Its address is put together here, so that
# no file of this repository holds an e-mail address.
BOT = "github-actions[bot]"
BOT_ADDRESS = f"41898282+{BOT}" + "@users.noreply.github.com"


def git(folder: Path, *words: str) -> str:
    result = subprocess.run(
        ["git", *words], cwd=folder, capture_output=True, text=True, check=True
    )
    return result.stdout


def changed_paths(folder: Path) -> list[str]:
    """Every file that differs from the last commit, new files included."""
    # One entry per file, ended by a zero byte: two letters, a blank, the path
    status = git(folder, "status", "--porcelain", "-z", "--untracked-files=all")
    return sorted(entry[3:] for entry in status.split("\0") if entry)


def may_be_committed(path: str) -> bool:
    return path in ALLOWED_FILES or path.startswith(ALLOWED_FOLDERS)


def message(run_log: Path) -> str:
    """One line from the last row of the daily run's log."""
    rows = read_rows(run_log)
    if not rows:
        return "run: no row in the log of the daily run"
    row = rows[-1]
    return (
        f"run: {row['outcome']}. {row['fetched']} filings fetched, "
        f"{row['answered']} answered, {row['new_rows']} new rows on the page "
        f"({row['run']})"
    )


def commit(folder: Path = PROJECT_FOLDER, run_log: Path = RUN_LOG_PATH) -> int:
    changed = changed_paths(folder)
    refused = [path for path in changed if not may_be_committed(path)]
    if refused:
        print("Nothing was committed. The run may not change these files:")
        for path in refused:
            print(f"  {path}")
        return 1
    if not changed:
        print("Nothing changed, so there is nothing to commit.")
        return 0

    git(folder, "add", "--", *changed)
    identity = ["-c", f"user.name={BOT}", "-c", f"user.email={BOT_ADDRESS}"]
    git(folder, *identity, "commit", "-q", "-m", message(run_log))
    print(f"Committed {len(changed)} files: {message(run_log)}")
    return 0


if __name__ == "__main__":
    sys.exit(commit())
