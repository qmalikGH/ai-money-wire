"""Tests for the check of package 009. They need no network."""

import csv
import io

from test_extraction import COPY, database
from test_fields_report import TEST, answer_row, failed_row, reference_row
from test_page_history import commit, git, new_repository

from extraction.files import RUN_COLUMNS
from extraction.names import LOG_COLUMNS
from fields import check, party_measure, report

NOW = "the instructions now"

SPEC_TEXT = """# 009

Status: {status}

## Decisions needed

### T13: is a field right

{t13}

### T14: do the quotes stand in the filing

95 %.

### T15: the missed deals

Read a second time.

### T16: no person in a field

Two sets.

### Other decisions

{other}
"""


def spec(status="approved", t13="57 of 71.", other="A budget.") -> str:
    return SPEC_TEXT.format(status=status, t13=t13, other=other)


def sets_row(accession: str, use: str = "test") -> dict:
    return {"accession": accession, "use": use}


def passed(accession: str, verdict: str = "no person") -> dict:
    return dict.fromkeys(LOG_COLUMNS, "") | {"accession": accession, "verdict": verdict}


# Criterion 1


def test_a_threshold_that_changed_after_the_approval_is_found(tmp_path):
    root = new_repository(tmp_path / "repository")
    commit(root, "draft", files={check.SPEC: spec(status="draft")})
    commit(root, "approved", files={check.SPEC: spec()})
    commit(root, "another decision", files={check.SPEC: spec(other="A seed.")})
    ok, detail = check.spec_unchanged(root)
    assert ok and "4 parts compared" in detail

    commit(root, "lower", files={check.SPEC: spec(t13="50 of 71.")})
    ok, detail = check.spec_unchanged(root)
    assert not ok and '"T13: is a field right" changed after the approval' in detail


def test_a_reference_that_changed_after_the_first_answers_is_found(tmp_path):
    root = new_repository(tmp_path / "repository")
    header = "accession,model\n"
    commit(root, "definitions", files={check.DEFINITIONS: "the fields\n"})
    commit(root, "reference", files={check.REFERENCE: "accession\nT1\n"})
    # Answers for a filing that is not of the test set do not count
    commit(root, "trial", files={check.SETS_ANSWERS: header + "W1,haiku\n"})
    ok, detail = check.before_the_first_request(root, {"T1"})
    assert ok is None and "no model has answered for the test set yet" in detail

    commit(root, "test", files={check.SETS_ANSWERS: header + "W1,haiku\nT1,haiku\n"})
    ok, detail = check.before_the_first_request(root, {"T1"})
    assert ok and "the first answers for the test set came in" in detail

    commit(root, "corrected", files={check.REFERENCE: "accession\nT1,x\n"})
    ok, detail = check.before_the_first_request(root, {"T1"})
    assert not ok and f"{check.REFERENCE} changed in" in detail


def test_sets_of_t16_that_changed_after_the_first_verdict_are_found(tmp_path):
    root = new_repository(tmp_path / "repository")
    commit(root, "sets", files={check.PARTY_SETS: "set\nC\n"})
    assert check.party_sets_before_verdicts(root) == (None, "T16 is not measured yet")
    commit(root, "verdicts", files={check.PARTY_RESULTS: "set\nC\n"})
    assert check.party_sets_before_verdicts(root)[0]
    commit(root, "one more", files={check.PARTY_SETS: "set\nC\nD\n"})
    ok, detail = check.party_sets_before_verdicts(root)
    assert not ok and "the sets changed in" in detail


def test_without_the_history_the_lines_on_the_commits_are_not_checked(tmp_path):
    root = new_repository(tmp_path / "repository")
    commit(root, "approved", files={check.SPEC: spec()})
    commit(root, "later", files={"a.md": "a\n"})
    copy = tmp_path / "copy"
    git(tmp_path, "clone", "-q", "--depth", "1", root.as_uri(), str(copy))
    for line in (
        check.spec_unchanged(copy),
        check.before_the_first_request(copy, {"T1"}),
        check.party_sets_before_verdicts(copy),
        check.earlier_rows_untouched(copy, [], []),
    ):
        assert line == (None, "the history of git is not here")


def test_an_answer_given_with_other_instructions_is_found():
    test = set(TEST)
    for_test = [answer_row(TEST[0], "haiku", NOW), answer_row(TEST[1], "opus", NOW)]
    of_page = [answer_row("P1", "haiku", NOW)]
    ok, detail = check.instructions_unchanged(for_test, of_page, test, NOW)
    assert ok and "2 answers for the test set and 1 for rows of the page" in detail

    # An answer of the trial, before the test set was asked, may be older
    trial = [answer_row("W1", "haiku", "an earlier version")]
    assert check.instructions_unchanged(for_test + trial, of_page, test, NOW)[0]
    assert check.instructions_unchanged(trial, [], test, NOW)[0] is None

    of_page.append(answer_row("P2", "haiku", "a later version"))
    ok, detail = check.instructions_unchanged(for_test, of_page, test, NOW)
    assert not ok and "answers with the instructions a later version" in detail


