"""Tests for the rules of the check program and for the numbers of the report."""

import pytest

from source_check import check, report


def log_row(run, sent_at, address="https://www.sec.gov/a.txt"):
    return {"run": run, "sent_at": sent_at, "address": address}


# Requests


def test_requests_per_run():
    log = [log_row("r1", f"2026-12-05T10:00:{s:02d}.000+00:00") for s in range(3)]
    assert check.requests_per_run(log)[0]
    too_many = [log_row("r1", "")] * (check.MAX_REQUESTS_PER_RUN + 1)
    assert not check.requests_per_run(too_many)[0]


def test_shortest_gap():
    log = [
        log_row("r1", "2026-12-05T10:00:00.000+00:00"),
        log_row("r2", "2026-12-05T10:00:01.000+00:00"),
    ]
    assert check.shortest_gap(log)[0]
    log.append(log_row("r2", "2026-12-05T10:00:01.900+00:00"))
    assert not check.shortest_gap(log)[0]


def test_repeated_addresses_count_only_within_one_run():
    log = [log_row("r1", ""), log_row("r2", "")]
    assert check.repeated_addresses(log)[0]
    log.append(log_row("r2", ""))
    assert not check.repeated_addresses(log)[0]


# Labels


def label(accession, label="yes", quote="The Company signed a lease.", **facts):
    row = {
        "accession": accession,
        "label": label,
        "other_party": "named",
        "amount": "exact",
        "status": "definitive",
        "quote": quote,
    }
    row.update(facts)
    return row


def test_labels_complete():
    labelling = [{"accession": "a"}, {"accession": "b"}]
    assert check.labels_complete(labelling, [label("a"), label("b", "no", "")])[0]


@pytest.mark.parametrize(
    "labels",
    [
        [label("a")],  # b is missing
        [label("a"), label("b", "maybe")],  # not a label
        [label("a"), label("b", "borderline", "")],  # borderline without a quote
        [label("a"), label("b", quote="word " * 31)],  # quote too long
        [label("a"), label("b", amount="a lot")],  # not a fact
    ],
)
def test_labels_not_complete(labels):
    labelling = [{"accession": "a"}, {"accession": "b"}]
    assert not check.labels_complete(labelling, labels)[0]


def test_contact_details_are_found(tmp_path):
    (tmp_path / "clean.csv").write_text("accession,quote\n1,The Company signed.\n")
    assert check.contact_details(tmp_path)[0]
    (tmp_path / "mail.csv").write_text("quote\nWrite to someone@example.com\n")
    assert not check.contact_details(tmp_path)[0]
    (tmp_path / "mail.csv").write_text("quote\nCall (212) 555-0100\n")
    assert not check.contact_details(tmp_path)[0]


# Report


def test_wilson_interval_of_12_of_15():
    low, high = report.wilson_interval(12, 15)
    assert (round(low, 3), round(high, 3)) == (0.548, 0.930)


@pytest.mark.parametrize(
    "days, start", [(14, "14 or more"), (13, "6 to 13"), (5, "5 or")]
)
def test_bands_of_t1(days, start):
    assert report.band_t1(days).startswith(start)


@pytest.mark.parametrize("agreements, start", [(12, "12 or more"), (11, "11 or fewer")])
def test_bands_of_t3(agreements, start):
    assert report.band_t3(agreements).startswith(start)


def test_agreements_count_the_same_labels():
    labels = [label("a", "yes"), label("b", "no", ""), label("c", "borderline")]
    q_labels = [
        {"accession": "a", "label": "yes"},
        {"accession": "b", "label": "borderline"},
        {"accession": "c", "label": "borderline"},
    ]
    assert report.agreements(labels, q_labels) == 2


@pytest.mark.parametrize("agreements, marked", [(11, True), (12, False)])
def test_labels_are_marked_not_reliable_below_12_agreements(agreements, marked):
    labelling = [
        {"accession": "a", "group": "A", "filed": "2026-11-02"},
        {"accession": "b", "group": "B", "filed": "2026-11-03"},
    ]
    labels = [label("a"), label("b", "no", "")]
    part = report.labels_part(labelling, labels, 19, report.reliable(agreements))
    assert ("not reliable" in "\n".join(part).lower()) == marked


def test_the_numbers_file_matches_the_data_files():
    # Fails if a data file changed and the report was not run again.
    assert report.NUMBERS_PATH.read_text() == report.build_report()


# Coverage


DEAL = {
    "id": "d1",
    "announced": "2026-06-15",
    "providers": "Acme",
    "buyers": "Private Lab",
    "financiers": "",
}
CIKS = {"Acme": "123", "Private Lab": "none"}
CANDIDATES = {("d1", "a1")}


def outcome(number, form="8-K", items="1.01,9.01", filed="2026-06-20", **rest):
    row = {
        "deal": "d1",
        "outcome": number,
        "accession": "a1",
        "form": form,
        "items": items,
        "filed": filed,
        "party_not_named": "no",
        "quote": "Acme entered into a lease with Private Lab.",
    }
    row.update(rest)
    return row


@pytest.mark.parametrize(
    "row",
    [
        outcome("1"),
        outcome("2", items="7.01,9.01"),
        outcome("3", form="10-Q", items="", filed="2026-10-13"),
        outcome("3", form="424B4", items="", filed="2026-10-13"),  # a prospectus
        outcome("4", accession="", form="", items="", filed="", quote=""),
    ],
)
def test_outcomes_that_keep_the_rules(row):
    assert check.outcome_problems(row, DEAL, CIKS, CANDIDATES) == []


