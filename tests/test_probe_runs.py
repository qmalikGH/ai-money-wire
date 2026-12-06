"""Tests for the runs of the probe and for the times its schedule was due."""

from datetime import UTC, datetime

import pytest

from source_check import probe_runs

# How a probe log looks on GitHub: a time in front of every line
GREEN_LOG = """\
2026-12-06T10:49:28.1Z ##[group]Run python3 -m source_check.probe
2026-12-06T10:49:31.1Z www.sec.gov: 200
2026-12-06T10:49:32.2Z data.sec.gov: 200
2026-12-06T10:49:33.3Z efts.sec.gov: 200
2026-12-06T10:49:33.4Z Run probe-20261206T104930Z: all three answered 200: yes
"""

REFUSED_LOG = """\
2026-12-06T11:49:31.1Z www.sec.gov: 403
2026-12-06T11:59:32.2Z data.sec.gov: 429
2026-12-06T11:59:32.3Z efts.sec.gov: not asked. The SEC refused two requests. The run ends.
"""


def test_statuses_of_a_green_run():
    assert probe_runs.statuses_in_log(GREEN_LOG) == {
        "www.sec.gov": "200",
        "data.sec.gov": "200",
        "efts.sec.gov": "200",
    }


def test_statuses_after_two_refusals():
    assert probe_runs.statuses_in_log(REFUSED_LOG) == {
        "www.sec.gov": "403",
        "data.sec.gov": "429",
        "efts.sec.gov": "not asked",
    }


def test_a_host_the_probe_never_printed_has_no_status():
    # For example, the job failed before the probe started
    assert probe_runs.statuses_in_log("2026-12-06T12:49:31.1Z Error\n") == {
        "www.sec.gov": "",
        "data.sec.gov": "",
        "efts.sec.gov": "",
    }


def run(run_id, started_at, conclusion="success", **rest):
    return {
        "id": run_id,
        "event": "schedule",
        "status": "completed",
        "conclusion": conclusion,
        "run_started_at": started_at,
    } | rest


def test_rows_are_sorted_by_start(tmp_path):
    (tmp_path / "2.log").write_text(GREEN_LOG)
    (tmp_path / "1.log").write_text(REFUSED_LOG)
    rows = probe_runs.probe_runs(
        [
            run(2, "2026-12-06T10:49:28Z"),
            run(1, "2026-12-06T09:49:28Z", "failure", event="push"),
        ],
        tmp_path,
    )
    assert [row["run_id"] for row in rows] == ["1", "2"]
    assert [row["event"] for row in rows] == ["push", "schedule"]
    assert [probe_runs.all_answered_200(row) for row in rows] == [False, True]


@pytest.mark.parametrize(
    "bad_run",
    [
        run(1, "2026-12-06T10:49:28Z", event="workflow_dispatch"),  # started by hand
        run(1, "2026-12-06T10:49:28Z", status="in_progress"),  # not ended yet
        run(9, "2026-12-06T10:49:28Z"),  # no log saved
    ],
)
def test_incomplete_input_is_refused(tmp_path, bad_run):
    (tmp_path / "1.log").write_text(GREEN_LOG)
    with pytest.raises(ValueError):
        probe_runs.probe_runs([bad_run], tmp_path)


# When the schedule was due


def at(text):
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


@pytest.mark.parametrize(
    "cron, moment, fires",
    [
        ("17 8-23 6 12 *", "2026-12-06T08:17", True),
        ("17 8-23 6 12 *", "2026-12-06T07:17", False),  # hour before the range
        ("17 8-23 6 12 *", "2026-12-07T08:17", False),  # another day
        ("30 * * * *", "2026-12-06T13:30", True),
        ("30 * * * *", "2026-12-06T13:31", False),
        ("0 9 * * 1", "2026-12-07T09:00", True),  # a Monday
        ("0 9 * * 1", "2026-12-06T09:00", False),  # a Sunday
    ],
)
def test_cron_matches(cron, moment, fires):
    assert probe_runs.cron_matches(cron, at(moment)) == fires


@pytest.mark.parametrize("cron", ["*/15 * * * *", "0 9,17 * * *", "0 9 * *"])
def test_forms_the_program_does_not_read_are_refused(cron):
    with pytest.raises(ValueError):
        probe_runs.cron_matches(cron, at("2026-12-06T09:00"))


def line(cron, start, end):
    return {"cron": cron, "in_force_from": start, "in_force_until": end}


def test_due_times_count_only_while_a_line_is_on_main():
    schedule = [
        # On main from 08:16:30, so 08:17 counts; replaced at 10:00:10
        line("17 * 6 12 *", "2026-12-06T08:16:30Z", "2026-12-06T10:00:10Z"),
        # Reached main at 10:00:10, so 10:00 does not count
        line("0 * 6 12 *", "2026-12-06T10:00:10Z", "2026-12-06T12:00:00Z"),
    ]
    assert probe_runs.due_times(schedule) == [
        {"due_at": "2026-12-06T08:17Z", "cron": "17 * 6 12 *"},
        {"due_at": "2026-12-06T09:17Z", "cron": "17 * 6 12 *"},
        {"due_at": "2026-12-06T11:00Z", "cron": "0 * 6 12 *"},
    ]
