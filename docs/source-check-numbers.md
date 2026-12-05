# Source check: the numbers

Written by `python -m source_check.report` from the files in `source_check/data/`. Not edited by hand.

## Access

Requests from cloud sessions: 417, in 8 runs.

| Host | Status | Requests |
|---|---|---|
| data.sec.gov | 200 | 1 |
| efts.sec.gov | 200 | 36 |
| efts.sec.gov | 500 | 1 |
| www.sec.gov | 200 | 379 |

The scheduled runs of the probe on GitHub are counted in step 3.

## Counts (question 1)

Full-text search, form 8-K, filed from 2026-11-01 to 2026-11-30.

| Variant | Documents | Filings | Group A | Group B | Group C | Group D |
|---|---|---|---|---|---|---|
| Reported | 754 | 637 | 71 | 153 | 395 | 18 |
| Phrase in quotes, with 8-K/A | 754 | 637 | 71 | 153 | 395 | 18 |
| Phrase in quotes, without 8-K/A | 742 | 628 | 71 | 149 | 393 | 15 |
| Without quotes, with 8-K/A | 754 | 637 | 71 | 153 | 395 | 18 |
| Without quotes, without 8-K/A | 742 | 628 | 71 | 149 | 393 | 15 |

The groups are made from the variant "Phrase in quotes, with 8-K/A".

All 8-K filings with item 1.01, filed in November 2026: 779. The search for "Entry into a Material Definitive Agreement" found 764 of them, the search for "Item 1.01" found 777.

## Cross-check of one day (criterion 10)

Day: 2026-11-06, drawn with the seed 20261205. 8-K and 8-K/A filings that day in the daily index: 266.

| Filings with item 1.01 | Count |
|---|---|
| On their own index pages | 41 |
| Found by the search | 41 |

Missed by the search: none.
Found by the search, but no item 1.01 on the index page: none.
Share missed: 0 of 41 (0.0 %), not more than one in ten: the count for the month stands.

## Labels (question 2)

Not reliable: Q and Claude gave the same label to 11 or fewer of Q's 15 filings (threshold T3). The shares below and the band of T1 are reported as not reliable.

| Group | Labelled | yes | borderline | no | Share yes | 95 % interval | Share yes or borderline | 95 % interval |
|---|---|---|---|---|---|---|---|---|
| A | 71 | 5 | 12 | 54 | 7.0 % | 3.0 % to 15.4 % | 23.9 % | 15.5 % to 35.0 % |
| B | 40 | 1 | 2 | 37 | 2.5 % | 0.4 % to 12.9 % | 7.5 % | 2.6 % to 19.9 % |

Filing days with at least one 'yes' in group A: 5 of 19.
Threshold T1: 5 or fewer: widening the source comes before the page.
Filing days with at least one 'yes' or 'borderline' in group A: 13 of 19.

## Agreement with Q (threshold T3)

Same label from Q and Claude: 11 of 15 (95 % interval 48.0 % to 89.1 %).
Threshold T3: 11 or fewer: the rule is not clear enough; T1 and question 2 are not reliable.
