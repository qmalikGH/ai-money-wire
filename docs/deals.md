# Deals and company names: the results

Package 012, spec `specs/012-deals-and-company-names.md`. Built on 2026-12-13.

State on 2026-12-13: the 54 rows of the page make 52 deals. Two deals stand in two filings each, and Claude found both merges right, and no merge missing. Every company has one key and one name on the page, also on the page "Earlier deals". The package asked no model, so it cost no dollars, and it sent one request to the SEC.

## The answers in short

| Question | Answer | From |
|---|---|---|
| How many deals | 52, from the 54 rows of the page | the tables `deals` and `deal_filings`, copied in `data/` (until spec 014 the files of `deals/data/`) |
| How many with more than one filing | 2: Applied Digital's offering of 1.49 billion dollars, and Planet Labs' contract with a European defence customer | the same tables |
| Wrong merges | None | Claude's reading below |
| Missing merges | None | Claude's reading below |
| How many companies | 170 names under 162 keys. 98 keys are the SEC's number of the company | the table `companies`, copied in `data/companies.csv` |
| What it cost | 0 dollars for the model, 1 request to the SEC | the table `sec_requests`, the runs named `deals-` |

## A correction to the context of the spec

The spec says: "The page shows 58 rows with fields" and "3 deals already stand in two filings each", the third being Paranovus' purchase of EvoNexus (section "Context"). In fact 58 filings have stored fields, but the page shows 54 of them. The page shows a filing only if the quote of its label was found word for word in the filing. For four filings with fields it was not:

| Filing | Company |
|---|---|
| 0001104659-26-135410 | Swvl Holdings |
| 0001213900-26-128969 | Guardforce AI |
| 0001929980-26-000616 | Paranovus |
| 0001929980-26-000624 | Paranovus |

So the two 6-Ks of Paranovus are not on the page, and their deal is not among the 52. The approved spec stays as it is. The rule needs no change for this: the two rows would be one deal (the same filer, the same other party EvoNexus, the same amount of 36.72 million dollars, filed eight days apart).

## How a company gets its key

Each name gets the key of its company (spec 012, "Where a key comes from"):

| Where the key comes from | Names |
|---|---|
| The SEC's daily index, for a company that files | 46 |
| The SEC's list of companies with a ticker, for another party | 29 |
| Claude, who put a name under its group | 29 |
| The name itself, where neither gives a number | 66 |

The key from the SEC is the company's number there, the CIK, for example `cik-1018724` for Amazon. A key from the name is the name without its legal form, for example `name-openai`.

A program cannot know that "Amazon Web Services, Inc." is part of Amazon, or that "Google" is Alphabet. Claude read every name that occurs and put 29 of them under their group (spec 012, "What one company is"). These rows say "Claude" in the column `by` of the table `companies`:

| Names | Key | Shown as |
|---|---|---|
| Amazon, Amazon Web Services, Amazon Web Services, Inc. | cik-1018724 | Amazon |
| Google | cik-1652044 | Alphabet |
| Meta | cik-1326801 | Meta Platforms |
| SpaceX, SPACE EXPLORATION TECHNOLOGIES CORP | cik-1181412 | SpaceX |
| Applied Digital Corp. | cik-1144879 | Applied Digital |
| Apollo Global Management, Inc. | cik-1858681 | Apollo Global Management |
| Hut 8 Corp. | cik-1964789 | Hut 8 |
| Dell | cik-1571996 | Dell Technologies |
| AMD, IBM, Cisco, Akamai, KKR, Goldman Sachs, JPMorgan Chase, Deutsche Bank, HSBC, MUFG, SoftBank, Nebius, Blue Owl Capital, Duos Technologies | their CIK | as written |
| Bitdeer Technologies | cik-1899123 | Bitdeer |
| Together AI, Together Computer, Inc. | name-together-ai | Together AI |
| Tencent Cloud | name-tencent | Tencent |

The earlier deals name companies in the words of their lists, sometimes two in one value, for example "Meta / Blue Owl (Hyperion JV)". Claude read each of the 72 values that occur and wrote the companies it names into the table `earlier_names` (a file until spec 014). Seven values name no company, for example a description of a group of lenders. They get no key.

A party that is not named ("not stated", "a European defense and intelligence customer", "certain institutional investors") gets no key, and a private person stays "an individual". 8 other parties of the rows are such parties.

## When two rows are one deal

The rule of the spec (spec 012, "When two rows are the same deal"): two rows are one deal when they concern the same two companies, the other party is the same company or, where one row does not name it, both amounts agree within 1 %, the amounts agree or one row gives none, and the filings are at most 120 days apart. The kind of deal does not count. In doubt, two rows stay two deals.

The number of a deal is the accession number of its first filing. A row keeps its deal: a later run puts only the new rows into deals.

## Claude's reading

Claude read every deal with more than one filing, and every two rows that share a company and stay apart (spec 012, In scope 3).

## Deals with more than one filing

| Deal | Companies | Filings | Why one deal | Right? |
|---|---|---|---|---|
| 0001493152-26-055548 | Applied Digital and a party not named | 0001493152-26-055548 (2026-12-07), 0001493152-26-055870 (2026-12-08) | The same filer. Neither names the other party, and both give 1.49 billion dollars | Yes. Both 8-Ks report the same offering of notes for the campus Delta Forge 1: the first before it was priced (its status "not binding"), the second when it was priced |
| 0001193125-26-493171 | Planet Labs PBC and a European defense and intelligence customer | 0001193125-26-493171 (2026-12-10), 0001193125-26-493236 (2026-12-10) | The same filer and the same other party. 450 and 450.8 million euros differ by 0.2 % | Yes. The 8-K and the 10-Q of the same day report the same contract. The kind differs ("other" and "capacity"), which is why the rule does not ask for it |

