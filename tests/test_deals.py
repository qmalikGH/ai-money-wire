"""Tests of package 012: the keys of companies and the deals (spec 012)."""

import json
from decimal import Decimal

from collector.files import read_rows, write_rows
from deals import check
from deals.companies import (
    add_names,
    earlier_names,
    is_unnamed,
    normalized,
    sec_list,
)
from deals.files import BY_CLAUDE, BY_INDEX, BY_NAME, BY_SEC_LIST
from deals.group import Folders, assign, same_deal, update
from extraction.files import checksum


def fact(accession, day, filer, other, amount=None, unit="USD", described=""):
    return {
        "accession": accession,
        "day": day,
        "filer": filer,
        "other": other,
        "described": described,
        "amount": None if amount is None else (Decimal(amount), unit),
    }


def no_list():
    raise AssertionError("the SEC's list was not needed")


def empty_list():
    """A stand-in for the SEC's list that holds none of the names."""
    return {}


# The keys of companies


def test_a_legal_ending_and_punctuation_do_not_change_a_name():
    assert normalized("Applied Digital Corp.") == normalized(
        "Applied Digital Corporation"
    )
    assert normalized("BANK OF AMERICA CORP /DE/") == normalized("Bank of America")
    assert normalized("Planet Labs") != normalized("Planet")


def test_a_description_and_a_private_person_have_no_key():
    assert is_unnamed("a developer of frontier AI models")
    assert is_unnamed("an individual")
    assert is_unnamed("not stated")
    assert is_unnamed("")
    assert is_unnamed("Undisclosed hyperscaler (Applied Digital)")
    assert not is_unnamed("Oracle")


def test_the_filer_takes_the_number_the_daily_index_gives():
    rows = add_names([], [("Applied Digital Corp.", "1144879")], no_list)
    assert rows == [
        {
            "name": "Applied Digital Corp.",
            "key": "cik-1144879",
            "shown": "Applied Digital Corp.",
            "by": BY_INDEX,
        }
    ]


def test_another_way_of_writing_takes_the_key_and_the_name_shown():
    rows = add_names(
        [],
        [("Applied Digital Corp.", "1144879"), ("Applied Digital Corporation", "")],
        no_list,
    )
    assert rows[1]["key"] == "cik-1144879"
    assert rows[1]["shown"] == "Applied Digital Corp."
    assert rows[1]["by"] == BY_NAME


def test_the_list_of_the_sec_is_asked_once_and_only_when_needed():
    asked = []

    def load():
        asked.append(1)
        return sec_list(
            json.dumps(
                {
                    "0": {"cik_str": 1045810, "ticker": "NVDA", "title": "NVIDIA CORP"},
                    "1": {"cik_str": 1, "ticker": "A", "title": "Twin Inc"},
                    "2": {"cik_str": 2, "ticker": "B", "title": "TWIN CORP"},
                }
            ).encode()
        )

    rows = add_names([], [("Nvidia", ""), ("Twin", ""), ("Unknown Ltd", "")], load)
    assert asked == [1]
    assert [(row["key"], row["by"]) for row in rows] == [
        ("cik-1045810", BY_SEC_LIST),
        # Two companies of the list share the name: in doubt, no key from it
        ("name-twin", BY_NAME),
        ("name-unknown-ltd", BY_NAME),
    ]


def test_a_name_claude_put_under_its_group_stays_and_names_the_group():
    before = [
        {"name": "Amazon", "key": "cik-1018724", "shown": "Amazon", "by": BY_CLAUDE},
        {
            "name": "Amazon Web Services, Inc.",
            "key": "cik-1018724",
            "shown": "Amazon",
            "by": BY_CLAUDE,
        },
    ]
    rows = add_names(
        before, [("Amazon Web Services, Inc.", ""), ("AMAZON", "")], no_list
    )
    assert rows[:2] == before
    assert rows[2]["key"] == "cik-1018724"
    assert rows[2]["shown"] == "Amazon"


def test_a_company_that_starts_to_file_takes_the_number_of_the_sec():
    before = [
        {"name": "OpenAI", "key": "name-openai", "shown": "OpenAI", "by": BY_NAME}
    ]
    rows = add_names(before, [("OpenAI, Inc.", "9")], no_list)
    assert {row["key"] for row in rows} == {"cik-9"}


def test_running_twice_adds_nothing():
    names = [("Oracle Corp", "1341439"), ("Oracle", ""), ("a customer", "")]
    once = add_names([], names, no_list)
    assert add_names(once, names, no_list) == once


def test_a_value_of_an_earlier_deal_holds_its_names():
    rows = [
        {"value": "Microsoft; Nvidia", "names": "Microsoft; Nvidia"},
        {"value": "Various AI developers", "names": "unnamed"},
    ]
    assert earlier_names(rows) == {
        "Microsoft; Nvidia": ["Microsoft", "Nvidia"],
        "Various AI developers": [],
    }


# When two rows are one deal


def test_the_same_two_companies_and_the_same_amount_are_one_deal():
    one = fact("1", "2026-12-03", "cik-1", "name-b", "36720000")
    other = fact("2", "2026-12-11", "cik-1", "name-b", "36720000")
    assert same_deal(one, other)


