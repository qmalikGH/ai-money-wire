# Source check: the numbers

Written by `python -m source_check.report` from the files in `source_check/data/`. Not edited by hand.

## Access

Requests from cloud sessions: 887, in 16 runs. 883 of them got status 200.

| Host | Status | Requests |
|---|---|---|
| data.sec.gov | 200 | 43 |
| efts.sec.gov | 200 | 36 |
| efts.sec.gov | 500 | 1 |
| www.sec.gov | 200 | 804 |
| www.sec.gov | 504 | 3 |

The runs of the probe on GitHub are in the last part of this file.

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

## Coverage of the ledger (question 3)

Ledger: https://www.regardsofwallstreet.com/data/ai-deals.csv, read on 2026-12-05. The file states the licence CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/) and the update day 2026-12-04. Deals: 65, announced from 2024-11-22 to 2026-12-01.

| Outcome | Deals | Share |
|---|---|---|
| 1: an 8-K with item 1.01 reports the deal | 11 | 16.9 % |
| 2: an 8-K without item 1.01 reports it | 22 | 33.8 % |
| 3: another form reports it | 19 | 29.2 % |
| 4: a party files with the SEC, no filing found | 13 | 20.0 % |
| 5: no party files with the SEC | 0 | 0.0 % |

Threshold T2, outcome 1 of all deals: 16.9 %. Band: under 40 %: item 1.01 is the wrong first net, and Phase 1 starts from the form and item with the largest share.
Outcome 1 among the deals with outcome 1 to 4: 11 of 65 (16.9 %).
Deals with outcome 1 to 3 marked "party not named": 17 of 52.

Where the reporting filing carries the deal, for outcomes 1 to 3:

| Outcome | Form | Item under which the deal stands | Deals |
|---|---|---|---|
| 1 | 8-K | 1.01 | 8 |
| 1 | 8-K | 7.01 | 1 |
| 1 | 8-K | 8.01 | 2 |
| 2 | 8-K | 2.02 | 10 |
| 2 | 8-K | 3.02 | 2 |
| 2 | 8-K | 7.01 | 5 |
| 2 | 8-K | 8.01 | 5 |
| 3 | 10-K | - | 1 |
| 3 | 10-Q | - | 7 |
| 3 | 424B4 | - | 7 |
| 3 | 6-K | - | 2 |
| 3 | S-1/A | - | 2 |

Deals with outcome 4 where no party filed any of the forms searched in the window: 0 of 13.
Deals whose ledger entry cites a document at sec.gov: 27. Their outcomes: 1: 5, 2: 10, 3: 10, 4: 2, 5: 0.
Windows still open on the day the ledger was read: the 30 days for an 8-K for 4 deals, the 120 days for other forms for 23 deals. Of the latter, 2 have outcome 4 so far.

## Length and cost (question 5)

Characters of plain text per filing. Group A and the sample of group B are the labelled filings. The third set is every 8-K filing with item 1.01 of 2026-11-06, the day of the cross-check.

| Filings | Cut | Count | Median | 90th percentile | Maximum |
|---|---|---|---|---|---|
| Group A | Main document | 71 | 13,760 | 50,837 | 155,473 |
| Group A | With press releases (EX-99) | 71 | 26,325 | 131,353 | 330,462 |
| Group A | With all exhibits | 71 | 354,627 | 835,688 | 1,495,784 |
| Group B, sample | Main document | 40 | 3,986 | 16,236 | 23,626 |
| Group B, sample | With press releases (EX-99) | 40 | 19,499 | 69,616 | 286,119 |
| Group B, sample | With all exhibits | 40 | 24,918 | 80,449 | 286,777 |
| Item 1.01 on 2026-11-06 | Main document | 41 | 8,770 | 17,363 | 73,519 |
| Item 1.01 on 2026-11-06 | With press releases (EX-99) | 41 | 10,893 | 31,707 | 534,452 |
| Item 1.01 on 2026-11-06 | With all exhibits | 41 | 136,054 | 710,178 | 1,007,329 |

Tokens, estimated as characters divided by 4.0 / 3.3 / 2.8. Each cell gives the three estimates in this order.