@pytest.mark.parametrize(
    "row",
    [
        outcome("1", items="7.01,9.01"),  # no item 1.01
        outcome("1", filed="2026-07-16"),  # 31 days after
        outcome("2"),  # has item 1.01, so it is outcome 1
        outcome("3", form="10-Q", items="", filed="2026-10-14"),  # 121 days after
        outcome("3"),  # an 8-K is not another form
        outcome("3", form="424B5", items=""),  # a prospectus for debt
        outcome("1", accession="a2"),  # not a filing searched for the deal
        outcome("1", quote=""),  # no quote
        outcome("1", party_not_named=""),  # not marked
        outcome(
            "5", accession="", form="", items="", filed="", quote=""
        ),  # Acme has a CIK
        outcome("6"),  # not an outcome
    ],
)
def test_outcomes_that_break_the_rules(row):
    assert check.outcome_problems(row, DEAL, CIKS, CANDIDATES)


def test_outcome_4_needs_a_party_with_a_cik():
    row = outcome("4", accession="", form="", items="", filed="", quote="")
    assert check.outcome_problems(
        row, DEAL, {"Acme": "none", "Private Lab": "none"}, set()
    )


def test_every_deal_needs_exactly_one_outcome():
    searched = [{"deal": "d1", "accession": "a1"}]
    assert check.coverage_complete([DEAL], CIKS, searched, [outcome("1")])[0]
    assert not check.coverage_complete([DEAL], CIKS, searched, [])[0]
    assert not check.coverage_complete(
        [DEAL], CIKS, searched, [outcome("1"), outcome("1")]
    )[0]


@pytest.mark.parametrize(
    "share, start",
    [
        (0.70, "70 % or more"),
        (0.6999, "40 % to"),
        (0.40, "40 % to"),
        (0.3999, "under 40"),
    ],
)
def test_bands_of_t2(share, start):
    assert report.band_t2(share).startswith(start)


# The probe on GitHub


def probe_row(run_id, conclusion="success", statuses=("200", "200", "200"), **rest):
    hosts = ["www.sec.gov", "data.sec.gov", "efts.sec.gov"]
    return (
        {
            "run_id": run_id,
            "event": "schedule",
            "started_at": f"2026-12-06T{run_id}:49:30Z",
            "conclusion": conclusion,
        }
        | dict(zip(hosts, statuses))
        | rest
    )


SCHEDULE = [
    {
        "cron": "17 * 6 12 *",
        "in_force_from": "2026-12-06T08:00:00Z",
        "in_force_until": "2026-12-06T10:00:00Z",
    },
    {
        "cron": "30 * * * *",
        "in_force_from": "2026-12-06T10:00:00Z",
        "in_force_until": "2026-12-06T11:00:00Z",
    },
]


@pytest.mark.parametrize(
    "share, start",
    [
        (0.90, "90 % or more"),
        (0.8999, "50 % to"),
        (0.50, "50 % to"),
        (0.4999, "under 50"),
    ],
)
def test_bands_of_t4(share, start):
    assert report.band_t4(share).startswith(start)


def test_probe_runs_that_keep_the_rules():
    rows = [
        probe_row("08", event="push"),
        probe_row("09"),
        probe_row("10", "failure", ("200", "503", "200")),
    ]
    assert check.probe_runs_complete(rows)[0]


@pytest.mark.parametrize(
    "last_row",
    [
        probe_row("08"),  # listed twice
        probe_row("10", "success", ("200", "503", "200")),  # green, but a 503
        probe_row("10", "failure"),  # red, but three times 200
        probe_row("10", event="workflow_dispatch"),  # started by hand
    ],
)
def test_probe_runs_that_break_the_rules(last_row):
    rows = [probe_row("08"), probe_row("09")]
    assert not check.probe_runs_complete(rows + [last_row])[0]


def test_the_probe_schedule_has_no_gap():
    assert check.probe_schedule_complete(SCHEDULE)[0]
    gap = [SCHEDULE[0], SCHEDULE[1] | {"in_force_from": "2026-12-06T10:05:00Z"}]
    assert not check.probe_schedule_complete(gap)[0]
    backwards = [SCHEDULE[0] | {"in_force_until": "2026-12-06T07:00:00Z"}]
    assert not check.probe_schedule_complete(backwards)[0]
    assert not check.probe_schedule_complete([])[0]


def test_probe_part_without_scheduled_runs_measures_no_t4():
    runs = [probe_row("08", event="push")]
    text = "\n".join(report.probe_part(runs, SCHEDULE))
    assert "Test runs started by a push: 1. All three hosts answered 200" in text
    assert "was due to start the probe: 3," in text  # 08:17, 09:17, 10:30
    assert "Runs started by the schedule: 0." in text
    assert "Threshold T4 is not measured" in text


def test_probe_part_counts_runs_with_200_from_all_three_hosts():
    runs = [probe_row("10"), probe_row("11", "failure", ("200", "", ""))]
    text = "\n".join(report.probe_part(runs, SCHEDULE))
    assert "All three hosts answered 200 in 1 of 2 runs (50.0 %)." in text
    assert "| data.sec.gov | - | 1 |" in text
    assert "Threshold T4: 50 % to under 90 %" in text


def test_every_party_is_mapped_once():
    mapping = [
        {"party": "Acme", "cik": "123", "reason": "In the list"},
        {"party": "Private Lab", "cik": "none", "reason": "No entry"},
    ]
    assert check.parties_mapped([DEAL], mapping)[0]
    assert not check.parties_mapped([DEAL], mapping[:1])[0]
    assert not check.parties_mapped(
        [DEAL], [mapping[0], {"party": "Private Lab", "cik": "?", "reason": "x"}]
    )[0]