## Rows that share a company and stay apart

| Company they share | Rows | Why apart | Right? |
|---|---|---|---|
| Amazon | Asana (0001628280-26-076478, 255 million dollars) and Life360 (0001581760-26-000200, 260.4 million dollars), each with Amazon Web Services | Two different filers, and neither is the other's other party | Yes. Each of two companies buys capacity from Amazon |
| Applied Digital | Its offering (0001493152-26-055548, 0001493152-26-055870) and Soluna's joint venture with Applied Digital (0001493152-26-056297) | Soluna's row names Applied Digital, but Applied Digital's rows do not name Soluna | Yes. An offering of notes and a joint venture are two deals |
| Soluna | Its deal with Spring Lane Capital (0001493152-26-055152) and its joint venture with Applied Digital (0001493152-26-056297) | Two different other parties | Yes |
| Stratum | A capacity agreement with a party not stated (0001213900-26-125205), convertible notes of up to 250 million dollars to institutional investors (0001437749-26-038491), and a consulting agreement with Ocean Power Technologies, at most 250,000 dollars a month (0001213900-26-127652) | The first two name no other party, and the first gives no amount, so nothing decides for one deal. The third names another party | Yes, for the deals the fields describe: GPUs leased out, notes sold, a consultant engaged. See "Missing merges" for the first and the third |

## Wrong merges

None. Both merges are right.

## Missing merges

None by the facts the rows hold. One case comes close:

- Stratum's 8-K of 2026-12-01 (0001213900-26-125205) reports two things. Its fields describe the leasing of NVIDIA GPUs, with no other party named. Its label quote is about the other: Ocean Power Technologies "will evaluate the potential to combine its PowerBuoy® technology with Stratum's NVIDIA B300 GPUs". That evaluation is very likely the consulting agreement of Stratum's 8-K of 2026-12-08 (0001213900-26-127652). The rule keeps the two rows apart, and for the fields as stored that is right. But a row holds the fields of one deal, so a filing that reports two deals stands only under one of them. What would get it right is not a change of the rule but fields for each deal a filing reports. Spec 009 decided that the fields describe one agreement of a filing: "the one that earns the filing its label. If several do, the one with the largest stated amount" (spec 009, "The fields").

Besides the rows above, Claude looked at every two rows whose amounts agree within 1 % in the same currency. Of the 34 rows with an amount, four pairs do: the two merges above, Nano Nuclear Energy and AIOS Tech (100 million dollars each), and PMA Graphene and Life360 (260 and 260.4 million dollars). The last two pairs share no company, so they are different deals.

## What the rule would need

Nothing for these 54 rows. Two cases could go wrong later, and none of them occurs now:

- Two rows of the same deal that name no other party and give no amount stay two deals. The rule would need another fact that both rows share, such as the date of the agreement.
- Two different deals of the same two companies within 120 days, where one row gives no amount, become one deal. The rule would need the kind of deal for this, which it leaves out on purpose because the rows of Planet Labs differ in it.

## The page

The table "Deals in filings labelled "yes" or "borderline"" has a row for each deal, with its companies by their one name and the number of its filings, and under it each filing with its label, quote and link. The counts per filing day stay counts of filings. The page "Earlier deals" shows each company by the same name. `python -m page.check` compares the page with the files of deals (line "012-6").

## The daily run

After it has asked for the fields of the new rows, the daily run puts them into deals, without the model (`daily/run.py`). A name the file of names does not hold may need the SEC's list of companies: one request, only in a run that meets such a name. The run's log, the table `daily_runs`, says in `new_deals` and `joined_deals` how many deals are new and how many got a new filing. A second run right after it changes nothing.

If the SEC refused a request earlier in the run, the run asks for no list. If a new name then needs it, or the SEC refuses the list, nothing about deals changes in this run: the new rows wait, and the page shows each of them as a deal of its own, named by its company. The note of the run says so, and the next run puts them into their deals.

A new name the file does not know stands as a company of its own until Claude puts it under its group. The run guesses nothing.

## What is not measured

- That a key from the SEC's list belongs to the right company rests on the name: the list's name and the filing's name are compared without their legal form. A name that two companies of the list share is left out, in doubt.
- The 66 keys from a name are not checked against any register. Claude read the names that occur, and put a name under its group where it knew the group.
- The rule was tried on 54 rows with 2 merges. That is too few for a share of right merges, so there is no threshold.
- A deal of December is not linked to an earlier deal it changes (out of scope).

## The checks

Output of `python -m deals.check` on 2026-12-13:

```
1 every row in exactly one deal: 54 rows of the page in 52 deals, 2 of them with more than one filing ... ok
2 one key per company: 170 names under 162 keys, 98 of them the SEC's number; 170 names of the rows and the earlier deals each with a key, 8 unnamed parties without one ... ok
3 the same deals once more: 52 deals made once more from the rows, the same filings in each; the numbers are the same ... ok
4 a second run changes no file: a second run: 0 new deals, 0 deals with a new filing, 4 of 4 files unchanged ... ok
5 Claude's reading: docs/deals.md: 5 of 5 parts, 2 of 2 deals with more than one filing named ... ok
8 no model, the requests, the cache, no secret, no person: 1 requests to the SEC of at most 20; 5 programs of the package checked for the model; every name from the SEC's index, the checked fields or the earlier lists; the cache is deleted; 245 files checked for keys and contact details ... ok
```
