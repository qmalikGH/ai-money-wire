"""Tests for package 002: the source, the samples and the cut."""

import pytest

from labelled_set import fetch, quotes, sample, source
from source_check.text import Document

# The source


def test_only_the_form_files_of_november_are_days_of_the_source():
    listing = {
        "directory": {
            "item": [
                {"name": "form.20261130.idx"},
                {"name": "form.20261102.idx"},
                {"name": "master.20261103.idx"},
                {"name": "form.20261201.idx"},
                {"name": "form.20261031.idx"},
            ]
        }
    }
    assert source.november_days(listing) == ["2026-11-02", "2026-11-30"]


def test_a_daily_index_without_an_8k_is_refused():
    with pytest.raises(ValueError):
        source.source_rows("2026-11-02", "10-Q  Example Corp  123  20261102  x.txt\n")


# The samples


SOURCE = [f"0000000001-26-{n:06d}" for n in range(1000)]
PART_K = [f"0000000002-26-{n:06d}" for n in range(31)]
# Part P overlaps with part K in one filing, as in the real data
PART_P = [f"0000000003-26-{n:06d}" for n in range(110)] + [PART_K[0]]


def ai_words(part_r):
    # Every third filing of part R holds an AI word
    return {accession: n % 3 == 0 for n, accession in enumerate(part_r)}


def test_part_r_has_200_filings_of_the_source():
    part_r, for_q = sample.draw(SOURCE, PART_K, PART_P)
    assert len(set(part_r)) == 200
    assert set(part_r) <= set(SOURCE)
    assert for_q == []


def test_drawing_again_gives_the_same_filings():
    part_r, _ = sample.draw(SOURCE, PART_K, PART_P)
    first = sample.draw(SOURCE, PART_K, PART_P, ai_words(part_r))
    # The order the lists come in does not matter
    again = sample.draw(SOURCE[::-1], PART_K[::-1], PART_P, ai_words(part_r))
    assert first == again


def test_q_gets_10_from_k_10_with_and_10_without_an_ai_word_and_none_of_part_p():
    part_r, _ = sample.draw(SOURCE, PART_K, PART_P)
    words = ai_words(part_r)
    part_r, for_q = sample.draw(SOURCE, PART_K, PART_P, words)

    assert len(set(for_q)) == 30
    assert not set(for_q) & set(PART_P)
    assert len(set(for_q) & set(PART_K)) == 10
    from_r = set(for_q) & set(part_r)
    assert sum(words[a] for a in from_r) == 10
    assert sum(not words[a] for a in from_r) == 10


def test_a_filing_in_two_parts_has_one_row_that_names_both():
    facts = {"cik": "1", "form": "8-K", "filed": "2026-11-02"}
    rows = sample.set_rows(
        part_r=["a"],
        part_k={"b": facts},
        part_p={"b": facts, "c": facts},
        source={"a": facts},
        for_q=["a"],
    )
    assert [row["accession"] for row in rows] == ["a", "b", "c"]
    assert rows[1]["part_k"] == rows[1]["part_p"] == "yes"
    assert rows[1]["part_r"] == "no"
    assert rows[0]["for_q"] == "yes"


def test_the_list_for_q_shows_accession_number_and_link_only():
    rows = [
        {
            "accession": "0000000001-26-000001",
            "cik": "123",
            "part_k": "yes",
            "for_q": "yes",
        },
        {
            "accession": "0000000001-26-000002",
            "cik": "123",
            "part_k": "no",
            "for_q": "no",
        },
    ]
    assert sample.q_list_rows(rows) == [
        {
            "accession": "0000000001-26-000001",
            "link": "https://www.sec.gov/Archives/edgar/data/123/"
            "000000000126000001/0000000001-26-000001-index.htm",
        }
    ]


# The cut and the AI words


def test_the_cut_is_the_main_document_and_the_press_releases():
    docs = [
        Document("8-K", "main.htm", "main"),
        Document("EX-99.1", "ex99.htm", "press release"),
        Document("EX-10.1", "ex10.htm", "contract"),
    ]
    assert [d.type for d in fetch.cut(docs)] == ["8-K", "EX-99.1"]


@pytest.mark.parametrize(
    "text",
    [
        "AI infrastructure",
        "an AI-powered tool",
        "Artificial Intelligence",
        "dedicated GPUs",
        "new data centers",
        "a data\ncentre",
        "Machine Learning",
        "to compute",
    ],
)
def test_an_ai_word_is_found(text):
    assert fetch.holds_ai_word(text)


@pytest.mark.parametrize(
    "text",
    ["financial aid", "Ai Holdings", "SAID", "computer systems", "computing power"],
)
def test_a_word_that_only_looks_like_one_is_not_an_ai_word(text):
    assert not fetch.holds_ai_word(text)


# The quote check

DOCS = [
    Document(
        "8-K", "main.htm", "The Company signed an agreement\nwith Example AI Lab."
    ),
    Document("EX-99.1", "ex99.htm", "A press release."),
]


def label_row(quote, document="main.htm"):
    return {"accession": "0000000001-26-000001", "quote": quote, "document": document}


def test_a_quote_is_found_across_a_line_break():
    assert (
        quotes.quote_problem(label_row("agreement with Example AI Lab"), DOCS) is None
    )


def test_a_quote_from_another_document_is_not_found():
    row = label_row("agreement with Example AI Lab", document="ex99.htm")
    assert quotes.quote_problem(row, DOCS) == "quote not found"


def test_a_quote_that_is_not_word_for_word_is_not_found():
    row = label_row("agreement with the Example AI Lab")
    assert quotes.quote_problem(row, DOCS) == "quote not found"


def test_a_quote_of_more_than_30_words_is_refused():
    row = label_row(" ".join(["word"] * 31))
    assert quotes.quote_problem(row, DOCS) == "the quote has more than 30 words"


def test_a_filing_that_was_not_fetched_is_reported():
    assert (
        quotes.quote_problem(label_row("x"), None) == "the filing is not in the cache"
    )
