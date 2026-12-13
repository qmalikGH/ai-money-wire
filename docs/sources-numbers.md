# The numbers of the 6-K and the 10-Q

Written by `python -m sources.report` from the tables of the database and files in this repository. Do not edit it by hand. Spec: `specs/011-more-sources.md`. What the numbers mean: `docs/sources.md`.

## T18: does the filter keep the deals

The filter ran on the main document of each 10-Q of package 001 that holds one of its 7 quotes from a 10-Q. A quote counts as kept if it stands word for word in the kept paragraphs.

| Deal of the ledger | Filing | Characters of the main document | Characters kept | Quote kept |
|---|---|---|---|---|
| amd-anthropic-equity-2026-07 | 0000002488-26-000123 | 246,814 | 43,436 | yes |
| amazon-anthropic-investment-2026-04 | 0001018724-26-000014 | 196,968 | 37,863 | yes |
| msft-nvda-anthropic-investment-2025-11 | 0001045810-25-000230 | 167,125 | 17,711 | yes |
| nvidia-openai-loi-2025-09 | 0001045810-25-000230 | 167,125 | 17,711 | yes |
| coreweave-openai-expansion-2025-05 | 0001769628-25-000014 | 430,289 | 59,980 | no |
| galaxy-coreweave-helios-2025-03 | 0001859392-25-000005 | 787,740 | 59,634 | yes |
| coreweave-openai-initial-2025-03 | 0001769628-25-000014 | 430,289 | 59,980 | yes |

**T18: 6 of 7 quotes kept, band "6 or 7 of 7".**

What follows: the run reads 10-Qs through the filter.

## The back-fill

Every filing of the forms below from 2026-12-01 to 2026-12-12, as the Collector stored it, and the model's answer. An amendment counts with its form. The 8-Ks were collected and answered before spec 011. Nothing kept: a 10-Q, or a 6-K longer than the filter's limit, of which the filter kept no paragraph, so the model was not asked.

| Form | Filings | Fetched | Nothing kept | Failed | yes | borderline | no | Answer failed | No answer |
|---|---|---|---|---|---|---|---|---|---|
| 8-K | 1873 | 1873 | 0 | 0 | 8 | 27 | 1837 | 1 | 0 |
| 6-K | 998 | 990 | 8 | 0 | 0 | 17 | 973 | 0 | 0 |
| 10-Q | 183 | 175 | 8 | 0 | 1 | 5 | 169 | 0 | 0 |

## What the filter kept of the 10-Qs

| 10-Qs fetched | Median characters of the main document | Median characters kept | Kept of all characters | Within 1,000 characters of the limit of 60,000 |
|---|---|---|---|---|
| 175 | 143,244 | 12,255 | 9.7 % | 2 |

## T19: the running cost

The cost of each form in the back-fill, labels and fields together, from the rows of the back-fill in the table `daily_runs`, per filing with an answer. Times the filings of the form in November 2026, the busiest month known, from the SEC's daily indexes (`sources/data/november.csv`). The checks for names are not split by form and are not in it.

| Form | Answered in the back-fill | Dollars in the back-fill | Dollars per filing | Filings in November 2026 | Dollars for such a month |
|---|---|---|---|---|---|
| 6-K | 990 | 4.14 | 0.00418 | 2,776 | 11.60 |
| 10-Q | 175 | 0.36 | 0.00208 | 4,140 | 8.63 |

**T19: the 6-K and the 10-Q in a month like November 2026: about 20.23 dollars.**

T19 decides nothing (spec 011): both forms join the daily run. After January 2027, the first calendar month with the new forms, Claude reads the cost of each form in the daily run's log and tells Q.

November 2026 had 19 filing days.

## After T19: long 6-Ks through the filter

Q decided on 2026-12-13: a 6-K whose cut holds more than 60,000 characters goes through the filter of the 10-Q. The back-fill read 106 such 6-Ks whole, for 3.34 of the 4.14 dollars of the 990 6-Ks it fetched (labels and fields, from the tokens in `extraction/data` and `fields/data`). An estimate with the filter: a long 6-K costs at most its cost times 60,000 / its characters. Then a 6-K costs about 0.00126 dollars, 3.51 dollars in a month like November 2026. The 10-Q as in T19, per filing from the tokens: 8.63 dollars.

**After T19: the 6-K with long 6-Ks through the filter and the 10-Q in a month like November 2026: about 12.13 dollars.**

## Claude reads the new rows

Claude labelled every 6-K and 10-Q of the back-fill that the model labelled "yes" or "borderline", and 20 drawn answers "no" whose cut holds an AI word, under the rule in `docs/ai-deal-rule.md`. No threshold: the model was measured on 8-Ks only.

