"""Tests for reading the probe's scheduled runs from what GitHub's API returned."""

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
        [run(2, "2026-12-06T10:49:28Z"), run(1, "2026-12-06T09:49:28Z", "failure")],
        tmp_path,
    )
    assert [row["run_id"] for row in rows] == ["1", "2"]
    assert [probe_runs.all_answered_200(row) for row in rows] == [False, True]


@pytest.mark.parametrize(
    "bad_run",
    [
        run(1, "2026-12-06T10:49:28Z", event="push"),  # not started by the schedule
        run(1, "2026-12-06T10:49:28Z", status="in_progress"),  # not ended yet
        run(9, "2026-12-06T10:49:28Z"),  # no log saved
    ],
)
def test_incomplete_input_is_refused(tmp_path, bad_run):
    (tmp_path / "1.log").write_text(GREEN_LOG)
    with pytest.raises(ValueError):
        probe_runs.probe_runs([bad_run], tmp_path)