def test_an_amount_within_one_percent_agrees_and_the_kind_does_not_count():
    # Planet Labs: 450 and 450.8 million euros, the party not named
    one = fact("1", "2026-12-10", "cik-1", None, "450000000", "EUR")
    other = fact("2", "2026-12-10", "cik-1", None, "450800000", "EUR")
    assert same_deal(one, other)


def test_without_a_named_party_the_amounts_decide_alone():
    one = fact("1", "2026-12-01", "cik-1", None, "100")
    assert not same_deal(one, fact("2", "2026-12-02", "cik-1", None))
    assert not same_deal(one, fact("2", "2026-12-02", "cik-1", None, "100", "EUR"))
    assert not same_deal(one, fact("2", "2026-12-02", "cik-1", None, "102"))


def test_a_row_without_an_amount_joins_the_same_two_named_companies():
    one = fact("1", "2026-12-01", "cik-1", "name-b", "100")
    assert same_deal(one, fact("2", "2026-12-02", "cik-1", "name-b"))
    assert not same_deal(one, fact("2", "2026-12-02", "cik-1", "name-b", "200"))
    assert not same_deal(one, fact("2", "2026-12-02", "cik-1", "name-c"))


def test_each_filer_may_be_the_other_party_of_the_other():
    one = fact("1", "2026-12-01", "cik-1", "cik-2", "100")
    other = fact("2", "2026-12-02", "cik-2", "cik-1", "100")
    assert same_deal(one, other)
    assert not same_deal(one, fact("3", "2026-12-02", "cik-2", "cik-3", "100"))


def test_more_than_120_days_apart_are_two_deals():
    one = fact("1", "2026-01-01", "cik-1", "name-b", "100")
    assert same_deal(one, fact("2", "2026-05-01", "cik-1", "name-b", "100"))
    assert not same_deal(one, fact("2", "2026-05-02", "cik-1", "name-b", "100"))


def test_a_deal_keeps_its_number_and_a_row_keeps_its_deal():
    first = fact("1", "2026-12-01", "cik-1", "name-b", "100")
    second = fact("2", "2026-12-05", "cik-1", "name-b", "100")
    third = fact("0", "2026-12-08", "cik-1", "name-b")
    deals = assign([first, second], {})
    assert deals == {"1": "1", "2": "1"}
    # A later row joins, and what was assigned stays
    assert assign([first, second, third], deals) == {"1": "1", "2": "1", "0": "1"}
    # A row assigned before keeps its deal even where the rule would join it
    assert assign([first, second], {"1": "1", "2": "2"}) == {"1": "1", "2": "2"}


# A run on files


def write_folders(tmp_path):
    folders = Folders(
        deals=tmp_path / "deals",
        collector=tmp_path / "collector",
        extraction=tmp_path / "extraction",
        fields=tmp_path / "fields",
        instructions=tmp_path / "instructions.md",
        earlier_deals=tmp_path / "earlier.csv",
    )
    folders.instructions.write_text("the rule")
    instructions = checksum("the rule")
    filings = [
        ("a1", "2026-12-07", "11", "Filer One Inc."),
        ("a2", "2026-12-08", "11", "Filer One Inc."),
        ("a3", "2026-12-08", "22", "Filer Two Corp"),
        ("a4", "2026-12-09", "22", "Filer Two Corp"),
    ]
    write_rows(
        [{"day": d, "accession": a, "cik": c, "company": n} for a, d, c, n in filings],
        folders.collector / "filings-2026-12.csv",
        ["day", "accession", "cik", "company"],
    )
    answers = [
        {
            "accession": a,
            "model": "haiku",
            "instructions": instructions,
            "status": "answered",
            "label": "borderline",
            # a4's quote was not found, so it is no row of the page
            "quote_check": "not found" if a == "a4" else "found",
        }
        for a, *_ in filings
    ]
    write_rows(
        answers,
        folders.extraction / "answers-2026-12.csv",
        list(answers[0]),
    )
    fields = [
        ("a1", "Partner Ltd", "exact", "1000"),
        ("a2", "Partner Limited", "", ""),
        ("a3", "a customer", "exact", "5"),
    ]
    write_rows(
        [
            {
                "accession": a,
                "state": "answered",
                "other_party": p,
                "amount_stated": s,
                "amount": m,
                "amount_unit": "USD" if m else "",
            }
            for a, p, s, m in fields
        ],
        folders.fields / "fields-2026-12.csv",
        ["accession", "state", "other_party", "amount_stated", "amount", "amount_unit"],
    )
    write_rows(
        [{"provider": "Partner Ltd", "buyer": "Various", "financiers": ""}],
        folders.earlier_deals,
        ["provider", "buyer", "financiers"],
    )
    write_rows(
        [
            {"value": "Partner Ltd", "names": "Partner Ltd"},
            {"value": "Various", "names": "unnamed"},
        ],
        folders.deals / "earlier-names.csv",
        ["value", "names"],
    )
    return folders