### Yes or borderline

Claude gives the model's label to 5 of 23.

| Filing | Form | Filing day | Company | Model | Claude | Claude's note |
|---|---|---|---|---|---|---|
| 0000947871-26-001078 | 6-K | 2026-12-03 | STMicroelectronics N.V. | borderline | no | The purchase of a photonics company whose products serve AI infrastructure; AI is the market of the company bought, a strategy and no stated purpose |
| 0001104659-26-133082 | 6-K | 2026-12-01 | Amber International Holding Ltd | borderline | no | Quarterly results and a share repurchase of a company that builds AI agents; no agreement with money or capacity for AI |
| 0001104659-26-134772 | 6-K | 2026-12-04 | TURKCELL ILETISIM HIZMETLERI A S | borderline | borderline | State aid for three hyperscale data centres of the Google Cloud partnership; the data centres are for cloud and AI services, so AI as the purpose is unclear |
| 0001104659-26-135410 | 6-K | 2026-12-08 | Swvl Holdings Corp | borderline | borderline | A $1.4 million contract with a large AI company, described but not named, for transport of workers to an AI data centre campus; the money pays for transport, so AI as its purpose is unclear |
| 0001193125-26-483827 | 10-Q | 2026-12-01 | NetApp, Inc. | borderline | no | Quarterly report; the purchase of two data storage companies; the purchase of a company is no AI purpose |
| 0001193125-26-491519 | 6-K | 2026-12-09 | 17 Education & Technology Group Inc. | borderline | borderline | Quarterly results; a strategic agreement with Tencent Cloud on AI applications and cloud services, with no payment or capacity stated |
| 0001193125-26-493236 | 10-Q | 2026-12-10 | Planet Labs PBC | borderline | no | Quarterly report; funding under an R&D services agreement with Google whose purpose the kept text does not state, and hosting purchases; AI only in the plans of the company |
| 0001213900-26-126000 | 6-K | 2026-12-02 | VCI Global Ltd | borderline | no | A collaboration to offer AI-powered geological services; no money or capacity stated |
| 0001213900-26-126195 | 6-K | 2026-12-03 | AIOS Tech Inc. | borderline | no | The purchase of a company for shares; that company hosts servers and develops an AI platform, which describes the company and states no purpose of the money |
| 0001213900-26-126260 | 6-K | 2026-12-03 | SEALSQ Corp | borderline | no | A listing document; a stake in a compliance startup to build an AI-powered product, the purchase of a company that uses AI |
| 0001213900-26-128969 | 6-K | 2026-12-11 | Guardforce AI Co., Ltd. | borderline | no | An investment in a travel operator described as AI-native: the purchase of a stake in a company that uses AI |
| 0001437749-26-038491 | 10-Q | 2026-12-01 | Stratum Holdings Corp. | borderline | borderline | Quarterly report; GPU server systems contributed for preferred shares and leased out; GPUs without AI stated as the purpose of that agreement, the other party not named in the kept text |
| 0001493152-26-054725 | 6-K | 2026-12-01 | Cango Inc. | borderline | no | Quarterly results; GPU hosting for customers who are not named, no agreement with a specific party |
| 0001493152-26-054911 | 6-K | 2026-12-02 | PMA Graphene Technology Group Inc. | borderline | no | The purchase of a company that makes sensors and AI algorithms, paid in shares and notes; the purchase of a company that uses AI |
| 0001493152-26-055842 | 6-K | 2026-12-08 | Gix Internet Ltd. | borderline | no | A joint venture to sell an AI-powered hospital robot platform; the money is for the rollout of a product, not for AI compute, chips or models |
| 0001493152-26-056395 | 6-K | 2026-12-11 | GIBO HOLDINGS Ltd | borderline | no | Statements of a half year; AI only in the description of the business and its costs |
| 0001628280-26-076478 | 10-Q | 2026-12-01 | Asana, Inc. | borderline | no | Quarterly report; the purchase of a company with awards to its employees, AI only in risks and descriptions |
| 0001628280-26-076611 | 6-K | 2026-12-02 | DS SMITH PLC | borderline | no | Agreements of a separation from International Paper, among them a supply agreement for containerboard; AI only in the risks |
| 0001628280-26-076748 | 10-Q | 2026-12-02 | Credo Technology Group Holding Ltd | borderline | no | Quarterly report; the purchase of a photonics company, an offering agreement; AI only as the market |
| 0001640147-26-000051 | 10-Q | 2026-12-04 | Snowflake Inc. | yes | yes | Quarterly report; an amended agreement with an AI service provider to support its AI products, with a minimum purchase commitment of $390 million |
| 0001668438-26-000016 | 6-K | 2026-12-07 | Integrated Media Technology Ltd | borderline | no | A joint venture for the electrification of airports and ports; AI only in later phases |
| 0001929980-26-000616 | 6-K | 2026-12-03 | Paranovus Entertainment Technology Ltd. | borderline | no | The purchase of a company whose apps use AI, paid in shares; the purchase of a company that uses AI |
| 0001929980-26-000624 | 6-K | 2026-12-11 | Paranovus Entertainment Technology Ltd. | borderline | no | A meeting notice on the purchase of a company whose apps use AI; the purchase of a company that uses AI |