| Filings | Cut | Median | 90th percentile | Maximum | Filings above 100,000 tokens |
|---|---|---|---|---|---|
| Group A | Main document | 3,440 / 4,170 / 4,914 | 12,709 / 15,405 / 18,156 | 38,868 / 47,113 / 55,526 | 0 / 0 / 0 |
| Group A | With press releases (EX-99) | 6,581 / 7,977 / 9,402 | 32,838 / 39,804 / 46,912 | 82,616 / 100,140 / 118,022 | 0 / 1 / 1 |
| Group A | With all exhibits | 88,657 / 107,463 / 126,653 | 208,922 / 253,239 / 298,460 | 373,946 / 453,268 / 534,209 | 30 / 36 / 42 |
| Group B, sample | Main document | 996 / 1,208 / 1,423 | 4,059 / 4,920 / 5,799 | 5,906 / 7,159 / 8,438 | 0 / 0 / 0 |
| Group B, sample | With press releases (EX-99) | 4,875 / 5,909 / 6,964 | 17,404 / 21,096 / 24,863 | 71,530 / 86,703 / 102,185 | 0 / 0 / 1 |
| Group B, sample | With all exhibits | 6,229 / 7,551 / 8,899 | 20,112 / 24,378 / 28,732 | 71,694 / 86,902 / 102,420 | 0 / 0 / 1 |
| Item 1.01 on 2026-11-06 | Main document | 2,192 / 2,658 / 3,132 | 4,341 / 5,262 / 6,201 | 18,380 / 22,278 / 26,257 | 0 / 0 / 0 |
| Item 1.01 on 2026-11-06 | With press releases (EX-99) | 2,723 / 3,301 / 3,890 | 7,927 / 9,608 / 11,324 | 133,613 / 161,955 / 190,876 | 1 / 1 / 1 |
| Item 1.01 on 2026-11-06 | With all exhibits | 34,014 / 41,228 / 48,591 | 177,544 / 215,205 / 253,635 | 251,832 / 305,251 / 359,760 | 9 / 11 / 13 |

Prices in dollars per million tokens:

| Model | Input | Output | Prompts above | Input above | Output above | As of |
|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 0.10 | 0.50 | 100,000 tokens | 0.50 | 2.50 | 2026-11-03 |
| Claude Sonnet 5.5 | 2.00 | 10.00 | - | - | - | 2026-11-03 |
| Claude Opus 5.5 | 4.00 | 20.00 | - | - | - | 2026-11-03 |

Cost of one month in dollars, with tokens at the highest estimate (characters / 2.8). 71 filings: the sum over the filings of group A. 779 filings: all 8-K filings with item 1.01 of the month, as the mean of the 41 filings of 2026-11-06 times 779. Each filing is priced on its own, so a long filing is priced at the higher Haiku price. Only the text of the filings counts: no instructions to the model, no caching, and no discount for the Batch API.

| Model | Cut | 71 filings, 300 out | 71 filings, 2,000 out | 779 filings, 300 out | 779 filings, 2,000 out |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | Main document | 0.07 | 0.13 | 0.43 | 1.09 |
| Claude Haiku 5.5 | With press releases (EX-99) | 0.18 | 0.24 | 2.38 | 3.11 |
| Claude Haiku 5.5 | With all exhibits | 4.69 | 4.90 | 28.68 | 30.18 |
| Claude Sonnet 5.5 | Main document | 1.41 | 2.61 | 8.58 | 21.82 |
| Claude Sonnet 5.5 | With press releases (EX-99) | 2.65 | 3.85 | 18.33 | 31.57 |
| Claude Sonnet 5.5 | With all exhibits | 20.40 | 21.60 | 140.07 | 153.31 |
| Claude Opus 5.5 | Main document | 2.81 | 5.23 | 17.15 | 43.64 |
| Claude Opus 5.5 | With press releases (EX-99) | 5.29 | 7.70 | 36.66 | 63.14 |
| Claude Opus 5.5 | With all exhibits | 40.79 | 43.21 | 280.13 | 306.62 |

## The probe on GitHub (question 4)

Each run sent one request to each of the three SEC hosts. A push of the workflow file to a branch other than main started a test run. Threshold T4 counts only the runs that the schedule on main started (criterion 7).

Test runs started by a push: 3. All three hosts answered 200 in 3 of them.

| Host | Status | Runs |
|---|---|---|
| data.sec.gov | 200 | 3 |
| efts.sec.gov | 200 | 3 |
| www.sec.gov | 200 | 3 |

Times at which the schedule on main was due to start the probe: 6, from the cron lines in force from 2026-12-05T19:22:16Z to 2026-12-06T13:51:39Z.

| Due at | Cron line |
|---|---|
| 2026-12-06T08:17Z | `17 8-23 6 12 *` |
| 2026-12-06T09:17Z | `17 8-23 6 12 *` |
| 2026-12-06T10:49Z | `49 10-23 6 12 *` |
| 2026-12-06T11:49Z | `49 10-23 6 12 *` |
| 2026-12-06T12:30Z | `30 * * * *` |
| 2026-12-06T13:30Z | `30 * * * *` |

Runs started by the schedule: 0.

Threshold T4 is not measured: the schedule started none of the runs.
