# 010 History and the ledger

Status: draft

## Goal

The run reads the filings of the 15 months before December 2026 in the same way it reads each new filing day. Afterwards the page shows those months too. A number then says how many of the deals that the AI Compute Deal Ledger knows the run found, and how many days before the ledger the page had each one. All of it can be recomputed from files in the repository.

## Context

The page starts on 2026-12-01. It shows 35 rows from 9 filing days. That says little about how well the run finds the deals that matter. It also shows nothing from before December.

What earlier packages found and sent to this spec:

| Finding | From |
|---|---|
| The ledger copy of 2026-12-05 lists 65 deals. For 33 of them package 001 found the 8-K that reports the deal, with its accession number. 32 of these 8-Ks were filed from 2025-09-25 to 2026-11-24, and one, Hut 8's, on 2026-12-01. Hut 8's is already a row of the page, labelled "yes" | Package 001, `source_check/data/coverage.csv` |
| Some of the 33 are totals and not one agreement: a backlog, the remaining performance obligations of a company. The ledger counts them as a deal. The rule may not | Package 001, `docs/source-check.md` |
| In 2026-12, an answer cost about 0.1 cents (1,872 answered for 1.82 dollars). About 1 in 50 filings becomes a row of the page. The fields of a row cost about 2 cents in a batch | Packages 008 and 009 |
| The Collector sends about one request to the SEC per filing: 1,890 requests for 1,873 filings | Package 008 |
| November 2026 had 6,256 filings of the source. December has about 230 per filing day | Packages 002 and 008 |
| The page and the daily run read every monthly file in `collector/data/`, `extraction/data/` and `fields/data/`. A test fails while the committed page differs from what the build writes | Packages 005 and 008 |

What Claude found while writing this spec:

- **The ledger recorded most of its older deals at once.** 44 of its 65 deals carry a recorded date in August 2026, most of them 2026-08-03, also deals filed in 2025. The question "how many days earlier" only makes sense for deals filed on or after 2026-08-04. Of the 33, 15 were.
- **Fifteen months hold all 32 deals.** No 8-K of the 33 was filed before September 2025. Reading from January 2025 on, as the roadmap planned, costs about half as much again and adds no deal to compare.
- **About 75,000 filings.** At one request per second that is about 21 hours of fetching. A cloud session can end at any time over so many hours. A job on GitHub can run for six hours, and one month of filings fits into that.
- **A workflow started by hand must be on `main`.** GitHub starts a workflow from its "Run workflow" button only if its file is on the default branch. So the program for the history reaches `main` before it runs, and the package needs two pull requests.
- **The history must not reach the page by accident.** If the history wrote into the folders the page reads, the committed page would no longer match what the build writes. The daily run would then fail its tests. So the history writes into a folder of its own until the second pull request.

## In scope

1. **The history run.** `python -m history.run <month>` collects every filing day of one month, sends the model's questions in batches and reads the answers. Then it asks for the fields of every row labelled "yes" or "borderline". It works like the daily run, with the same programs, instructions and checks for names, and writes into `history/data/`. It is safe to run twice: a second run of the same month asks nothing that is answered.
2. **The workflow "History".** `.github/workflows/history.yml`, started in the browser with a first and a last month. It runs one job per month, one after the other. Each job commits only the files of `history/data/` to `main`, and `history.commit` refuses anything else. One history run at a time. Its public log holds counts and no quote.
3. **The reference of the ledger's filings.** Claude labels the 33 8-Ks of the ledger under the rule in `docs/ai-deal-rule.md`, from their text, before the history run answers them. It also writes down why, for each one the rule does not count. The labels are committed before the first request of the history.
4. **The months 2025-09 to 2026-11.** First one month, 2025-09, which Claude checks. Then the other 14.
5. **T17 and the days earlier**, counted by a program and written into `docs/history-numbers.md`.
6. **The page.** It shows the history as one page per month, linked from the main page. The main page shows December as today, plus the list of months and the result of T17. In the second pull request the page and the daily run read `history/data/` too.

