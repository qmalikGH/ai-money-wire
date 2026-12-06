# Roadmap

The order in which AI Money Map gets built. Each row below is one work package: one spec, one branch, one small change.

This file is a plan, not a promise. It changes when we learn something. A package gets a detailed spec in `specs/` shortly before it starts.

Status of this file: draft, not yet approved by Q. Package 002 brings it to approval.

## Where we stand

State on 2026-12-06. This section is updated at the end of every package.

| Phase | Package | State |
|---|---|---|
| 0 | 000 Setup | Done |
| 0 | 001 Source check | Done, on `main` since 2026-12-06 (pull request 7). Results in `docs/source-check.md` |
| 0 | 002 Rule, source and labelled set | Spec approved on 2026-12-06 (`specs/002-rule-source-labelled-set.md`). Source A: every 8-K, every item, no keyword. Work starts on the branch `claude/determined-wright-ft06xt`, state in `docs/handover.md` |
| 1 | Collector, Extraction of one field, Page v0, Schedule | Not started. The storage (a database such as Supabase, or files in this repository) is decided in the spec of "Collector". The language model is set up in "Extraction of one field". Until "Schedule", every run is started by hand |

What package 001 changed in the plan (details in `docs/source-check.md`):

- An 8-K with item 1.01 reports only 11 of the 65 deals of the ledger (T2). Any 8-K reports 33. So Phase 1 does not start from item 1.01 alone. Package 002 decides which filings it reads.
- Q and Claude gave the same label to only 11 of 15 filings (T3). The rule is not clear enough. Package 002 makes it clear and repeats the labelling.
- With item 1.01 and the keyword, only 5 of 19 filing days had a real AI deal (T1, not reliable). A daily page needs a wider source.
- GitHub's schedule started none of the 6 runs of the probe that were due, while the SEC answered all 3 test runs from GitHub with 200 (T4 not measured). The daily run stays on GitHub Actions, but a timer outside GitHub starts it through GitHub's API. Q chose on 2026-12-06 the timer built into Supabase, if no fix within GitHub is found. The package "Schedule" builds it.

Next steps:

1. Package 002: the rule as a document of its own, the size of the source, the labelled set. Q labels 30 filings, about one hour.
2. Phase 1 starts with the spec of "Collector".

## Principles

1. **Thin slice first, then widen.** Before more kinds of filings are added, one kind travels the whole way: from the SEC, through a collector and the language model, into storage, onto a public page. This proves that all parts connect while each part is still small.
2. **Riskiest question first.** If something could make the idea fail, we find out before code depends on it. Here there are two such questions: do the filings we plan to read contain the deals at all, and may a scheduled run on GitHub fetch them. Package 001 measures both.
3. **One package, one small change.** Each pull request says in which order to read its files.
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
| 002 Rule, source and labelled set | The rule made clear where Q and Claude differed in 001, the source of Phase 1 decided, and the labelled set of Phase 1 built and checked by Q. Spec: `specs/002-rule-source-labelled-set.md`, draft |

### Phase 1: Thin slice (one kind of filing, from the SEC to a public table)

| Package | Result |
|---|---|
| Collector | On every filing day, the new filings of the source that package 002 decides are listed and their text is fetched, from an official SEC source where possible. Sets the pattern for all collectors: fetch, validate, write so that running twice is safe (the accession number is the key), one log entry per run |
| Labelled set | Proposed to move into package 002. Every later accuracy number is measured against this set |
| Extraction of one field | A language model answers one question per filing: is this an AI deal under the written rule? It gives a quote, and a program checks the quote word for word. The answer is stored, so running again does not change a published row. Accuracy is measured against the labelled set |
| Page v0 | A public page with one table: date, filer, answer, quote, link to the filing. Next to it the measured accuracy and the time of the last run |
| Schedule | GitHub Actions runs the chain on every filing day. A timer outside GitHub starts it through GitHub's API, because GitHub's own schedule started no run in package 001. Recommended: the timer built into Supabase. The log shows every run, also the ones that failed or found nothing. Each run looks back a few days, so a failed run leaves no gap |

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

Package 001 found 16.9 % (T2). So this section no longer holds. Package 002 decides the source of Phase 1, and this section is replaced with its reasons.

## Open decisions

All of these are Q's to make. The second column says where the facts for the decision are collected.

