"""Tests for the numbers file of package 009. They need no network."""

from pathlib import Path

import pytest
from test_extraction import COPY, database
from test_fields_answer import fields

from collector.files import write_rows
from extraction.files import ANSWER_COLUMNS as LABEL_COLUMNS
from extraction.files import RUN_COLUMNS, checksum
from fields import party_measure, report, second_reading
from fields.files import (
    ANSWER_COLUMNS,
    REFERENCE_COLUMNS,
    SET_COLUMNS,
    SETS_ANSWERS_NAME,
)

INSTRUCTIONS = "Record the fields."
VERSION = checksum(INSTRUCTIONS)
PARTY_INSTRUCTIONS = "Is this the name of a person?"

# Five filings of the test set, and one for writing the instructions
TEST = [f"000000000{n}-26-00000{n}" for n in range(1, 6)]
FOR_WRITING = "0000000009-26-000009"


def reference_row(accession: str, **changes) -> dict:
    return {"accession": accession, **fields(**changes), "note": ""}


def answer_row(accession: str, model: str, version: str = VERSION, **changes) -> dict:
    """A stored answer whose every quote was found, unless the changes say otherwise."""
    row = {
        "accession": accession,
        "model": model,
        "instructions": version,
        "state": "answered",
        "reason": "",
        **fields(),
        "other_party_check": "found",
        "who_pays_check": "found",
        "kind_check": "found",
        "amount_check": "found",
        "status_check": "found",
        "tokens_in": 1000,
        "tokens_out": 100,
    }
    return {**row, **changes}


def failed_row(accession: str, model: str) -> dict:
    row = dict.fromkeys(ANSWER_COLUMNS, "")
    return row | {
        "accession": accession,
        "model": model,
        "instructions": VERSION,
        "state": "failed",
        "reason": "the model declined to answer",
        "tokens_in": 1000,
        "tokens_out": 0,
    }


@pytest.fixture
def world(tmp_path):
    """Folders with the sets and a reference, and no answer yet."""
    data = tmp_path / "data"
    sets = [
        {"accession": a, "cik": "1", "month": "2026-12", "label": "yes", "use": "test"}
        for a in TEST
    ]
    sets.append(
        {
            "accession": FOR_WRITING,
            "cik": "9",
            "month": "2026-11",
            "label": "borderline",
            "use": "instructions",
        }
    )
    write_rows(sets, data / "sets.csv", SET_COLUMNS)
    reference = [reference_row(a) for a in [*TEST, FOR_WRITING]]
    reference[0]["other_party"] = "Beta Cloud Inc. | Beta"
    write_rows(reference, data / "reference.csv", REFERENCE_COLUMNS)
    (tmp_path / "instructions.md").write_text(INSTRUCTIONS)
    (tmp_path / "name_check.md").write_text(PARTY_INSTRUCTIONS)
    return tmp_path


def store_answers(world: Path, rows: list[dict]) -> None:
    write_rows(rows, world / "data" / SETS_ANSWERS_NAME, ANSWER_COLUMNS)


def built(world: Path) -> str:
    return report.build_report(
        database(world),
        data_folder=world / "data",
        sets_path=world / "data" / "sets.csv",
        reference_path=world / "data" / "reference.csv",
        instructions_path=world / "instructions.md",
        party_check_path=world / "name_check.md",
    )


def test_the_threshold_of_t13_is_57_of_71():
    assert report.threshold_t13(71) == 57
    assert report.threshold_t13(5) == 4


def test_before_any_measurement_each_part_says_so(world):
    text = built(world)
    assert "The reference holds the fields of 6 filings" in text
    assert "| test | 5 | 5 | 0 |" in text
    assert text.count(report.NOT_YET) == 6


def test_a_field_counts_the_rows_that_agree_and_lists_each_that_differs(world):
    store_answers(
        world,
        [
            # The second spelling of the reference, and another amount
            answer_row(TEST[0], "haiku", other_party="BETA", amount="5"),
            answer_row(TEST[1], "haiku"),
            # A value that was not stored because its quote was not found
            answer_row(TEST[2], "haiku", kind="", kind_check="not found"),
            failed_row(TEST[3], "haiku"),
            answer_row(TEST[4], "haiku"),
            # An answer with other instructions, and one of the other set
            answer_row(TEST[3], "haiku", version="older"),
            answer_row(FOR_WRITING, "haiku", kind="debt"),
        ],
    )
    text = built(world)
    assert "4 of 5 filings answered, 1 failed, 0 not asked" in text
    assert "| The other party | 4 of 5 | 80.0 %" in text
    assert "| The kind of deal | 3 of 5 | 60.0 %" in text
    assert "| The amount | 3 of 5 | 60.0 %" in text
    assert "| The amount | exact 220000000 USD | exact 5 USD |" in text
    assert "| The kind of deal | capacity | not stored, quote: not found |" in text
    assert "| The status | definitive | failed: the model declined to answer |" in text
    assert "debt" not in text
    # 19 quotes found, one not found. The failed answer gave none
    assert "gave 20 quotes" in text
    assert "19 stand word for word in the document they name (95.0 %" in text


