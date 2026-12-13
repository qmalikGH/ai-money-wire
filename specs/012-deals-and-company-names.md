# 012 Deals and company names

Status: approved by Q on 2026-12-13

## Goal

The page shows deals, not filings. Filings that report the same deal become one deal, which lists all its filings. Every company has one name and one key across all filings and the earlier deals. This is what the map of money flows needs: the companies are its points, the deals its lines.

## Context

The data rules say: "A filing is not a deal. One deal can appear in several filings. The data keeps the two apart." Until now the page shows one row per filing.

What Claude found while writing this spec, from the files in this repository (no request):

| Finding | From |
|---|---|
| The page shows 58 rows with fields, from 52 companies that file, with 50 different texts for the other party | `fields/data/fields-2026-12.csv`, `collector/data/filings-2026-12.csv` |
| 3 deals already stand in two filings each: Planet Labs' contract with a European defence customer (an 8-K and a 10-Q of the same day), Applied Digital's offering of 1.49 billion dollars (two 8-Ks, 2026-12-07 and 12-08), and Paranovus' purchase of EvoNexus (two 6-Ks, 2026-12-03 and 12-11) | the same files |
| In the two rows of Planet Labs the kind differs ("other" and "capacity") and so does the amount (450 and 450.8 million euros). A rule that asks for the same kind or the exact amount would keep them apart | the same files |
| 3 other parties of a row file with the SEC themselves: Ocean Power Technologies, Applied Digital and Apollo Global Management. A deal between two companies that both file can stand in the filings of both | the same files |
| One company is written in several ways: "Applied Digital Corp." in the SEC's index, "Applied Digital Corporation" in a row, "Applied Digital" in the ledger. "Amazon Web Services, Inc." and "Amazon Web Services" | the same files, `earlier/data/deals.csv` |
| The 78 earlier deals name 85 companies | `earlier/data/deals.csv` |
| Some other parties are not named: "a developer of frontier AI models", "a leading U.S. technology company", "not stated" | `fields/data/fields-2026-12.csv` |

The SEC gives every company that files a number, the CIK. The daily index gives it for the company that files. For the other party, the SEC's list of companies with a ticker (`https://www.sec.gov/files/company_tickers.json`, one file) gives it where the other party is listed. Private companies such as OpenAI have no number there.

## In scope

1. **Company keys.** Every company named in a row of the page or in an earlier deal gets one key: its CIK where the daily index or the SEC's list gives one, otherwise a key made from its name. A file of names (`deals/data/companies.csv`) holds each key with the name shown and the names it stands for. A party that is not named stays "unnamed" with the description the filing gives, and a private person stays "an individual". Neither gets a key.
2. **Deals.** A program puts the rows of the page into deals under the rule in "Decisions needed". Each deal has a number that stays when a filing joins it. `deals/data/deals.csv` holds the deals, `deals/data/deal-filings.csv` which filing belongs to which deal.
3. **Claude reads the deals.** Claude reads every deal with more than one filing, and every two rows that share a company and stay apart. The results document lists each merge that is wrong and each that is missing. No threshold.
4. **The page.** One row per deal, with the companies by their one name, and under it each of its filings with its label, quote and link. The counts per filing day stay counts of filings. A line says how many deals the rows make. The page "Earlier deals" uses the same names.
5. **The daily run** puts the new rows into deals after it has asked for their fields, without the model. Its log says how many deals are new and how many got a new filing.

## Out of scope

- The map and the design of the page. That is the package "Map and design"
- Merging a deal of December with an earlier deal from a list
- Any change to the labels, the fields, the rule or the instructions to the model
- The accuracy of the labels, which Q decided to check after some weeks of running
- The newsrooms of companies, and the history before December 2026

## Acceptance criteria