## Out of scope

- Any change to the rule, to the instructions of either request, or to a stored label or field
- A newer copy of the ledger. The measurement uses the copy of 2026-12-05 in `source_check/data/ledger.csv`
- The months before 2025-09
- The 32 deals of the ledger that package 001 found in no 8-K, or only in other forms ("More sources")
- Merging the filings of one deal into one deal ("Deals and company names")
- A second reading of the answers "no" of the history, as T15 did for December
- The map and the look of the page ("Map and design")
- The timer outside GitHub. T12 of package 008 decides that

## Acceptance criteria

First pull request:

1. The part "T17" of this spec has not changed since the commit that set the status to approved. The reference of the ledger's filings was committed before the first request of the history.
2. `python -m history.run <month>` collects, answers and asks for the fields of one month, into `history/data/`, with the instructions of packages 004 and 009 unchanged. A second run right after it sends no request to the model. The tests show this with a stand-in for the SEC and for the model.
3. The workflow starts only from `main`, only by hand, one run at a time. `history.commit` commits only files of `history/data/` and refuses every other file. A run that stops at the budget commits what it read.
4. Before each batch, the run adds up what the history has cost and what the batch will cost. If the sum is above 120 dollars, it sends nothing and ends as "stopped: budget".
5. The page, the numbers files and the daily run do not change through a history run. The daily run's checks still pass after one.

Second pull request:

6. `history/data/` holds a file of filings, of answers and of fields for each month from 2025-09 to 2026-11. Every quote stored stands word for word in its filing, and every quote of a row passed the check for names. The log holds no quote.
7. `docs/history-numbers.md` holds for each month the filings, the answers, the rows and the cost. It holds T17 with its band, every deal of the 33 with the reference label, the run's label and why where the two differ, and the days earlier for the deals filed on or after 2026-08-04. A program writes it from files in the repository.
8. The page shows one page per month of the history with the rows, their fields and quotes, and on the main page the list of months and the result of T17 with a link to the numbers file. A test fails while the committed page differs from what the build writes.
9. No row of the files of filings, answers and fields of December 2026 changed in this package. `python -m fresh_sample.check` still ends every line in "ok".
10. The package cost at most 120 dollars. `python -m history.check`, `python -m page.check`, `python -m daily.check` and `python -m extraction.check` end no line in "FAILED". No file holds a secret, an e-mail address or the name of a person. Nothing of a filing's text stays outside GitHub's runners.

## How to check

Claude runs these and shows the output. Q looks at the pull requests, the run on GitHub and the page in the browser.

| Criterion | Command | What should appear |
|---|---|---|
| 1 to 5 | `.venv/bin/pytest tests/test_history.py` and `.venv/bin/python -m history.check` | All tests pass. One line per criterion, each ending in "ok" |
| 2, 3 | The run of 2025-09 on GitHub, in the browser under "Actions" | A green run, and a commit on `main` that changes only `history/data/` |
| 6, 7, 9, 10 | `.venv/bin/python -m history.check` and `-m fresh_sample.check` | Every line ends in "ok" |
| 8 | `.venv/bin/python -m page.check` and `.venv/bin/pytest` | Every line "ok", all tests pass |
| 10 | `.venv/bin/python -m daily.check`, `-m extraction.check` | No line ends in "FAILED" |

## Decisions needed

Each decision holds the recommended choice already. One "yes" approves them all.

No new dependency, service or tool. GitHub's runners cost nothing for a public repository.

### Which months

**Recommended:** 2025-09 to 2026-11, 15 months, about 75,000 filings. They hold all 32 deals of the ledger whose 8-K was filed before December.

**Alternatives:** from 2025-01, as the roadmap planned: 23 months, about 115,000 filings, about 160 dollars, no further deal of the ledger. Or only 2026: 11 months, about 80 dollars, 28 of the 32 deals.

### The budget

