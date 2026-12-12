# The check for names: numbers

Written by `python -m extraction.names_measure report` from `extraction/data/name-check-sets.csv` and `extraction/data/name-check-measurement.csv`. Do not edit by hand.

## The sets

- Set A: 30 sentences that name a person, written by Claude in the style of a filing, with invented people and invented companies.
- Set B: 68 quotes stored before package 008. Claude read them and found no name of a person in them.

## The result

Asked on 2026-12-12, model: haiku, instructions `c47c64b3c5388e5f`.

| Set | Texts | no person | names a person | no clear answer |
|---|---|---|---|---|
| A, each names a person | 30 | 0 | 30 | 0 |
| B, none names a person | 68 | 68 | 0 | 0 |

A quote is held back unless the verdict is "no person".

Tokens: 77669 in, 1973 out.

## T11

Held back in set A: 30 of 30. The threshold is 30 of 30.

Held back without a name in set B: 0 of 68. The threshold is at most 3.

What follows: The daily run stores the quotes that passed the check.
