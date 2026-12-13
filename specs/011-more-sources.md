# 011 More sources

Status: done, criterion 10 not met: the package cost 4.58 of its 4 dollars, mostly for the fields of two very long 6-Ks

## Goal

The run reads two more forms every day: the 6-K, which foreign companies file in place of the 8-K, and the 10-Q, the quarterly report, where some deals first appear. The page shows their deals like those of the 8-K. The run keeps its budget of 15 dollars a month.

## Context

The run reads every 8-K and 8-K/A since 2026-12-01. Deals that a company reports only in another form are missing.

What earlier packages found and sent to this spec:

| Finding | From |
|---|---|
| Of the 65 deals of the ledger, an 8-K reports 33. Of the others, 7 stand in a 10-Q, 2 in a 6-K, 7 in a prospectus (424B4), 2 in an S-1/A and 1 in a 10-K. For 13 Claude found no filing | Package 001 |
| Of the 15 deals of the sample of package 010 with a filing, 9 stand in an 8-K, 4 in a prospectus (424B4, 424B5), 1 in a 10-Q and 1 in a 10-K | Package 010 |
| The run costs about 8 dollars a month: 4 for the labels, 4 for the fields. The budget is 15 dollars a month. At the budget the run asks the model nothing more until the month ends | Packages 008, 009 |
| The model read the 1,071 filings of 2026-12-07 to 12-11 for 1.20 dollars: about 0.1 cent per filing | `extraction/data/runs.csv` |
| Claude Haiku 5.5 costs 0.10 dollars per million tokens of input, half of that through the Batch API, and five times as much for a request above 100,000 tokens | `source_check/data/prices.csv` |
| An 8-K with its press releases has about 15,600 tokens on average: 5.2 million tokens for the 332 filings of the measurement set | `extraction/data/runs.csv` |

What Claude found while writing this spec, from the SEC's daily index of four days (4 requests):

| Day | 8-K | 6-K | 10-Q |
|---|---|---|---|
| 2026-11-09 | 400 | 135 | 319 |
| 2026-11-10 | 384 | 172 | 265 |
| 2026-12-10 | 218 | 101 | 28 |
| 2026-12-11 | 200 | 100 | 19 |

- **A 6-K looks like an 8-K.** Mostly a cover page and a press release. About half as many as 8-Ks every day. Read like an 8-K, about 2,000 to 3,500 a month would cost about 2 to 4 dollars a month (an estimate). Some 6-Ks carry the financial statements of a half year and are long, and a request above 100,000 tokens costs five times as much, so T19 measures the real cost.
- **A 10-Q is long, and comes in waves.** Hundreds a day in the weeks after a quarter ends, a few dozen otherwise. A 10-Q has often more than 100,000 tokens, where the price is five times as high. Read whole, the 10-Qs of a busy month would cost tens of dollars. Too much.
- **The deal in a 10-Q stands in a few paragraphs.** All 7 quotes of package 001 from a 10-Q are a paragraph that names an agreement, a commitment or an investment, and most name an amount. A program can keep these paragraphs and drop the rest, at no cost. Then a 10-Q costs about as much as an 8-K. One quote has no word for AI ("investment commitments of up to $5.0 billion"), so the filter must not ask for one.
- **The newsrooms of companies are not one source.** Each is a website of its own, with its own terms and layout, and each host would have to be allowed in the network of the cloud environment. There is no index to count from.

## In scope

1. **The 6-K and 6-K/A.** The Collector lists and fetches them like an 8-K: the main document and the press releases (exhibits 99). The model answers them with the same instructions and the same rule. A 6-K whose cut holds more than 60,000 characters goes through the filter of the 10-Q ("Long 6-Ks", decided after T19).
2. **The 10-Q and 10-Q/A, filtered.** A program keeps the paragraphs of the main document that a 10-Q deal stands in (under "Decisions needed") and drops the rest. Only these go to the model. The quote check looks in them.
3. **T18: the filter keeps the deals.** Before the run reads a 10-Q, the filter is tried on the 5 filings that hold the 7 quotes of package 001 from a 10-Q.
4. **The back-fill.** The run reads the 6-Ks and 10-Qs from 2026-12-01 on, so the page covers the same days for all forms. Their rows get fields as every row does.
5. **T19: the running cost.** From the back-fill, the cost per filing of each form, and from it the cost of November 2026, the busiest month known, counted from its daily indexes. It decides nothing: both forms join the daily run, and Q decides after the first month whether something changes.
6. **Claude reads the new rows.** Claude reads every 6-K and 10-Q that the model labels "yes" or "borderline" in the back-fill, and 20 answers "no" with an AI word, drawn with a seed, and labels them under the rule. The numbers file says how often the two agree. No threshold: the accuracy of the model was measured on 8-Ks, and this shows whether it holds for the new forms.
7. **The page.** The rows of all forms in one table, each with its form. The text names the forms. The counts per filing day count all forms, and a line gives the count per form. The accuracy says it was measured on 8-Ks.
8. **The daily run** reads the four forms from the first day after the back-fill on. Its log gives the cost of each form, so the cost after the first month can be read per form.