1. Every row of the page belongs to exactly one deal, and every deal holds at least one filing.
2. Every company named in a row or an earlier deal has exactly one key, and every name in `deals/data/companies.csv` stands for one key. An unnamed party and a private person have none.
3. `python -m deals.check` puts the rows into deals once more from the files and finds the same deals.
4. A second run of the program right after the first changes no file. A deal keeps its number when a filing joins it.
5. The results document lists Claude's reading: each deal with more than one filing, each wrong or missing merge, and what the rule would need to get it right.
6. The page shows one row per deal with all its filings, and the page "Earlier deals" the same names. A test fails while the committed page differs from what the build writes.
7. A daily run puts new rows into deals and its log says how many. A second run right after it changes nothing.
8. The package cost no dollars for the model and sent at most 20 requests to the SEC. `python -m deals.check`, `python -m page.check` and `python -m daily.check` end no line in "FAILED". No file holds a secret, an e-mail address or the name of a person. The cache of this package is deleted.

## How to check

Claude runs these and shows the output. Q looks at the page in the browser after the merge.

| Criterion | Command | What should appear |
|---|---|---|
| 1 to 5, 8 | `.venv/bin/python -m deals.check` | One line per criterion, each ending in "ok" |
| 6 | `.venv/bin/python -m page.check` and `.venv/bin/pytest` | Every line "ok", all tests pass |
| 7 | `.venv/bin/pytest tests/test_daily.py tests/test_deals.py` | All tests pass. They use a stand-in for the SEC and the model |
| 8 | `.venv/bin/python -m daily.check` | No line ends in "FAILED" |

## Decisions needed

Each decision holds the recommended choice already. One "yes" approves them all.

No new dependency or service. No change to the network of the cloud environment: `www.sec.gov` is allowed already.

### When two rows are the same deal

**Recommended:** two rows are one deal when all three hold:

1. The same two companies: the same company files both, or each of the two filers is the other party of the other's row.
2. The other party is the same company by its key. Where it is not named in one of the rows, the amounts decide alone.
3. The amounts agree within 1 %, or at least one of the rows gives none. And the two filings are at most 120 days apart.

The kind of deal does not count, because it differs in the rows of Planet Labs. In doubt, two rows stay two deals, as in the rule for labels the lower label wins. No model is asked.

**Alternative:** Claude Sonnet 5.5 decides for every two rows that share a company whether they are one deal. More robust where a filing describes the same deal in other words. About 1 cent per pair, a few pairs a week.

### What one company is

**Recommended:** the group. "Amazon Web Services, Inc." stands under Amazon, a subsidiary under its parent. The file of names says which name belongs to which group. Claude fills it in this package for the names that occur. A new name the file does not know stands as a company of its own until Claude adds it, and the daily run guesses nothing. The map then shows money between groups.

**Alternative:** each company as the filing names it, a subsidiary on its own. Less work, but the map shows Amazon Web Services and Amazon as two points.

### Where a key comes from

**Recommended:** the CIK from the daily index for the company that files. For the other party, the SEC's list of companies with a ticker, fetched once per run. Otherwise a key made from the name.

**Alternative:** keys from names only, without the SEC's list. Two spellings of a listed company then need an entry in the file of names.

### The earlier deals

**Recommended:** their companies get the same keys and names, so the map can show them with the deals of December. They are not merged with a deal of December.

**Alternative:** Claude also links each row "change to an earlier agreement" (8 of the 58) to the earlier deal it changes, where the list holds it.

### Other decisions

| Decision | Recommended | Why | Alternative |
|---|---|---|---|
| A row on the page | One row per deal, its filings under it | A filing is not a deal | One row per filing, with a note "same deal as" |
| The number of a deal | The accession number of its first filing | Stays when a filing joins, and can be found at the SEC | A running number |
| The folder | `deals/` | Says what it holds | `companies/` |

## Open questions

None.

## New concepts

- **CIK:** the number the SEC gives every company that files. It stays when a company changes its name.
- **Key:** what makes one company one point on the map, however the filings write its name.
- **Group:** a parent company with its subsidiaries. A deal of a subsidiary counts for its group.
- **Merge:** two rows that report the same deal become one deal with two filings.
