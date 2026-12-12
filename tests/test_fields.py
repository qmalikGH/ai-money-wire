"""Tests for the fields of package 009. None of them sends a request."""

from fields import sets
from fields.files import FOR_INSTRUCTIONS, FOR_TEST


def answer(accession: str, label: str, status: str = "answered") -> dict:
    return {"accession": accession, "model": "haiku", "status": status, "label": label}


def filing(accession: str, day: str) -> dict:
    return {"accession": accession, "cik": "1", "day": day}


def labelled(accession: str, filed: str = "2026-11-10") -> dict:
    return {"accession": accession, "cik": "2", "filed": filed}


# Enough filings of the measurement set to draw 14 from
MEASUREMENT = [f"M{number:02d}" for number in range(20)]


def drawn_sets(december_answers, filings, extra_measurement=()):
    names = [*MEASUREMENT, *extra_measurement]
    return sets.set_rows(
        december_answers,
        filings,
        [answer(name, "yes") for name in names],
        [labelled(name) for name in names],
    )


def test_only_rows_of_the_page_are_in_the_sets():
    rows = drawn_sets(
        [
            answer("D1", "yes"),
            answer("D2", "borderline"),
            answer("D3", "no"),
            answer("D4", "", status="failed"),
        ],
        [filing(name, "2026-12-03") for name in ("D1", "D2", "D3", "D4")],
    )
    december = [row["accession"] for row in rows if row["month"] == "2026-12"]
    assert december == ["D1", "D2"]


def test_a_row_of_a_later_filing_day_is_not_in_the_sets():
    rows = drawn_sets(
        [answer("D1", "yes"), answer("D2", "yes")],
        [filing("D1", "2026-12-11"), filing("D2", "2026-12-14")],
    )
    assert "D2" not in [row["accession"] for row in rows]


def test_fourteen_filings_of_the_measurement_set_are_for_the_instructions():
    rows = drawn_sets([answer("D1", "yes")], [filing("D1", "2026-12-01")])
    uses = {row["accession"]: row["use"] for row in rows}
    assert sum(use == FOR_INSTRUCTIONS for use in uses.values()) == 14
    # A row of December is always in the test set
    assert uses["D1"] == FOR_TEST


def test_a_filing_in_both_groups_counts_once_as_a_row_of_december():
    rows = drawn_sets(
        [answer("D1", "yes")], [filing("D1", "2026-12-01")], extra_measurement=["D1"]
    )
    both = [row for row in rows if row["accession"] == "D1"]
    assert len(both) == 1
    assert (both[0]["month"], both[0]["use"]) == ("2026-12", FOR_TEST)


def test_the_draw_is_the_same_every_time():
    december = [answer("D1", "yes")]
    filings = [filing("D1", "2026-12-01")]
    assert drawn_sets(december, filings) == drawn_sets(december, filings)


def test_the_stored_sets_are_what_the_draw_gives_from_the_stored_answers():
    from collector.files import DATA_FOLDER as COLLECTOR_DATA_FOLDER
    from collector.files import read_rows
    from extraction.files import DATA_FOLDER, MEASUREMENT_SET_NAME
    from fields.files import SETS_PATH

    rows = sets.set_rows(
        read_rows(DATA_FOLDER / "answers-2026-12.csv"),
        read_rows(COLLECTOR_DATA_FOLDER / "filings-2026-12.csv"),
        read_rows(DATA_FOLDER / MEASUREMENT_SET_NAME),
        read_rows(sets.LABELLED_SET_PATH),
    )
    assert rows == read_rows(SETS_PATH)
    assert len(rows) == 85
    assert sum(row["use"] == FOR_TEST for row in rows) == 71