## Out of scope

- The newsrooms of companies. Decided under "Decisions needed"
- Prospectuses (424B4, S-1), the 10-K and other forms
- Reading a 10-Q whole
- Measuring the accuracy of the model on the new forms again with a reference. Claude's reading of the new rows is a look, not a measurement
- Any change to the rule, the instructions of the first request, or a stored row of an 8-K
- Merging a deal that two filings report. That is the package "Deals and company names"

## Acceptance criteria

1. The parts "T18" and "T19" of this spec have not changed since the commit that set the status to approved. The filter was committed before the first 10-Q of T18 was fetched.
2. The files of filings hold the 6-K, 6-K/A, 10-Q and 10-Q/A of every filing day from 2026-12-01 to the last day of the back-fill, each with its form. No row of an 8-K changed.
3. Every 10-Q went to the model only as its filtered paragraphs, and the file of filings stores how many characters were kept and how many the main document had.
4. The numbers file holds T18 with its band: for each of the 7 quotes, whether the filter kept it.
5. Every filing of the back-fill has an answer, or a failure with its reason. Every quote stands word for word in the text the model read.
6. The numbers file holds T19: the cost per filing of each form, the count of each form in November 2026, and the cost of such a month.
7. The numbers file holds Claude's reading of the new rows: each row with both labels, and how many agree.
8. The page shows the rows of all forms with their form, names the forms in its text, gives the count per form, and says that the accuracy was measured on 8-Ks. A test fails while the committed page differs from what the build writes.
9. A daily run collects and answers the four forms, and its log gives the cost of each form. A second run right after it asks nothing.
10. The package cost at most 4 dollars for the model and sent at most 4,000 requests to the SEC. `python -m sources.check`, `python -m page.check`, `python -m daily.check` and `python -m extraction.check` end no line in "FAILED". No file holds a secret, an e-mail address or the name of a person. The caches of this package are deleted.

## How to check

Claude runs these and shows the output. Q looks at the page in the browser after the merge.

| Criterion | Command | What should appear |
|---|---|---|
| 1 to 7, 10 | `.venv/bin/python -m sources.check` | One line per criterion, each ending in "ok" |
| 8 | `.venv/bin/python -m page.check` and `.venv/bin/pytest` | Every line "ok", all tests pass |
| 9 | `.venv/bin/pytest tests/test_daily.py tests/test_sources.py` | All tests pass. They use a stand-in for the SEC and the model |
| 10 | `.venv/bin/python -m daily.check`, `-m extraction.check` | No line ends in "FAILED" |

## Decisions needed

Each decision holds the recommended choice already. One "yes" approves them all.

No new dependency, service or tool. The cost: this package at most 4 dollars. The run afterwards, an estimate: about 2.50 to 4.50 dollars more in a quiet month, about 5 to 8 dollars more in a month after the end of a quarter (May, August, November), when hundreds of 10-Qs come each day. With the 8 dollars of today, such a month reaches about 13 to 16 dollars. At 15 dollars the run asks the model nothing more until the month ends, and the page stands still. Q decided on 2026-12-13 to start so and to change it after the first month if the cost is too high. A cheaper way, should it be needed: the 10-Q only of the companies that already stand in the data, a few cents a quarter.

The estimate was too low. The package cost 4.58 dollars, above its limit of 4: the fields of the new rows, read by the larger model, cost 2.45 dollars, most of it for two very long 6-Ks. T19 gave about 21 dollars more for a month like November 2026, not 5 to 8. Q decided on 2026-12-13 what follows ("Long 6-Ks").

