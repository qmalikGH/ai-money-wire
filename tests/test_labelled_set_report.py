"""Tests for package 002: the check program and the report program."""

from labelled_set import check, report


def label(accession, value="no", quote="", document=""):
    return {
        "accession": accession,
        "label": value,
        "other_party": "absent",
        "amount": "none",
        "status": "none",
        "quote": quote,
        "document": document,
        "reason": "No agreement is reported.",
    }


def set_row(accession, part_r="no", part_k="no", part_p="no", for_q="no"):
    return {
        "accession": accession,
        "part_r": part_r,
        "part_k": part_k,
        "part_p": part_p,
        "for_q": for_q,
    }


# The check program


def test_labels_are_complete_when_every_filing_has_one():
    labelled_set = [set_row("a"), set_row("b")]
    labels = [label("a"), label("b", "yes", "An agreement for AI chips", "x.htm")]
    ok, detail = check.labels_complete(labelled_set, labels)
    assert ok, detail


def test_a_filing_without_a_label_is_reported():
    ok, detail = check.labels_complete([set_row("a"), set_row("b")], [label("a")])
    assert not ok
    assert "missing ['b']" in detail


def test_a_yes_needs_a_quote_and_its_document():
    ok, detail = check.labels_complete([set_row("a")], [label("a", "yes", "A quote")])
    assert not ok
    assert "no document" in detail


def test_a_no_with_a_quote_is_reported():
    ok, detail = check.labels_complete(
        [set_row("a")], [label("a", "no", "A quote", "x.htm")]
    )
    assert not ok
    assert "a 'no' with a quote" in detail


# The report program


def test_q_labels_of_package_001_are_compared_with_the_labels_now():
    labels = {"a": "yes", "b": "no", "c": "borderline"}
    q_labels_001 = {"a": "yes", "b": "borderline", "c": "borderline"}
    lines = report.q_part(labels, q_labels_001)
    assert "give the same label to 2 of 3 of them" in lines[2]
    assert lines[-1] == "| b | borderline | no |"


def test_part_p_counts_the_labels_that_differ_from_package_001():
    labelled_set = [set_row(name, part_p="yes") for name in ("a", "b", "c")]
    now = {"a": "yes", "b": "borderline", "c": "no"}
    before = {"a": "yes", "b": "yes", "c": "borderline"}
    lines = report.part_p_part(labelled_set, now, before)
    assert "2 of 3 labels differ from package 001" in lines[2]
    assert "| yes | 1 | 1 | 0 |" in lines
    assert "| borderline | 0 | 0 | 1 |" in lines


def test_expected_yes_per_filing_day_is_the_share_times_filings_per_day():
    labelled_set = [set_row(f"r{n}", part_r="yes") for n in range(100)]
    labels = {f"r{n}": "yes" if n < 2 else "no" for n in range(100)}
    # 600 filings on 2 filing days: 300 per day, 2 % of them is 6.0
    source = [{"day": "2026-11-02" if n % 2 else "2026-11-03"} for n in range(600)]
    lines = report.part_r_part(labelled_set, labels, source)
    assert lines[-1].startswith("- Expected yes per filing day: 6.0 (95 % interval")


def test_running_the_report_again_changes_nothing(tmp_path):
    path = tmp_path / "numbers.md"
    report.write_report(path)
    first = path.read_text()
    report.write_report(path)
    assert path.read_text() == first


def test_the_numbers_file_of_package_002_matches_the_data_files():
    # Fails if a data file changed and the report was not run again (spec 006).
    assert report.NUMBERS_PATH.read_text() == report.build_report()