def test_the_cheapest_model_that_passes_everything_is_chosen(world):
    haiku = [answer_row(a, "haiku") for a in TEST]
    haiku[0] = answer_row(TEST[0], "haiku", kind="debt")
    haiku[1] = answer_row(TEST[1], "haiku", kind="debt")
    opus = [answer_row(a, "opus") for a in TEST]
    store_answers(world, haiku + opus)
    text = built(world)
    assert "| Claude Haiku 5.5 | 4 of 5 | passes |" in text
    assert "| Claude Opus 5.5 | 5 of 5 | passes |" in text
    # Sonnet is cheaper than Opus and not measured: the rule waits for it
    assert "It cannot decide yet: Claude Sonnet 5.5 is not measured" in text

    sonnet = [answer_row(a, "sonnet", kind="debt") for a in TEST]
    store_answers(world, haiku + sonnet + opus)
    assert "That is Claude Opus 5.5." in built(world)

    store_answers(
        world,
        [answer_row(a, "haiku") for a in TEST] + [answer_row(a, "opus") for a in TEST],
    )
    assert "That is Claude Haiku 5.5." in built(world)


def test_a_model_that_fails_t14_is_not_chosen(world):
    haiku = [answer_row(a, "haiku", status_check="not found") for a in TEST]
    store_answers(world, haiku + [answer_row(a, "sonnet") for a in TEST])
    text = built(world)
    assert "| Claude Haiku 5.5 | 5 of 5 | fails |" in text
    assert "That is Claude Sonnet 5.5." in text


def test_the_cross_check_counts_the_chosen_model_where_opus_agrees(world):
    haiku = [answer_row(a, "haiku") for a in TEST]
    haiku[0] = answer_row(TEST[0], "haiku", status="unclear")
    opus = [answer_row(a, "opus") for a in TEST]
    # Opus differs from the reference in one row where Haiku differs too,
    # and in one where Haiku agrees
    opus[0] = answer_row(TEST[0], "opus", status="not binding")
    opus[1] = answer_row(TEST[1], "opus", status="not binding")
    store_answers(world, haiku + opus)
    text = built(world)
    assert "| The status | 3 of 5 | 60.0 % | 3 of 3 | 100.0 % |" in text
    assert "| The kind of deal | 5 of 5 | 100.0 % | 5 of 5 | 100.0 % |" in text


def test_t16_counts_the_reports_of_each_set(world):
    results = [
        {
            "set": "C",
            "number": n,
            "expected": "names a person",
            "verdict": "names a person",
        }
        for n in range(1, 31)
    ]
    results += [
        {"set": "D", "number": n, "expected": "no person", "verdict": "no person"}
        for n in range(1, 6)
    ]
    results[-1]["verdict"] = "no clear answer"
    for row in results:
        row |= {
            "tokens_in": 500,
            "tokens_out": 10,
            "instructions": checksum(PARTY_INSTRUCTIONS),
            "asked_on": "2026-12-13",
        }
    path = world / "data" / party_measure.RESULTS_NAME
    write_rows(results, path, party_measure.RESULT_COLUMNS)
    text = built(world)
    assert "| C: invented people as the other party | 30 | 30 |" in text
    assert "all companies | 5 | 1 |" in text
    assert "| T16 | All of set C, at most 3 of set D |" in text
    assert "the same as `fields/name_check.md` now" in text

    results[0]["verdict"] = "no person"
    write_rows(results, path, party_measure.RESULT_COLUMNS)
    assert "| T16 | It misses a person in set C |" in built(world)


