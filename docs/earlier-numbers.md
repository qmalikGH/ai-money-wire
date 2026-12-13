# The numbers of the earlier deals

Written by `python -m earlier.report` from the files in `earlier/data/` and the table `earlier_deals`. Do not edit it by hand. Spec: `specs/010-earlier-deals-from-public-lists.md`. What the numbers mean: `docs/earlier.md`.

## The lists

Each list that joined, as copied. The copy and the address it was read from are in `earlier/data/`.

| List | Licence | Copied | Deals in the copy | Announced before 2026-12-01 | Of these with a link to sec.gov |
|---|---|---|---|---|---|
| [AI Compute Deal Ledger](https://www.regardsofwallstreet.com/data/ai-deals), Regards of Wallstreet | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 2026-12-13 | 66 | 64 | 26 |
| [AI data center buildout and funding tracker](https://carbonneutraldatacenter.com/tracker), Carbon Neutral Data Center | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 2026-12-13 | 14 | 14 | 0 |

## The merges

No deal of one list is the same deal as a deal of the other. Claude compared the rows by hand.

So the table `earlier_deals` holds 78 deals: one row for each deal announced before 2026-12-01, less 0 merges.

## T17: does the sample agree with the filings

A deal of the sample agrees when a filing at the SEC names the same companies, the same amount as the list (rounded as the list rounds it) and a date within 30 days of the list's. A deal for which no filing is found counts apart.

| Outcome | Deals |
|---|---|
| agrees | 11 |
| differs | 4 |
| no filing found | 5 |

**11 of the 15 deals with a filing agreed: 73 %.** That is in the band 70 % to 89 %. The page shows the earlier deals with this number. This file lists every difference.

20 deals show a gross problem of a list, not an exact share. The 95 % interval of the share, by Wilson's formula as in package 001: 48.0 % to 89.1 %.

## Every difference

| # | Deal | Amount in the list | Differs | Why |
|---|---|---|---|---|
| 4 | spacex-anthropic-colossus1-2026-05 | $45 billion | amount | The list's own source. It gives one sum for several agreements made between May and October 2026, not $45 billion for the first. SpaceX's prospectus dates the first agreement May 3, 2026 and names a monthly fee, but no total. |
| 8 | amazon-anthropic-investment-2024-11 | $4 billion | date | The amounts add up to the list's $4 billion. The filing dates the agreement only to a quarter, so a date within 30 days of the list's cannot be shown. |
| 12 | apld-contracted-backlog-fy2026 | $41 billion | amount | Applied Digital's earnings 8-K of the list's date gives $36 billion. The $41 billion of the list first appears in the 8-K of November 24, 2026, four months later. |
| 18 | msft-nvda-anthropic-investment-2025-11 | $15 billion | companies, amount | Nvidia's part, up to $10 billion, stands in its 10-Q. Microsoft's part of the list's $15 billion stands in none of the filings read: Microsoft's 10-Q in the window names Anthropic only in a risk factor. |

## The sample

The 20 deals drawn with the seed of the spec, in the order they were drawn. The quote of each filing, the three comparisons and the notes are in `earlier/data/sample-checks.csv`. A program found each quote word for word in its filing (`earlier/data/quote-checks.csv`).

| # | Deal | List | Announced | Amount in the list | Outcome | Filing | Quote found |
|---|---|---|---|---|---|---|---|
| 1 | ibm-together-ai-cloud-2026-08 | ledger | 2026-08-11 | $240 million | no filing found |  |  |
| 2 | meta-coreweave-initial-2025-09 | ledger | 2025-09-30 | $14.2 billion | agrees | [8-K of 2025-09-30](https://www.sec.gov/Archives/edgar/data/1769628/0001769628-25-000050.txt) | yes |
| 3 | xai-series-e | tracker | 2026-01-06 | $20 billion | no filing found |  |  |
| 4 | spacex-anthropic-colossus1-2026-05 | ledger | 2026-05-06 | $45 billion | differs | [424B4 of 2026-11-19](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm) | yes |
| 5 | qualcomm-amazon-custom-silicon-2026-09 | ledger | 2026-09-08 | $60 billion | agrees | [8-K of 2026-09-08](https://www.sec.gov/Archives/edgar/data/804328/0001104659-26-105718.txt) | yes |
| 6 | oracle-total-rpo-2026-09 | ledger | 2026-09-10 | $664 billion | agrees | [8-K of 2026-09-10](https://www.sec.gov/Archives/edgar/data/1341439/0001193125-26-387905.txt) | yes |
| 7 | apld-hyperscaler-lease-150mw-2026-11 | ledger | 2026-11-23 | $5.4 billion | agrees | [8-K of 2026-11-24](https://www.sec.gov/Archives/edgar/data/1144879/0001493152-26-054002.txt) | yes |
| 8 | amazon-anthropic-investment-2024-11 | ledger | 2024-11-22 | $4 billion | differs | [10-K of 2025-02-07](https://www.sec.gov/Archives/edgar/data/1018724/000101872425000004/amzn-20241231.htm) | yes |
| 9 | meta-coreweave-expansion-2026-04 | ledger | 2026-04-09 | $21 billion | agrees | [8-K of 2026-04-09](https://www.sec.gov/Archives/edgar/data/1769628/0001769628-26-000154.txt) | yes |
| 10 | dell-ai-backlog-fq3-fy2027 | ledger | 2026-11-24 | $132.3 billion | agrees | [8-K of 2026-11-24](https://www.sec.gov/Archives/edgar/data/1571996/0001571996-26-000050.txt) | yes |
| 11 | iren-nvidia-cloud-2026-05 | ledger | 2026-05-07 | $3.4 billion | agrees | [8-K of 2026-05-08](https://www.sec.gov/Archives/edgar/data/1878848/0001878848-26-000025.txt) | yes |
| 12 | apld-contracted-backlog-fy2026 | ledger | 2026-07-27 | $41 billion | differs | [8-K of 2026-07-27](https://www.sec.gov/Archives/edgar/data/1144879/0001144879-26-000044.txt) | yes |
| 13 | anthropic-aws-commitment-2026-04 | ledger | 2026-04-20 | $110 billion | agrees | [424B4 of 2026-11-19](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm) | yes |
| 14 | aligned-acquisition | tracker | 2026-07-20 | $40 billion | no filing found |  |  |
| 15 | anthropic-azure-commitment-2025-11 | ledger | 2025-11-18 | $47.2 billion | agrees | [424B4 of 2026-11-19](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm) | yes |
| 16 | openai-oracle-stargate-2025-09 | ledger | 2025-09-10 | $300 billion | no filing found |  |  |
| 17 | sharonai-cloud-agreement-2026-08 | ledger | 2026-08-04 | $373 million | agrees | [8-K of 2026-08-04](https://www.sec.gov/Archives/edgar/data/2068385/0001493152-26-035925.txt) | yes |
| 18 | msft-nvda-anthropic-investment-2025-11 | ledger | 2025-11-18 | $15 billion | differs | [10-Q of 2025-11-19](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/nvda-20251026.htm) | yes |
| 19 | spacex-google-colossus2-2026-06 | ledger | 2026-06-05 | $30 billion | no filing found |  |  |
| 20 | oracle-20b-atm | tracker | 2026-02-02 | $20 billion | agrees | [424B5 of 2026-02-02](https://www.sec.gov/Archives/edgar/data/1341439/000119312526032654/d60756d424b5.htm) | yes |

## Requests to the SEC

38 requests, at most 100 allowed. 10 to data.sec.gov, 28 to www.sec.gov. Status: 38 × 200. The model was not asked.
