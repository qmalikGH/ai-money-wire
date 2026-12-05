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