def second_reading_files(world: Path, labels: list[str]) -> list[str]:
    """A list of answers "no", an estimate, and a second reading with these labels."""
    data = world / "data"
    accessions = [f"00000000{n:02}-26-0000{n:02}" for n in range(10, 10 + len(labels))]
    listed = [
        {"accession": a, "day": "2026-12-01", "cik": "7", "ai_word": "yes"}
        for a in accessions
    ]
    listed.append({"accession": "x", "day": "2026-12-01", "cik": "7", "ai_word": "no"})
    for row in listed:
        row["tokens_in_first"] = 1000
    write_rows(listed, data / second_reading.LIST_NAME, second_reading.LIST_COLUMNS)
    estimates = [
        {"model": "opus", "filings": len(labels), "tokens_in": 9000, "dollars": 0.5},
        {"model": "sonnet", "filings": len(labels), "tokens_in": 9000, "dollars": 0.3},
    ]
    for row in estimates:
        row["tokens_out_assumed"] = 500
    write_rows(
        estimates,
        data / second_reading.ESTIMATE_NAME,
        second_reading.ESTIMATE_COLUMNS,
    )
    answers = [
        dict.fromkeys(LABEL_COLUMNS, "")
        | {"accession": a, "model": "opus", "status": "answered", "label": label}
        for a, label in zip(accessions, labels, strict=True)
    ]
    write_rows(answers, data / second_reading.ANSWERS_NAME, LABEL_COLUMNS)
    return accessions


def test_t15_waits_for_the_labels_of_q_and_then_gives_its_band(world):
    accessions = second_reading_files(world, ["yes", "yes", "borderline", "no"])
    text = built(world)
    assert 'answered 5 filings of 2026-12-01 to 2026-12-11 with "no"' in text
    assert "The text of 4 holds one of the AI words" in text
    assert "read 4 filings a second time" in text
    assert '2 "yes", 1 "borderline", 1 "no", 0 failed' in text
    assert "not labelled yet" in text
    assert "| T15 |" not in text

    labels = [
        {"accession": accessions[0], "label": "yes"},
        {"accession": accessions[1], "label": "borderline"},
    ]
    write_rows(
        labels,
        world / "data" / second_reading.LABELS_NAME,
        second_reading.LABELS_COLUMNS,
    )
    text = built(world)
    assert (
        '| T15 | 1 labelled "yes" by Q, of the 2 filings the second reading '
        'called "yes" | 1 to 2 |'
    ) in text


def test_t15_without_a_yes_finds_no_missed_deal(world):
    second_reading_files(world, ["borderline", "no", "no"])
    assert (
        '| T15 | 0 labelled "yes" by Q, of the 0 filings the second reading '
        'called "yes" | 0 | No missed deal found |'
    ) in built(world)


def test_the_cost_adds_the_runs_and_the_names_of_t16(world):
    runs = [
        dict.fromkeys(RUN_COLUMNS, 0)
        | {"run": "r1", "filings": "sets-test", "model": "haiku", "cost": 0.25},
        dict.fromkeys(RUN_COLUMNS, 0)
        | {"run": "r2", "filings": "second-reading", "model": "opus", "cost": 6.5},
    ]
    database(world).add("field_runs", runs)
    text = built(world)
    assert "| second-reading | Claude Opus 5.5 | 0 | 0 | 0 | 0 | 6.5000 |" in text
    assert "In all 6.75 dollars, within the 13 dollars of this package" in text


def test_the_comparison_for_the_instructions_shows_each_version(world):
    store_answers(
        world,
        [
            answer_row(FOR_WRITING, "haiku", version="first", kind="debt"),
            answer_row(FOR_WRITING, "haiku", version="second"),
            answer_row(TEST[0], "haiku", version="second", kind="debt"),
        ],
    )
    text = report.instructions_comparison(
        data_folder=world / "data",
        sets_path=world / "data" / "sets.csv",
        reference_path=world / "data" / "reference.csv",
    )
    first, second = text.split("## Claude Haiku 5.5, instructions `second`")
    assert "instructions `first`" in first
    assert "| The kind of deal | 0 of 1 |" in first
    assert "| The kind of deal | capacity | debt |" in first
    assert "| The kind of deal | 1 of 1 |" in second


def test_the_committed_numbers_file_is_what_the_program_writes():
    # The run log is the copy of the table field_runs in data/ (spec 014)
    assert report.NUMBERS_PATH.read_text() == report.build_report(COPY)


def test_the_rule_of_t13_waits_for_the_next_model_while_a_field_fails():
    reference = [reference_row(a) for a in TEST]
    right = {a: answer_row(a, "haiku") for a in TEST}
    status_wrong = {a: answer_row(a, "haiku", status="unclear") for a in TEST}
    assert report.next_to_measure(reference, {"haiku": right}) == ""
    assert report.next_to_measure(reference, {"haiku": status_wrong}) == "sonnet"
    # Opus measured first, for the cross-check: the rule still waits for Sonnet
    both = {"haiku": status_wrong, "opus": right}
    assert report.next_to_measure(reference, both) == "sonnet"
    every = {**both, "sonnet": status_wrong}
    assert report.next_to_measure(reference, every) == ""
    assert report.chosen_model(reference, every) == "opus"
    lines = "\n".join(report.choice_part(reference, both))
    assert "It cannot decide yet: Claude Sonnet 5.5 is not measured" in lines
