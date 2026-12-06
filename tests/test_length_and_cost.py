"""Tests for the three cuts of the length and for the cost of reading a filing."""

import pytest

from source_check import length, report
from source_check.text import Document

HAIKU = {
    "model": "Claude Haiku 5.5",
    "input_usd_per_million_tokens": "0.10",
    "output_usd_per_million_tokens": "0.50",
    "long_prompt_above_tokens": "100000",
    "input_usd_per_million_tokens_long": "0.50",
    "output_usd_per_million_tokens_long": "2.50",
}
SONNET = {
    "model": "Claude Sonnet 5.5",
    "input_usd_per_million_tokens": "2.00",
    "output_usd_per_million_tokens": "10.00",
    "long_prompt_above_tokens": "",
    "input_usd_per_million_tokens_long": "",
    "output_usd_per_million_tokens_long": "",
}


@pytest.mark.parametrize("main_type", ["8-K", "8-K/A"])
def test_the_three_cuts(main_type):
    docs = [
        Document(main_type, "main.htm", "m" * 10),
        Document("EX-99.1", "press.htm", "p" * 5),
        Document("EX-99.2", "slides.htm", "s" * 3),
        Document("EX-10.1", "contract.htm", "c" * 100),
    ]
    assert length.lengths(docs) == {
        "main": 10,
        "main_and_ex99": 18,
        "main_and_all_exhibits": 118,
    }


@pytest.mark.parametrize(
    "values, expected",
    [([5], 5), (list(range(1, 11)), 9), (list(range(1, 12)), 10), ([3, 1, 2], 3)],
)
def test_ninetieth_percentile_by_nearest_rank(values, expected):
    assert report.ninetieth_percentile(values) == expected


def test_cost_uses_the_highest_token_estimate():
    # 2,800 characters are 1,000 tokens at the highest estimate
    assert report.cost_of_one(2_800, 0, SONNET) == pytest.approx(1_000 * 2.00 / 1e6)
    assert report.cost_of_one(0, 300, SONNET) == pytest.approx(300 * 10.00 / 1e6)


def test_haiku_costs_more_above_100000_tokens():
    # 280,000 characters are exactly 100,000 tokens: still the lower price
    at_limit = report.cost_of_one(280_000, 300, HAIKU)
    assert at_limit == pytest.approx((100_000 * 0.10 + 300 * 0.50) / 1e6)
    # 28 characters more are 10 tokens more: the higher price for input and output
    above = report.cost_of_one(280_028, 300, HAIKU)
    assert above == pytest.approx((100_010 * 0.50 + 300 * 2.50) / 1e6)
