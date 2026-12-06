"""Threshold T4 of spec 001: the scheduled runs of the probe on GitHub.

Usage:
    python -m source_check.probe_runs RUNS_FILE LOGS_FOLDER

Needs no network. It reads what was saved from GitHub's API with the gh
command line tool, into a folder outside the repository:

- RUNS_FILE: the list of the probe's scheduled runs
      gh api "repos/qmalikGH/AI-Money-Map/actions/workflows/sec-probe.yml/runs?event=schedule&per_page=100" > runs.json
- LOGS_FOLDER: the log of each run's job, saved as <run id>.log
      gh api "repos/qmalikGH/AI-Money-Map/actions/runs/<run id>/jobs" --jq ".jobs[0].id"
      gh api "repos/qmalikGH/AI-Money-Map/actions/jobs/<job id>/logs" > <run id>.log

Writes data/probe_runs.csv: one row per scheduled run, with its start, its
conclusion on GitHub, and the status each SEC host answered, as the probe
printed it. GitHub deletes logs after a while, so the file keeps the statuses.
A host without a status line in the log gets an empty cell: the probe did not
get as far as asking it.
"""

import csv
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from source_check.probe import ADDRESSES
from source_check.sec_client import PACKAGE_FOLDER

PROBE_RUNS_PATH = PACKAGE_FOLDER / "data" / "probe_runs.csv"

# The three hosts, in the order the probe asks them
HOSTS = [urlsplit(address).hostname for address in ADDRESSES]
PROBE_RUNS_COLUMNS = ["run_id", "started_at", "conclusion", *HOSTS]

# A line the probe prints, behind the time GitHub puts in front of every line:
# "2026-12-06T10:49:31.0553245Z www.sec.gov: 200"
STATUS_LINE = re.compile(
    r"^\S+ (" + "|".join(re.escape(host) for host in HOSTS) + r"): (.+)$"
)


def statuses_in_log(log: str) -> dict[str, str]:
    """The status each host answered in one run, as the probe printed it."""
    statuses = dict.fromkeys(HOSTS, "")
    for line in log.splitlines():
        match = STATUS_LINE.match(line.strip())
        if match:
            host, status = match.groups()
            # The probe prints "not asked." and a reason after two refusals
            statuses[host] = "not asked" if status.startswith("not asked") else status
    return statuses


def all_answered_200(row: dict) -> bool:
    return all(row[host] == "200" for host in HOSTS)


def probe_runs(runs: list[dict], logs_folder: Path) -> list[dict]:
    """One row per scheduled run, sorted by start. Refuses incomplete input."""
    rows = []
    for run in runs:
        if run["event"] != "schedule":
            raise ValueError(f"Run {run['id']} was not started by the schedule")
        if run["status"] != "completed":
            raise ValueError(f"Run {run['id']} has not ended yet. Wait for it.")
        log_path = Path(logs_folder) / f"{run['id']}.log"
        if not log_path.exists():
            raise ValueError(f"No log saved for run {run['id']}: {log_path}")
        rows.append(
            {
                "run_id": str(run["id"]),
                "started_at": run["run_started_at"],
                "conclusion": run["conclusion"],
            }
            | statuses_in_log(log_path.read_text(errors="replace"))
        )
    return sorted(rows, key=lambda row: row["started_at"])


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    runs_file, logs_folder = Path(argv[0]), Path(argv[1])
    runs = json.loads(runs_file.read_text())
    if runs["total_count"] != len(runs["workflow_runs"]):
        raise ValueError("The list holds only one page of runs. Save all of them.")
    rows = probe_runs(runs["workflow_runs"], logs_folder)

    with PROBE_RUNS_PATH.open("w", newline="") as file:
        writer = csv.DictWriter(file, PROBE_RUNS_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    green = sum(all_answered_200(row) for row in rows)
    print(
        f"Wrote {PROBE_RUNS_PATH.relative_to(PACKAGE_FOLDER.parent)}: "
        f"{len(rows)} scheduled runs, {green} with status 200 from all three hosts"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