| Decision | Facts come from |
|---|---|
| What counts as an "AI deal", and whether there is a minimum size | Decided on 2026-12-05 in spec 001: the rule as written there, no minimum size. Its three unclear parts are decided in spec 002 |
| How a package reaches `main` | Decided in 000 Setup: through a pull request |
| Which filings the run reads: item 1.01 only, more items, more forms | Measured in 001. Decided in spec 002 |
| Keyword filter, or read every filing of the source | Measured in 001. Decided in spec 002 |
| How often the page updates: every filing day, or less often | 001 and 002 (real deals per filing day). Decided in the spec of "Page v0" |
| Where the scheduled run lives | 001: the run can stay on GitHub Actions, but GitHub's own schedule started no run. Q chose on 2026-12-06 a timer outside GitHub, the one built into Supabase, if no fix within GitHub is found. Fixed in the spec of "Schedule" |
| A copy of the ledger in this repository, or only the numbers | Decided on 2026-12-05 in spec 001: a copy, because the ledger states CC BY 4.0 |
| Language model and monthly budget | 001 (length and cost). Decided in the spec of "Extraction of one field" |
| Storage: files in this repository, or a database such as Supabase | Spec of "Collector" |
| Web hosting | Spec of "Page v0" |
| Name of the project and the page | Before "Page v0". The working title is close to the names of personal-finance products |
| When the repository becomes public | Before "Page v0". To check first: no contact detail in any file or commit, including the e-mail address GitHub writes into commits made in the browser. Fourteen such commits are on `main` on 2026-12-06: the merges of pull requests 1 to 8, two commits for a README, and four edits of the probe's workflow (1cdf882, 698ce33, 06ba0b9, 1c286dd). Every merge in the browser adds one, until "Keep my email addresses private" is on in GitHub's settings |
| Which legal notices the page needs (who publishes it, privacy notice) | Before "Page v0". Depends on the country Q publishes from. Q checks |

## What we know so far

Package 001 measured the source in November 2026. Its answers, with the method behind each, are in `docs/source-check.md`. Every number is in `docs/source-check-numbers.md`, written by a program from the data files. T1 to T4 are the thresholds of spec 001, fixed before the first measurement.

### Measured in package 001, next to the reported values

| What | Reported on 2026-12-05 | Measured in package 001 |
|---|---|---|
| Search for "artificial intelligence" in 8-K filings of November 2026 | 754 documents in 637 filings | 754 in 637, with or without quotes around the phrase. Without changed filings (8-K/A): 742 in 628 |
| Filing days with a hit | 19 | 19 |
| Filings with item 1.01 among them (group A) | 71 | 71 |
| The other groups B, C and D | 153, 395, 18 | 153, 395, 18 |
| All 8-K filings with item 1.01 in the month, without a keyword | not reported | 779. On 2026-11-06 the search was checked against the filings' own index pages: it missed none of 41 |
| Filings that report a real AI deal | not known | Group A: 5 "yes" and 12 "borderline" of 71 (7.0 % "yes"). Sample of group B: 1 and 2 of 40. Not reliable, because Q and Claude gave the same label to only 11 of 15 filings (T3) |
| Filing days with a "yes" in group A | not known | 5 of 19 (T1: "5 or fewer"), not reliable for the same reason |
| The ledger | 64 deals as of 2026-11-27, CC BY 4.0 | 65 deals, updated 2026-12-04, read 2026-12-05. The file states CC BY 4.0 |
| Deals of the ledger that an 8-K with item 1.01 reports | "often not under item 1.01" | 11 of 65, 16.9 % (T2: "under 40 %"). In 8 of the 11 the deal stands under item 1.01 itself. Any 8-K: 33 of 65. Any form searched: 52 of 65 |
| Requests with a contact string from a cloud session | not tested | 887 requests, 883 answered 200. One search request got 500, one full filing got 504 three times before it answered |
| Scheduled requests from GitHub | not tested | All three hosts answered 200 in 3 of 3 test runs from GitHub. GitHub's schedule started none of the 6 runs that were due, also after the cron line was rewritten and the workflow switched off and on. T4 not measured. The run gets its start from outside GitHub |
| Length of a filing | 8,000 tokens assumed | Group A, main document alone: median 13,760 characters, about 3,440 to 4,914 tokens. With all exhibits: median 354,627 characters |
| Cost of one month with Claude Haiku 5.5, 300 tokens out per filing | 71 filings: 0.07 dollars. 637 filings: 0.61 dollars | 71 filings of group A, main document: 0.07 dollars. All 779 filings with item 1.01: 0.43 dollars for the main document, 2.38 with the press releases, 28.68 with all exhibits |

### Reported by the two reviews of 2026-12-05

The values as reported, before package 001. The table above gives the measured ones.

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

### Not measured in package 001

- Whether a request without a contact string is refused. Every request of this project carries one, so this was not repeated.
- How many AI deals the keyword misses among the 779 filings with item 1.01. Only the 71 with the keyword were labelled.
- Any month other than November 2026.

The full list is in the section "Not measured" of `docs/source-check.md`.

Since 2026-12-05, cloud sessions for this repository can reach the three SEC hosts. Q approved the change to their network settings for package 001.
