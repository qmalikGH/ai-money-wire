"""The corrections of stored fields (page/corrections.py, spec 019)."""

from page.corrections import CORRECTIONS, corrected, read_corrections


def test_a_correction_changes_its_field_of_its_filing_and_nothing_else(tmp_path):
    path = tmp_path / "corrections.csv"
    path.write_text(
        "accession,field,value,reason\n1,who_pays,not stated,several customers\n",
        encoding="utf-8",
    )
    rows = [
        {"accession": "1", "who_pays": "the other party", "kind": "capacity"},
        {"accession": "2", "who_pays": "the other party", "kind": "capacity"},
    ]

    assert corrected(rows, path) == [
        {"accession": "1", "who_pays": "not stated", "kind": "capacity"},
        {"accession": "2", "who_pays": "the other party", "kind": "capacity"},
    ]
    # The rows that were read stay as they are
    assert rows[0]["who_pays"] == "the other party"


def test_every_correction_says_why():
    for row in read_corrections(CORRECTIONS):
        assert row["accession"] and row["field"] and len(row["reason"]) > 40, row