# Criteria 2 and 3


def test_a_stored_value_that_the_document_does_not_allow_is_found():
    reference = [reference_row(TEST[0])]
    answers = {"answers-sets.csv": [answer_row(TEST[0], "haiku")]}
    ok, detail = check.values_allowed(reference, answers)
    assert ok and detail == "10 stored fields, each with an allowed value"

    answers["answers-sets.csv"].append(answer_row(TEST[1], "haiku", kind="a loan"))
    ok, detail = check.values_allowed(reference, answers)
    assert not ok and "'a loan' is no value of the field" in detail

    reference.append(reference_row(TEST[1], status="signed"))
    assert "the reference" in check.values_allowed(reference, {})[1]


def test_a_failed_answer_holds_no_value():
    failed = failed_row(TEST[0], "haiku")
    assert check.values_allowed([], {"the table fields": [failed]})[0]
    failed["kind"] = "debt"
    ok, detail = check.values_allowed([], {"the table fields": [failed]})
    assert not ok and "a failed answer with a value" in detail


def test_a_value_without_a_found_quote_is_found():
    right = answer_row(TEST[0], "haiku")
    ok, detail = check.values_have_found_quotes([], {"a.csv": [right]})
    assert ok and detail.startswith("5 values of answers with a quote")

    # Stored although the quote did not stand in the filing
    wrong = answer_row(TEST[1], "haiku", kind_check="not found")
    ok, detail = check.values_have_found_quotes([], {"a.csv": [wrong]})
    assert not ok and 'kind is stored, "not found"' in detail

    # Stored without a quote
    bare = answer_row(TEST[2], "haiku", status_quote="")
    ok, detail = check.values_have_found_quotes([], {"a.csv": [bare]})
    assert not ok and "status without a found quote" in detail


def test_a_field_that_is_not_stored_and_a_value_without_a_quote_pass():
    held_back = answer_row(
        TEST[0],
        "haiku",
        kind="",
        kind_quote="",
        kind_document="",
        kind_check="names a person",
    )
    not_stated = answer_row(
        TEST[1],
        "haiku",
        who_pays="not stated",
        who_pays_quote="",
        who_pays_document="",
        who_pays_check="",
    )
    ok, detail = check.values_have_found_quotes([], {"a.csv": [held_back, not_stated]})
    assert ok and "8 values" in detail and "1 that need none, 1 not stored" in detail


def test_a_reference_value_without_a_quote_is_found():
    ok, _ = check.values_have_found_quotes([reference_row(TEST[0])], {})
    assert ok
    bare = reference_row(TEST[0], kind_quote="")
    ok, detail = check.values_have_found_quotes([bare], {})
    assert not ok and f"the reference, {TEST[0]}: kind" in detail


# Criterion 4


def test_every_quote_and_name_of_a_row_needs_a_passed_check():
    # The row has four different quotes and the name of a company
    row = answer_row("P1", "haiku")
    four = [passed("P1") for _ in range(4)]
    ok, detail = check.page_fields_passed_the_check([row], four)
    assert not ok and "P1: 5 quotes and names, 4 passed checks" in detail

    ok, detail = check.page_fields_passed_the_check([row], [*four, passed("P1")])
    assert ok and "1 rows of the page with 5 quotes and names" in detail

    # A check that reported a person, or a check of another filing, does not count
    others = [*four, passed("P1", "names a person"), passed("P2")]
    assert not check.page_fields_passed_the_check([row], others)[0]


def test_an_individual_and_a_party_not_stated_need_no_check_of_the_name():
    row = answer_row("P1", "haiku", other_party="an individual", other_party_quote="")
    three = [passed("P1") for _ in range(3)]
    assert check.page_fields_passed_the_check([row], three)[0]


def test_the_quotes_of_the_measurement_are_named_as_not_checked():
    ok, detail = check.measurement_was_read([answer_row(TEST[0], "haiku")])
    assert ok is None and detail.startswith("4 quotes of 1 answers")


# Criterion 5


def test_the_reference_has_to_hold_each_filing_of_the_sets_once(monkeypatch):
    monkeypatch.setattr(check, "TEST_ROWS", 2)
    sets = [sets_row("A"), sets_row("B"), sets_row("W", "instructions")]
    reference = [reference_row(a) for a in ("A", "B", "W")]
    ok, detail = check.reference_and_sets(sets, reference, 2)
    assert ok and detail == "3 filings: 1 for the instructions, 2 for the test"
    # While no model has answered, the numbers of T13 count nothing yet
    assert check.reference_and_sets(sets, reference, None)[0]

    ok, detail = check.reference_and_sets(sets, reference[:2], 2)
    assert not ok and "does not hold each filing of the sets once" in detail
    ok, detail = check.reference_and_sets(sets, reference, 3)
    assert not ok and "the numbers of T13 count 3 rows" in detail
    ok, detail = check.reference_and_sets(sets[1:], reference[1:], 1)
    assert not ok and "the test set does not have 2 filings" in detail