def test_a_run_puts_the_rows_into_deals_and_a_second_run_changes_nothing(tmp_path):
    folders = write_folders(tmp_path)
    done = update(folders, empty_list)
    assert done == {"new_deals": 2, "joined_deals": 0}
    filings = read_rows(folders.deals / "deal-filings.csv")
    assert [(row["accession"], row["deal"]) for row in filings] == [
        ("a1", "a1"),
        ("a2", "a1"),
        ("a3", "a3"),
    ]
    deals = read_rows(folders.deals / "deals.csv")
    assert [(d["deal"], d["companies"], d["filings"]) for d in deals] == [
        ("a1", "Filer One Inc. and Partner Ltd", "2"),
        ("a3", "Filer Two Corp and a customer", "1"),
    ]
    files = {path.name: path.read_bytes() for path in sorted(folders.deals.iterdir())}
    assert update(folders, no_list) == {"new_deals": 0, "joined_deals": 0}
    assert {
        path.name: path.read_bytes() for path in sorted(folders.deals.iterdir())
    } == files


def test_a_new_filing_joins_its_deal_and_the_run_counts_it(tmp_path):
    folders = write_folders(tmp_path)
    update(folders, empty_list)
    fields_path = folders.fields / "fields-2026-12.csv"
    fields = read_rows(fields_path)
    fields.append(fields[2] | {"accession": "a4"})
    write_rows(fields, fields_path, list(fields[0]))
    path = folders.extraction / "answers-2026-12.csv"
    answers = read_rows(path)
    answers[3]["quote_check"] = "found"
    write_rows(answers, path, list(answers[0]))
    # The same filer, a party not named and the same amount: the deal of a3
    assert update(folders, no_list) == {"new_deals": 0, "joined_deals": 1}
    filings = read_rows(folders.deals / "deal-filings.csv")
    assert filings[-1]["deal"] == "a3"


def test_a_filing_without_fields_stays_a_deal_of_its_own(tmp_path):
    folders = write_folders(tmp_path)
    update(folders, empty_list)
    path = folders.extraction / "answers-2026-12.csv"
    answers = read_rows(path)
    answers[3]["quote_check"] = "found"
    write_rows(answers, path, list(answers[0]))
    assert update(folders, no_list) == {"new_deals": 1, "joined_deals": 0}


# The check of the package (deals.check)


def test_the_check_passes_on_the_files_a_run_wrote(tmp_path):
    folders = write_folders(tmp_path)
    update(folders, empty_list)

    for criterion in (
        check.criterion_1,
        check.criterion_2,
        check.criterion_3,
        check.criterion_4,
    ):
        ok, detail = criterion(folders)
        assert ok, detail
    assert check.names_from_sources(folders) == []


def test_the_check_finds_a_row_of_the_page_without_a_deal(tmp_path):
    folders = write_folders(tmp_path)
    update(folders, empty_list)
    path = folders.extraction / "answers-2026-12.csv"
    answers = read_rows(path)
    answers[3]["quote_check"] = "found"
    write_rows(answers, path, list(answers[0]))

    ok, detail = check.criterion_1(folders)

    assert not ok and "1 rows have no deal: a4" in detail


def test_the_check_finds_a_key_for_a_party_not_named(tmp_path):
    folders = write_folders(tmp_path)
    update(folders, empty_list)
    path = folders.deals / "companies.csv"
    companies = read_rows(path)
    companies.append({"name": "a customer", "key": "name-a-customer", "shown": "x"})
    write_rows(companies, path, ["name", "key", "shown", "by"])

    ok, detail = check.criterion_2(folders)

    assert not ok and "an unnamed party or a private person has a key" in detail
    # Nor does the name come from a filing, the fields or an earlier list
    assert check.names_from_sources(folders) == []


def test_the_check_finds_a_name_from_no_known_source(tmp_path):
    folders = write_folders(tmp_path)
    update(folders, empty_list)
    path = folders.deals / "companies.csv"
    companies = read_rows(path)
    companies.append({"name": "Someone Else", "key": "name-someone-else"})
    write_rows(companies, path, ["name", "key", "shown", "by"])

    assert check.names_from_sources(folders) == ["Someone Else"]


def test_the_check_finds_deals_that_differ_from_the_deals_made_once_more(tmp_path):
    folders = write_folders(tmp_path)
    update(folders, empty_list)
    path = folders.deals / "deal-filings.csv"
    filings = read_rows(path)
    filings[1]["deal"] = "a2"
    write_rows(filings, path, list(filings[0]))

    ok, detail = check.criterion_3(folders)

    assert not ok and "differ from the deals made once more" in detail


def test_the_check_wants_each_deal_of_several_filings_in_the_results(tmp_path):
    folders = write_folders(tmp_path)
    update(folders, empty_list)
    results = tmp_path / "deals.md"
    results.write_text("\n".join(check.READING_HEADINGS))

    ok, detail = check.criterion_5(folders, results)
    assert not ok and "1 deals with more than one filing are not named" in detail

    results.write_text("\n".join(check.READING_HEADINGS) + "\nDeal a1: right")
    ok, detail = check.criterion_5(folders, results)
    assert ok, detail