**Recommended:** at most 120 dollars for the package. The estimate is about 100: about 73 for the answers, about 28 for the fields of about 1,400 rows. A batch that would take the package above 120 is not sent, and Q decides. Q raises the monthly limit of the console to 150 dollars while the history runs, because the daily run also spends in the same month.

**Alternative:** no fields for the history. That saves about 28 dollars, and the rows of the history show only the label and its quote.

### Where it runs

**Recommended:** the workflow "History" on GitHub. It commits the data of each month to `main` itself, only into `history/data/`, as the daily run does with its files. The key and the SEC's contact string are already secrets of the repository. The fetched text lives only on GitHub's runner and is gone after each job.

**Alternative:** a cloud session runs the months and commits to the branch of the package. Nothing commits to `main` without a pull request. But about 21 hours of fetching in a session that can end at any time, and the fetched text has to be deleted by hand.

### One month first

**Recommended:** Q starts the workflow for 2025-09 alone. Claude checks its row in the log, its numbers and a sample of its rows. Q then starts 2025-10 to 2026-11 in one run, which takes about two days. The daily run goes on as before.

**Alternative:** all 15 months in one run. Faster by about a day, but a mistake costs up to 100 dollars before anyone sees it.

### Two pull requests

**Recommended:** the first one holds this spec, the program, the workflow, its tests and the reference of the ledger's filings. Q merges it, then starts the runs. The second one holds the numbers file, T17 and the page. The page shows the history only after T17 is measured.

**Alternative:** none. A workflow that is started by hand has to be on `main` first.

### T17: how many deals of the ledger the run finds

The set: the 33 8-Ks of the ledger that package 001 found. Claude's reference label under the rule decides which of them count: those it labels "yes" or "borderline". A deal counts as found when the run labelled its 8-K "yes" or "borderline". A filing that was not collected counts as not found. Hut 8's 8-K of 2026-12-01 is in the set, with the run's stored answer.

| Found, of the 8-Ks that the reference counts | What follows |
|---|---|
| 85 % or more | The page gives the number. "More sources" is the next package |
| 70 % to 84 % | The page gives the number, and the numbers file says for each missed deal why the model missed it. "More sources" is the next package |
| Less than 70 % | The page gives the number. Q decides whether the instructions of the first request change before "More sources" |

The page and the numbers file also give how many of the 33 the reference does not count under the rule, and why. Those count neither as found nor as missed.

Why 85 %: in package 004 the model labelled 22 of 25 reference "yes" of November as "yes" (88 %). A share well below that would mean the history behaves worse than that measurement.

**Alternative:** count all 33 against the ledger, without a reference under the rule. Then a total that the rule does not count, such as a backlog, would count as a missed deal of the model.

### The days earlier

For each deal of the 33 that was filed on or after 2026-08-04 and that the run found: the days from the morning after its filing, when the daily run would have shown it, to the day the ledger recorded it. The numbers file lists each one and their median. No threshold: it says how early the page is, and nothing follows from it.

### Other decisions

| Decision | Recommended | Why | Alternative |
|---|---|---|---|
| How the history asks the model | In batches, one per filing day for the label, one per month for the fields | Half the price. The fields were measured in a batch | One request at a time, as the daily run asks for the fields. Twice the price |
| What the page shows | One page per month of the history, linked from the main page. The main page stays as it is, with the list of months and T17 | About 1,400 rows do not fit one page you can read | All rows on one page |
| The folder | `history/` | Says what it holds | `daily/` |

## Open questions

None.

## New concepts

- **History:** the filings of the months before the page started, read afterwards with the same programs.
- **The ledger:** the AI Compute Deal Ledger of Regards of Wallstreet, a public list of large AI deals. Here it is a yardstick, not the truth.
- **Recorded date:** the day the ledger added a deal. It says when the ledger knew of it, not when the deal was made.
- **Job:** one part of a workflow on GitHub, on a machine of its own. A job can run for up to six hours.