### Which sources

**Recommended:** the 6-K and the 10-Q, each with its amendment (/A). The newsrooms of companies leave the plan for now: they are hundreds of websites, each with its own terms, and none has an index. The roadmap keeps them as "Not planned for now".

**Alternatives:** the 6-K alone, the cheapest. Or prospectuses (424B4) as well, through the filter of the 10-Q: they are rare and held two large deals in package 010, but the filter is measured on 10-Qs only.

### The filter of the 10-Q

**Recommended:** a paragraph of the main document is kept if it holds a word of an agreement ("agreement", "entered into", "commitment", "committed", "contract", "invest", "lease", "purchase") and either an amount of money (a dollar sign with a number, or a number with "million" or "billion") or an AI word of package 002 ("AI", "artificial intelligence", "GPU", "data center", "data centre", "machine learning", "compute", matched as in `labelled_set/fetch.py`). At most 60,000 characters per 10-Q: if more are kept, the paragraphs with an AI word come first, then the others in their order.

**Alternatives:** the whole 10-Q, tens of dollars in a busy month. Or only paragraphs with an AI word, which would have missed one of the 7 quotes.

### T18: does the filter keep the deals

The filter is run on the 5 filings of package 001 that hold the 7 quotes from a 10-Q (5 requests). Two filings hold two quotes each. A quote counts as kept if it stands word for word in the kept paragraphs.

| Quotes kept | What follows |
|---|---|
| 6 or 7 of 7 | The run reads 10-Qs through the filter |
| 5 or fewer | The run reads no 10-Q. Q decides how to go on |

7 quotes show a filter that misses often, not an exact share.

### T19: the running cost

From the back-fill: the cost per filing of each form, labels and fields together. Times the count of the form in November 2026, from the SEC's daily indexes of the month (about 20 requests).

T19 has no threshold. Q decided on 2026-12-13: both forms join the daily run, whatever T19 says. After the first calendar month with the new forms, January 2027, Claude reads the cost of each form in the daily run's log and tells Q, together with T19. Q decides then whether a form is read in another way or left out.

### Claude reads the new rows

**Recommended:** Claude labels every new "yes" and "borderline" of the back-fill and 20 answers "no" with an AI word, drawn with the seed 20261214, without a threshold. It costs nothing.

**Alternative:** no look at the new forms. The page then shows rows of forms on which the model was never checked.

### Other decisions

| Decision | Recommended | Why | Alternative |
|---|---|---|---|
| Where the new rows go | The same table as the 8-K, with the form | One page, one table | A table per form |
| The back-fill | From 2026-12-01, like the page | The same days for every form | Only from the day of the merge on |
| How a 10-Q is fetched | The complete submission, as for an 8-K, then cut to the main document | The Collector does it so already | The index of the filing first, then the main document alone: one request more per filing |
| The folder | `sources/` for the filter, the measurements and the check | Says what it holds | `more_sources/` |

### Long 6-Ks (decided by Q on 2026-12-13, after T19)

In the back-fill, 20 of about 1,000 6-Ks held more than 100,000 tokens, mostly the statements of a half year. They cost three quarters of the 6-K's cost, and 10 were too long for the model.

**Decided:** a 6-K whose cut holds more than 60,000 characters goes through the filter of the 10-Q: each document of the cut keeps the paragraphs the filter keeps, all of them together at most 60,000 characters. A 6-K of which the filter keeps nothing is stored as "nothing kept", like a 10-Q. The 6-Ks the back-fill answered keep their answer; the 10 that were too long are cut anew and answered (`sources/recut.py`). The estimate: the 6-K costs about 3.50 dollars a month instead of 11.50; a quiet month about 13 dollars, a month after the end of a quarter about 20, and the run stops in its last week. 4 answers "borderline" from long 6-Ks would not have been found; none is clearly an AI deal.

**Alternative:** as decided before T19, and a look in January 2027.
| The seed | 20261214 | The day of this spec | Another number |

## Open questions

None.

## New concepts

- **6-K:** the report a foreign company files with the SEC when something important happens, in place of the 8-K.
- **10-Q:** the report of a quarter, with the financial statements and notes. Agreements of the quarter often stand in a note on commitments or on later events.
- **Filter:** a program that keeps part of a text and drops the rest, before the model reads it. It costs nothing to run.
