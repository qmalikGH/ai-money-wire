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


def test_t5_needs_16_of_20():
    assert report.band_t5(16).startswith("16 or more")
    assert report.band_t5(15).startswith("15 or fewer")


def test_the_report_waits_for_q_without_his_labels():
    lines = report.agreement_part([set_row("a", for_q="yes")], {"a": "no"}, None, {})
    assert lines[-1] == "Q's labels are not in yet."


def test_t5_counts_only_filings_of_part_k_or_with_an_ai_word():
    labelled_set = [
        set_row("k", part_k="yes", for_q="yes"),
        set_row("word", part_r="yes", for_q="yes"),
        set_row("plain", part_r="yes", for_q="yes"),
        set_row("not_for_q", part_r="yes"),
    ]
    claude = {"k": "yes", "word": "no", "plain": "no", "not_for_q": "no"}
    q = {"k": "yes", "word": "borderline", "plain": "no"}
    words = {"k": True, "word": True, "plain": False, "not_for_q": False}
    lines = report.agreement_part(labelled_set, claude, q, words)
    assert "1 of 2 with the same label" in lines[2]
    assert "The other filings: 1 of 1" in lines[3]
    assert "All of Q's filings: 2 of 3" in lines[4]
    assert "15 or fewer" in lines[-1]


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