# Criterion 6


def test_a_numbers_file_that_was_edited_or_waits_for_a_number_fails():
    written = "# The numbers\n\n71 rows.\n"
    assert check.numbers_are_the_report(written, written)[0]
    ok, detail = check.numbers_are_the_report("72 rows.\n", written)
    assert not ok and "not what the report writes" in detail
    waiting = written + report.NOT_YET + "\n"
    ok, detail = check.numbers_are_the_report(waiting, waiting)
    assert not ok and "1 parts are not measured yet" in detail


# Criterion 7


def listed(accession: str, ai_word: str) -> dict:
    return {"accession": accession, "ai_word": ai_word}


def second(accession: str, label: str = "no", status: str = "answered") -> dict:
    return {"accession": accession, "label": label, "status": status}


def test_the_second_reading_needs_an_answer_for_every_no_with_an_ai_word():
    said_no = ["A", "B", "C"]
    of_list = [listed("A", "yes"), listed("B", "no"), listed("C", "yes")]
    assert check.second_reading_complete(said_no, [], [])[0] is None
    # Listed, and the batch of the second reading has not answered yet
    assert check.second_reading_complete(said_no, of_list, [])[0] is None

    ok, detail = check.second_reading_complete(said_no, of_list, [second("A")])
    assert not ok and "1 filings with an AI word have no answer" in detail

    both = [second("A"), second("C", "yes")]
    ok, detail = check.second_reading_complete(said_no, of_list, both)
    assert ok and detail == (
        '3 answers "no", 2 of them with an AI word, 2 read a second time'
    )

    # A failed answer is no answer, and a filing that was not fetched is not looked at
    failed = [second("A"), second("C", "", "failed")]
    assert not check.second_reading_complete(said_no, of_list, failed)[0]
    of_list[1] = listed("B", "not fetched")
    ok, detail = check.second_reading_complete(said_no, of_list, both)
    assert not ok and "1 filings could not be fetched" in detail
    ok, detail = check.second_reading_complete([*said_no, "D"], of_list, both)
    assert not ok and '1 answers "no" are not in the list' in detail


def test_q_labels_every_yes_of_the_second_reading_and_no_label_changes(tmp_path):
    root = new_repository(tmp_path / "repository")
    header = "accession,label\n"
    answers = [second("A", "yes"), second("B", "yes"), second("C", "borderline")]
    assert check.labels_as_given(root, [], [])[0] is None

    one = [{"accession": "A", "label": "no"}]
    commit(root, "one label", files={check.LABELS: header + "A,no\n"})
    ok, detail = check.labels_as_given(root, answers, one)
    assert not ok and "B: not labelled" in detail

    both = [*one, {"accession": "B", "label": "yes"}]
    commit(root, "both labels", files={check.LABELS: header + "A,no\nB,yes\n"})
    ok, detail = check.labels_as_given(root, answers, both)
    assert ok and '2 filings called "yes", 2 labelled by Q, 2 commits' in detail

    commit(root, "changed", files={check.LABELS: header + "A,yes\nB,yes\n"})
    changed = [{"accession": "A", "label": "yes"}, both[1]]
    ok, detail = check.labels_as_given(root, answers, changed)
    assert not ok and "changed the label of A" in detail


def test_a_label_that_is_no_label_or_for_another_filing_is_found(tmp_path):
    answers = [second("A", "yes")]
    odd = [{"accession": "A", "label": "maybe"}]
    assert "the label 'maybe'" in check.labels_as_given(tmp_path, answers, odd)[1]
    other = [{"accession": "A", "label": "no"}, {"accession": "C", "label": "no"}]
    assert (
        'C: labelled, and no "yes"'
        in check.labels_as_given(tmp_path, answers, other)[1]
    )


def test_a_second_reading_without_a_yes_needs_no_label(tmp_path):
    ok, detail = check.labels_as_given(tmp_path, [second("A"), second("B")], [])
    assert ok and detail == '0 filings called "yes", 0 labelled by Q'


# Criterion 12


FILINGS_HEADER = "day,accession,form\n"
ANSWERS_HEADER = "accession,model,label\n"
LONG = check.READ_IN_PART_FILING


def rows_of(text: str) -> list[dict]:
    """The rows of a CSV text, as the store gives them."""
    return list(csv.DictReader(io.StringIO(text)))