### No with an AI word

Claude gives the model's label to 19 of 20.

| Filing | Form | Filing day | Company | Model | Claude | Claude's note |
|---|---|---|---|---|---|---|
| 0001104659-26-133369 | 6-K | 2026-12-01 | LIBERTY DEFENSE HOLDINGS, LTD. | no | no | Results of a shareholder meeting; AI only in the description of the company |
| 0001193125-26-485872 | 6-K | 2026-12-03 | ROYAL BANK OF CANADA | no | no | Results of a year; no agreement with money or capacity for AI |
| 0001193125-26-491062 | 10-Q | 2026-12-08 | Gloo Holdings, Inc. | no | no | Quarterly report; the purchase of a research company and a services agreement with it; AI only as a department |
| 0001062993-26-006486 | 6-K | 2026-12-11 | GREENPOWER MOTOR Co INC. | no | no | A partnership to build electric buses; AI only as a later plan of the partner |
| 0001817358-26-000162 | 10-Q | 2026-12-08 | Academy Sports & Outdoors, Inc. | no | no | Quarterly report; a credit facility and share repurchases for general purposes |
| 0000929638-26-004588 | 6-K | 2026-12-09 | DESCARTES SYSTEMS GROUP INC | no | no | A share repurchase; AI only in the description of the business |
| 0001178913-26-005512 | 6-K | 2026-12-04 | Chemomab Therapeutics Ltd. | no | no | Shareholders approve a merger; AI only in the description of the other company |
| 0001104659-26-136192 | 6-K | 2026-12-10 | KNOT Offshore Partners LP | no | no | A proxy fight letter; the AI matches stand in the code of an attached PDF |
| 0002030781-26-000023 | 10-Q | 2026-12-09 | SailPoint, Inc. | no | no | Quarterly report; a purchase commitment with a cloud storage provider and the purchase of security companies, no AI purpose |
| 0001493152-26-055609 | 6-K | 2026-12-07 | Gix Internet Ltd. | no | no | The launch of a quantum security product; no agreement with money or capacity |
| 0001104659-26-133029 | 6-K | 2026-12-01 | NIO Inc. | no | no | Quarterly results; an investment by Geely in a battery swapping business, AI only in the description of the company |
| 0001193125-26-485187 | 10-Q | 2026-12-02 | BOX INC | no | no | Quarterly report; an office lease, a credit facility and an earlier investment by KKR; AI only in the description of the business |
| 0001628280-26-078648 | 10-Q | 2026-12-11 | WEALTHFRONT CORP | no | no | Quarterly report; a credit line for general purposes, AI only in the description of the business |
| 0001261333-26-000112 | 10-Q | 2026-12-04 | DOCUSIGN, INC. | no | no | Quarterly report; a minimum commitment with a public cloud provider for its services in general, AI only in the description of the business |
| 0001045810-26-000101 | 10-Q | 2026-12-09 | NVIDIA CORP | no | yes | Quarterly report; among others, credit support guarantees of up to $105 billion with SB Energy for the data centre leases of an OpenAI affiliate, and a $6.6 billion license agreement with Poolside |
| 0001493152-26-054915 | 6-K | 2026-12-02 | KIDOZ INC. | no | no | A product of the company reaches a new channel; no agreement with money or capacity |
| 0001213900-26-128976 | 6-K | 2026-12-11 | Hongli Group Inc. | no | no | Statements of a half year with bank loans and factoring; no AI purpose |
| 0000919574-26-008315 | 6-K | 2026-12-01 | Heidmar Maritime Holdings Corp. | no | no | Quarterly results; AI tools only as part of the business |
| 0001104659-26-134791 | 6-K | 2026-12-04 | Pony AI Inc. | no | no | Monthly return on movements in securities; AI only in the company name |
| 0001104659-26-134558 | 6-K | 2026-12-04 | New Found Gold Corp. | no | no | A mining report; "data centre" names a conservation registry |

## The requests to the SEC

T18 and the count of November: 25 requests, status 200: 25, logged in `sources/data/requests.csv`. The back-fill: 1219 requests, logged in the table `sec_requests`. In all 1244 of the 4,000 the spec allows.
