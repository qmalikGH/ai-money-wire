"""Tests for package 011, more sources (spec 011)."""

from sources.filter import MAX_CHARACTERS, kept_paragraphs, passes

AMD = (
    "In July 2026, we entered into an agreement under which we made investment "
    "commitments of up to $5.0 billion."
)


def test_a_paragraph_with_an_agreement_and_an_amount_passes():
    assert passes(AMD)


def test_an_amount_in_words_counts():
    assert passes("The Company committed 2.5 billion to the project.")


def test_an_ai_word_counts_in_place_of_an_amount():
    assert passes("We entered into a contract for GPU capacity.")


def test_an_amount_without_an_agreement_word_is_dropped():
    assert not passes("Revenue was $4.2 billion, up 12 percent.")


def test_an_agreement_word_alone_is_dropped():
    assert not passes("See Note 7 for our agreements with customers.")


def test_an_ai_word_alone_is_dropped():
    assert not passes("We use AI in our products.")


def test_endings_and_case_count():
    assert passes("PURCHASES of property under leases: $ 120")
    assert passes("Investments in data centers rose.")


def test_kept_paragraphs_keep_the_order_of_the_filing():
    text = f"Our business\nWe lease offices for $2 million a year.\nRevenue was $4.2 billion.\n{AMD}"
    assert kept_paragraphs(text) == "We lease offices for $2 million a year.\n" + AMD


def test_above_the_limit_paragraphs_with_an_ai_word_come_first():
    plain = "We lease a building for $1 million." + " x" * 40
    with_ai = "We entered into an agreement for AI compute of $9 billion."
    text = f"{plain}\n{plain}\n{with_ai}"
    kept = kept_paragraphs(text, max_characters=len(plain) + len(with_ai) + 2)
    assert kept == plain + "\n" + with_ai


def test_a_paragraph_that_does_not_fit_is_left_out_and_smaller_ones_still_join():
    big = "We purchase servers for $5 million. " + "y" * 200
    small = "We lease a site for $1 million."
    kept = kept_paragraphs(big + "\n" + small, max_characters=100)
    assert kept == small


def test_the_limit_is_sixty_thousand_characters():
    assert MAX_CHARACTERS == 60_000
    line = "We lease a site for $1 million. " + "z" * 968
    kept = kept_paragraphs("\n".join([line] * 100))
    assert len(kept) <= MAX_CHARACTERS


# The cost of each form in the log of the daily run (spec 011)


def test_the_daily_run_splits_the_cost_of_new_answers_by_form(tmp_path):
    from types import SimpleNamespace

    from collector.files import FILING_COLUMNS, write_rows
    from daily.run import cost_by_form, stored_answers
    from extraction.files import answer_cost

    parts = SimpleNamespace(
        collector_data=tmp_path / "collector",
        extraction_data=tmp_path / "extraction",
        fields_data=tmp_path / "fields",
    )
    for folder in vars(parts).values():
        folder.mkdir()
    filings = [
        {"accession": "a", "form": "8-K"},
        {"accession": "b", "form": "6-K/A"},
        {"accession": "c", "form": "10-Q"},
    ]
    write_rows(filings, parts.collector_data / "filings-2026-12.csv", FILING_COLUMNS)
    columns = ["accession", "model", "tokens_in", "tokens_out"]
    old = {"accession": "a", "model": "haiku", "tokens_in": "9000", "tokens_out": "9"}
    answers = parts.extraction_data / "answers-2026-12.csv"
    write_rows([old], answers, columns)
    before = stored_answers(parts)

    new = [
        {"accession": "b", "model": "haiku", "tokens_in": "1000", "tokens_out": "10"},
        {"accession": "c", "model": "haiku", "tokens_in": "2000", "tokens_out": "20"},
    ]
    write_rows([old, *new], answers, columns)
    fields = [
        {"accession": "c", "model": "sonnet", "tokens_in": "500", "tokens_out": "50"}
    ]
    write_rows(fields, parts.fields_data / "fields-2026-12.csv", columns)

    cost = cost_by_form(before, parts)
    assert cost["cost_8k"] == 0
    assert cost["cost_6k"] == round(answer_cost("haiku", 1000, 10, True), 4)
    assert cost["cost_10q"] == round(
        answer_cost("haiku", 2000, 20, True) + answer_cost("sonnet", 500, 50, False), 4
    )