def untouched(root, filings: str, answers: str):
    return check.earlier_rows_untouched(root, rows_of(filings), rows_of(answers))


def earlier_world(tmp_path):
    """The spec is approved over two filings of the earlier days, one of them too long."""
    root = new_repository(tmp_path / "repository")
    files = {
        check.SPEC: spec(),
        check.FILINGS: FILINGS_HEADER + f"2026-12-08,A,8-K\n2026-12-08,{LONG},8-K\n",
        check.ANSWERS: ANSWERS_HEADER + f"A,haiku,no\n{LONG},haiku,\n",
    }
    commit(root, "approved", files=files)
    return root, files


def test_a_later_day_and_the_filing_read_in_part_may_change(tmp_path):
    root, files = earlier_world(tmp_path)
    ok, detail = untouched(root, files[check.FILINGS], files[check.ANSWERS])
    assert ok and detail.startswith("2 filings and 1 answers of 2026-12-01")

    # The rows now come from the tables, which may have more columns
    filings = "day,accession,form,main_characters\n2026-12-08,A,8-K,\n"
    filings += f"2026-12-08,{LONG},8-K,\n2026-12-14,B,8-K,\n"
    answers = ANSWERS_HEADER + f"A,haiku,no\n{LONG},haiku,no\nB,haiku,yes\n"
    assert untouched(root, filings, answers)[0]


def test_a_changed_answer_or_filing_of_an_earlier_day_is_found(tmp_path):
    root, files = earlier_world(tmp_path)
    changed = files[check.ANSWERS].replace("A,haiku,no", "A,haiku,yes")
    ok, detail = untouched(root, files[check.FILINGS], changed)
    assert not ok and detail.endswith("an answer of these days changed")

    gone = files[check.FILINGS].replace("2026-12-08,A,8-K\n", "")
    assert "a filing of these days changed" in untouched(root, gone, changed)[1]


# Criterion 13


def run_row(run: str, filings: str, cost: float) -> dict:
    row = dict.fromkeys(RUN_COLUMNS, 0)
    return row | {"run": run, "filings": filings, "model": "haiku", "cost": cost}


def test_the_fields_of_the_page_count_in_the_month_and_not_in_the_package(tmp_path):
    store = database(tmp_path)
    runs = [
        run_row("fields.answer-20261213T100000Z", "sets-test", 4.5),
        run_row("fields-20261213T123000Z", "page", 0.25),
    ]
    store.add("field_runs", runs)
    checks = [passed("P1") | {"run": "fields-20261213T123000Z", "cost": 0.05}]
    store.add("field_name_checks", checks)
    store.add("answer_runs", [run_row("answer-20261210T072300Z", "2026-12-09", 2.0)])

    assert check.package_within_budget(store, tmp_path / "fields") == (
        True,
        "4.50 of at most 13 dollars",
    )
    ok, detail = check.month_within_budget(store)
    assert ok and "2.00 dollars for the labels and 0.30 for the fields" in detail


def test_what_the_daily_run_spends_after_the_package_is_not_counted(tmp_path):
    """The run of 2026-12-26 failed when December had cost more than 15 dollars,
    although the budget has been 20 since spec 021."""
    store = database(tmp_path)
    store.add("answer_runs", [run_row("answer-20261213T072300Z", "2026-12-11", 14.0)])
    store.add("field_runs", [run_row("fields-20261226T230229Z", "page", 6.5)])
    assert check.month_within_budget(store)[0]

    store.add("answer_runs", [run_row("answer-20261213T132300Z", "2026-12-12", 1.5)])
    ok, detail = check.month_within_budget(store)
    assert not ok and "15.50 dollars for the labels and 0.00" in detail


def test_a_package_above_its_budget_fails(tmp_path):
    runs = [
        run_row("fields.answer-20261213T100000Z", "sets-test", 6.0),
        run_row("fields.second_reading-20261213T110000Z", "second-reading", 7.5),
    ]
    database(tmp_path).add("field_runs", runs)
    assert check.package_within_budget(database(tmp_path), tmp_path) == (
        False,
        "13.50 of at most 13 dollars",
    )
    # The verdicts of T16 belong to the package too
    assert party_measure.RESULTS_NAME in check.PARTY_RESULTS


# The stored files


def test_no_line_of_the_check_fails_on_the_committed_files(capsys, monkeypatch):
    """While the package is measured, a line may wait. None may fail for
    another reason than a number that is not there yet or the cache."""
    # The check reads the database. Here it reads the copy of its tables
    monkeypatch.setattr(check, "open_store", lambda: COPY)
    check.main()
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) > 10
    failed = [line for line in lines if "FAILED" in line]
    allowed = ("6 the numbers file", "14 the cache")
    assert [line for line in failed if not line.startswith(allowed)] == []
