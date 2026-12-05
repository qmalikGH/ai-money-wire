# Roadmap

The order in which AI Money Map gets built. Each row below is one work package: one spec, one branch, one small change.

This file is a plan, not a promise. It changes when we learn something. Only the next two packages have a detailed spec (see `specs/`).

Status of this file: draft, not yet approved by Q.

## Principles

1. **Thin slice first, then widen.** Before more kinds of filings are added, one kind travels the whole way: from the SEC, through a collector and the language model, into storage, onto a public page. This proves that all parts connect while each part is still small.
2. **Riskiest question first.** If something could make the idea fail, we find out before code depends on it. Here there are two such questions: do the filings we plan to read contain the deals at all, and may a scheduled run on GitHub fetch them. Package 001 measures both.
3. **One package, one small change, about 20 minutes to read.** A package that grows beyond that gets split.
4. **Measure before publishing.** A number goes on the page only after it was checked against reference values that a person has labelled. What a number has to reach is written down before it is measured, so a result can fail.
5. **A filing is not a deal.** One deal can show up in several filings, and one filing can report several deals. The data keeps the two apart from the first table on, so merging them later needs no rebuild.

## What already exists, and what this project adds

A careful list of the large AI deals already exists: the AI Compute Deal Ledger by Regards of Wallstreet (see "What we know so far"). Q decided on 2026-12-05 to use it as a yardstick and not as a starting stock.

What this project adds:

- a run on every filing day, directly on the filings
- deals below the ledger's minimum size
- measured quality: how much of what the page shows is right, and how much is missing
- open code, and numbers anyone can recompute

## Packages

Only packages with a spec have a number. Later packages get a number when their spec is written, so nothing has to be renumbered when the plan changes.

### Phase 0: Foundation

| Package | Result |
|---|---|
| 000 Setup | Commands for setup, test and lint. Every push is checked automatically. The branch `main` exists. Spec: `specs/000-setup.md` |
| 001 Source check | Measured answers to five questions about the source. Results: `docs/source-check.md`. Supplies the facts for most of the open decisions below. Spec: `specs/001-source-check.md` |

### Phase 1: Thin slice (one kind of filing, from the SEC to a public table)

| Package | Result |
|---|---|
| Collector | On every filing day, the new 8-K filings with item 1.01 are listed and their text is fetched, from an official SEC source where possible. Sets the pattern for all collectors: fetch, validate, write so that running twice is safe (the accession number is the key), one log entry per run |
| Labelled set | The filings labelled in package 001, extended by labels from Q. Every later accuracy number is measured against this set |
| Extraction of one field | A language model answers one question per filing: is this an AI deal under the written rule? It gives a quote, and a program checks the quote word for word. The answer is stored, so running again does not change a published row. Accuracy is measured against the labelled set |
| Page v0 | A public page with one table: date, filer, answer, quote, link to the filing. Next to it the measured accuracy and the time of the last run |
| Schedule | GitHub Actions runs the chain on every filing day. The log shows every run, also the ones that failed or found nothing. Each run looks back a few days, so a failed run leaves no gap |

### Phase 2: Fields and quality

| Package | Result |
|---|---|
| More fields | Who pays, who receives, kind of deal, amount, binding or not. Each field with its own quote |
| Quality per field | Accuracy for each field, and the share of deals the run misses. Both are on the page, and both can be recomputed |
| History | The same chain over the filings since January 2025 |
| Comparison with the ledger | How many of the ledger's deals the run found, and where the ledger gives the date, how many days earlier |

### Phase 3: Widen the source

The order follows the numbers from package 001 and from the comparison with the ledger.

| Package | Result |
|---|---|
| 8-K items 7.01 and 8.01 | Announcements that companies file outside item 1.01 |
| Forms 6-K and 10-Q | Foreign companies, and deals that first appear in a quarterly report |
| Company newsrooms | Press releases of large companies that file nothing for a deal. Stored are title, date, link and the extracted fields, not the full text |

### Phase 4: Deals and map

| Package | Result |
|---|---|
| Deals | Filings that report the same deal are merged into one deal. The deal lists all its filings |
| Company names | One name per company across all filings. The SEC's company number is the key where one exists |
| Map | The map of money flows from the mock-up |

### Phase 5: Finish

| Package | Result |
|---|---|
| Portfolio | README and architecture document |

## Why item 1.01 comes first

Both reviews found that the deals in the headlines are often not under item 1.01 (see below). The thin slice still starts there, for three reasons:

1. Item 1.01 is where a company reports that it has signed a material contract. A first slice gets the least noise there.
2. The chain is the same for every later source: collect, read, check, publish. What is built for item 1.01 carries over.
3. How much is missing is a number, and package 001 measures it before any collector exists.

If package 001 finds that fewer than 40 % of the ledger's deals have an 8-K under item 1.01, Phase 1 starts from the form and item that cover the most, and this roadmap changes first.

## Open decisions

