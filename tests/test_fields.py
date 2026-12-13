"""Tests for the fields of package 009. None of them sends a request."""

from pathlib import Path

from collector.files import DATA_FOLDER as COLLECTOR_DATA_FOLDER
from collector.files import read_rows, store_cut
from extraction.files import DATA_FOLDER, MEASUREMENT_SET_NAME
from fields import reference, sets, values
from fields.files import FOR_INSTRUCTIONS, FOR_TEST, REFERENCE_COLUMNS, SETS_PATH
from source_check.text import Document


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
    rows = sets.set_rows(
        read_rows(DATA_FOLDER / "answers-2026-12.csv"),
        read_rows(COLLECTOR_DATA_FOLDER / "filings-2026-12.csv"),
        read_rows(DATA_FOLDER / MEASUREMENT_SET_NAME),
        read_rows(sets.LABELLED_SET_PATH),
    )
    assert rows == read_rows(SETS_PATH)
    assert len(rows) == 85
    assert sum(row["use"] == FOR_TEST for row in rows) == 71


# The values, and the check of recorded fields


FIELDS_DOCUMENT = Path(__file__).parent.parent / "docs" / "fields.md"
MAIN = "main.htm"
TEXT = (
    "On December 1, the Company entered into a lease with Example Cloud Inc. "
    "Example Cloud will pay the Company $220 million for AI computing capacity."
)


def recorded(**changes) -> dict:
    """A row as the reference holds it, right in every field."""
    row = dict.fromkeys(REFERENCE_COLUMNS, "")
    row.update(
        accession="A",
        other_party="Example Cloud Inc. | Example Cloud",
        other_party_quote="entered into a lease with Example Cloud Inc.",
        other_party_document=MAIN,
        who_pays="the other party",
        who_pays_quote="Example Cloud will pay the Company $220 million",
        who_pays_document=MAIN,
        kind="capacity",
        kind_quote="for AI computing capacity",
        kind_document=MAIN,
        amount_stated="exact",
        amount="220000000",
        amount_unit="USD",
        amount_quote="$220 million",
        amount_document=MAIN,
        status="definitive",
        status_quote="the Company entered into a lease",
        status_document=MAIN,
        further_agreements="no",
        note="The lease is the only agreement.",
    )
    row.update(changes)
    return row


def cut() -> list[Document]:
    return [Document(type="8-K", file_name=MAIN, text=TEXT)]


def test_every_value_of_the_programs_stands_in_the_document_of_the_fields():
    text = FIELDS_DOCUMENT.read_text()
    for value in (
        *values.WHO_PAYS,
        *values.KINDS,
        *values.AMOUNT_STATED,
        *values.STATUSES,
        values.AN_INDIVIDUAL,
    ):
        assert f'"{value}"' in text, value


def test_a_row_that_is_right_has_no_problem():
    assert reference.row_problems(recorded(), cut()) == []


def test_a_value_that_the_document_does_not_allow_is_a_problem():
    assert reference.row_problems(recorded(kind="lease"), cut()) == [
        "the kind: 'lease' is no value of the field"
    ]
    assert reference.row_problems(recorded(amount="220 million"), cut()) == [
        "the amount: '220 million' is no number in full"
    ]
    assert reference.row_problems(recorded(amount_unit="dollars"), cut()) == [
        "the amount: 'dollars' is no unit"
    ]


def test_a_quote_has_to_stand_word_for_word_in_the_document_it_names():
    changed = recorded(kind_quote="for AI compute capacity")
    assert reference.row_problems(changed, cut()) == [
        f"kind: the quote does not stand word for word in {MAIN}"
    ]
    other_document = recorded(kind_document="press.htm")
    assert reference.row_problems(other_document, cut()) == [
        "kind: the quote names no document of the cut"
    ]


def test_only_spaces_and_line_breaks_may_differ_in_a_quote():
    row = recorded(kind_quote="for  AI\ncomputing capacity")
    assert reference.row_problems(row, cut()) == []


def test_a_value_needs_a_quote_and_not_stated_has_none():
    assert reference.row_problems(recorded(status_quote=""), cut()) == [
        "status: no quote"
    ]
    unclear = recorded(status="unclear")
    assert reference.row_problems(unclear, cut()) == [
        "status: a quote for a value that has none"
    ]
    unclear.update(status_quote="", status_document="")
    assert reference.row_problems(unclear, cut()) == []


def test_an_amount_none_has_no_number_and_no_quote():
    none = recorded(
        amount_stated="none",
        amount="",
        amount_unit="",
        amount_quote="",
        amount_document="",
    )
    assert reference.row_problems(none, cut()) == []
    assert reference.row_problems(recorded(amount_stated="none"), cut()) == [
        'the amount is "none" and has a number or a unit'
    ]


def test_a_quote_of_more_than_thirty_words_is_a_problem():
    long_text = " ".join(["word"] * 31)
    docs = [Document(type="8-K", file_name=MAIN, text=TEXT + " " + long_text)]
    assert reference.row_problems(recorded(kind_quote=long_text), docs) == [
        "kind: the quote has more than 30 words"
    ]


def test_an_address_in_a_cell_is_a_problem():
    # Put together here, so that this file holds no address
    address = "someone" + "@" + "mail.test"
    row = recorded(note=f"Write to {address}.")
    assert reference.row_problems(row, cut()) == [
        "note: an e-mail address or a telephone number"
    ]


def test_a_file_has_to_hold_each_filing_of_the_sets_once(tmp_path):
    store_cut(tmp_path, "A", cut())
    rows = [recorded(), recorded()]
    assert reference.file_problems(rows, ["A", "B"], tmp_path) == [
        "A: recorded more than once",
        "B: not recorded",
    ]
    assert reference.file_problems([recorded()], ["A"], tmp_path) == []
    assert reference.file_problems([recorded(accession="Z")], None, tmp_path) == [
        "Z: the cut is not in the cache"
    ]


def test_the_stored_reference_holds_each_filing_of_the_sets_with_allowed_values():
    # The quotes were checked against the cuts when the reference was
    # recorded. The cuts are not in the repository, so this checks the rest.
    rows = read_rows(reference.REFERENCE_PATH)
    assert [row["accession"] for row in rows] == [
        row["accession"] for row in read_rows(SETS_PATH)
    ]
    for row in rows:
        assert list(row) == REFERENCE_COLUMNS
        assert values.value_problem(row) is None, row["accession"]
        for field in values.FIELDS:
            has_quote = bool(row[f"{field}_quote"])
            needs_none = values.value_of(row, field) in values.WITHOUT_QUOTE[field]
            assert has_quote != needs_none, (row["accession"], field)
            assert len(row[f"{field}_quote"].split()) <= values.MAX_QUOTE_WORDS