All of these are Q's to make. The second column says where the facts for the decision are collected.

| Decision | Facts come from |
|---|---|
| What counts as an "AI deal", and whether there is a minimum size | Draft rule in `specs/001-source-check.md`. Q decides it when he approves that spec |
| How a package reaches `main` | 000 Setup |
| Which filings the run reads: item 1.01 only, more items, more forms | 001 (share of real deals per group, coverage of the ledger) |
| Keyword filter, or read every 8-K with item 1.01 | 001 (count without keyword, cost) |
| How often the page updates: every filing day, or less often | 001 (filing days with at least one real deal) |
| Where the scheduled run lives | 001 (probe from GitHub) |
| A copy of the ledger in this repository, or only the numbers | 001 |
| Language model and monthly budget | 001 (length and cost). Decided in the spec of "Extraction of one field" |
| Storage: files in this repository, or a database | Spec of "Collector" |
| Web hosting | Spec of "Page v0" |
| Name of the project and the page | Before "Page v0". The working title is close to the names of personal-finance products |
| When the repository becomes public | Before "Page v0". To check first: no contact detail in any file or commit, including the e-mail address GitHub writes into commits made in the browser |
| Which legal notices the page needs (who publishes it, privacy notice) | Before "Page v0". Depends on the country Q publishes from. Q checks |

## What we know so far

Nothing in this section has been recomputed inside this repository yet. Package 001 does that.

### Reported by the two reviews of 2026-12-05

From the idea paper (Claude in chat, with its own requests to the SEC's full-text search):

- Search for "artificial intelligence" in 8-K filings filed from 1 to 30 November 2026: 754 documents in 637 filings, on 19 filing days.
- 71 of the 637 filings carry item 1.01, between 2 and 8 on each of the 19 days.
- The keyword misses deals. Of five known 8-K filings with a deal from that month, the search found three by the keyword and two only by the company name.
- A request for the full text of a filing was refused with status 403 when it carried no contact string.
- The SEC allows up to ten requests per second and asks for a contact string with a name and an e-mail address in every request (read on the SEC's page "Accessing EDGAR Data").

From the second review (Claude in chat, own requests):

- The 637 filings split into: 71 with item 1.01, 153 without 1.01 and without 2.02 but with 7.01 or 8.01, 395 with 2.02 (quarterly results) and without 1.01, 18 others.
- Large deals outside item 1.01: Oracle's 8-K of 2025-06-30 carries only item 7.01 and does not name the customer (accession number 0001193125-25-152035). No 8-K from Amazon or from Broadcom names OpenAI. Nvidia filed no 8-K for its letter of intent with OpenAI of September 2025.
- A large deal under item 1.01: AMD and OpenAI, 8-K of 2025-10-06 with items 1.01, 3.02, 7.01 and 9.01 (accession number 0001193125-25-230895).
- The review by Claude Code found the Oracle and the AMD filing on its own, through web search, with the same accession numbers.

About the ledger (second review, read on its website `https://www.regardsofwallstreet.com/data/ai-deals`):

- 64 deals as of 2026-11-27, 46 of them binding. Free to use with attribution (CC BY 4.0), as CSV and JSON.
- A deal is included when one party is listed or very large, the subject is computing capacity or a data centre, the size is at least 100 million dollars or 50 megawatts, and two independent sources exist.
- The site names no fixed rhythm, no method for finding new deals, and no open code. Some deals were added weeks after they happened.

Other lists of AI deals that the reviews found: FourWeekMBA's tracker of compute contracts (29 contracts), and the open project bubble-map (about 120 core money flows, without a date for each flow).

### From memory, not checked against the SEC's own pages

- Item 1.01 covers material agreements that are not part of a company's ordinary business. This would explain why a large cloud company files nothing when it signs a customer.
- The address behind the full-text search is not a documented interface. A daily run that depends on it can break without notice. The SEC documents its daily index files and the service at `data.sec.gov`.

### Checked in the first session of this repository

- November 2026 has 21 weekdays. Without Veterans Day (11th) and Thanksgiving (26th), 19 remain. This fits the 19 days the search found. The stock exchange is open on Veterans Day, so the 19 are filing days of the SEC and not trading days. A daily run has to follow the calendar of federal holidays.
- The arithmetic of the cost estimate in the idea paper is right: at 0.10 dollars per million tokens of input and 0.50 dollars of output, 71 filings with 8,000 tokens in and 300 out cost about 0.07 dollars, and 637 filings about 0.61 dollars. The prices match the list for the smallest current Claude model in Claude Code's reference of 2026-11-03. The 8,000 tokens are an assumption.

### Not tested by anyone yet

- Whether a request with a contact string gets the full text of a filing.
- Whether the same requests pass from a scheduled run on GitHub.
- How many of the filings report a real AI deal.
- How long the filings really are.

Cloud sessions for this repository cannot reach the three SEC hosts today. The network settings of the session block them. Package 001 asks Q to change that.
