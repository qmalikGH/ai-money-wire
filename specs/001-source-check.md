# 001 Source check

Status: done

## Goal

Five questions about the source have measured answers in `docs/source-check.md`, and a program can recompute every number in them from files in this repository. What each number has to reach was fixed before the first measurement.

## Context

The idea was reviewed twice on 2026-12-05, once by Claude Code and once by Claude in chat. Both reviews found the same gaps, and neither could close them:

- Nobody has read the filings. How many of them report a real AI deal is unknown.
- The deals in the headlines are often not under item 1.01 of an 8-K. How many are is unknown.
- No request with a contact string has been tested, neither from a cloud session nor from GitHub.
- The cost estimate rests on an assumed length of 8,000 tokens per filing.
- The numbers that exist (754, 637, 71) come from chat sessions. Nobody can recompute them.

Each of the first three can change what gets built. That is why this package comes before the first collector (principle 2 in `docs/roadmap.md`). It builds no part of the later pipeline.

The results feed the decisions listed under "Open decisions" in the roadmap: which filings the run reads, keyword or not, how often the page updates, where the run lives, model and budget. The labels made here become the start of the labelled set in Phase 1.

One limit is known from the start: everything is measured on one month, November 2026.

## In scope

Answers to five questions, for filings filed from 2026-11-01 to 2026-11-30:

1. **Counts.** Does the SEC's full-text search for "artificial intelligence" in 8-K filings return the reported 754 documents in 637 filings, 71 of them with item 1.01? And how many 8-K filings with item 1.01 were filed in that month in total, without any keyword?
2. **Real deals.** What share of the filings reports a real AI deal?
3. **Coverage.** What share of the deals in the AI Compute Deal Ledger appears in an SEC filing by one of the parties, in which form and under which item?
4. **Access.** Do requests with the contact string succeed, from a cloud session and from scheduled runs on GitHub?
5. **Length and cost.** How long are the filings, and what would it cost to read one month of them with a language model at the published price?

What gets delivered:

- `docs/source-check.md`: the five answers in words, the method for each, and what could not be measured
- `docs/source-check-numbers.md`: every number, written by a program from the data files
- `source_check/`: the programs. Under `source_check/data/`: the data files and a log of every request to the SEC
- Tests for the request rules and for the quote check
- A temporary GitHub workflow, the probe: once an hour for 48 hours it sends one request to each of the three SEC hosts. It is removed at the end
- `.env.example` gains the name `SEC_USER_AGENT`, without a value
- `docs/roadmap.md`: the section "What we know so far", updated with the measured values

The work comes in three steps. Q reviews each step on its own (see the last row under "Other decisions"):

- **Step 1, rules and access:** the request rules with their tests, and the probe. This step goes to `main` first, because a schedule only runs from the default branch
- **Step 2, counts and labels:** questions 1 and 2, with Q's 15 labels
- **Step 3, coverage, length, results:** questions 3 and 5, the result of the probe, the two result files

Q's part:

- Create the secret `SEC_USER_AGENT` on GitHub: Settings, "Secrets and variables", "Actions". The value is a name and an e-mail address, as the SEC asks for. About 2 minutes
- Approve the network change for cloud sessions. Claude asks for it through the app, and Q sees the exact list of hosts before he decides
- Label 15 filings as yes, borderline or no, without opening Claude's labels. About 30 minutes

## Out of scope

- Any call of a language model from a program. Claude labels in the session, by reading the filings
- The daily collector, storage, the page
- Filings from other months, except the ones needed to look up a deal of the ledger
- Labelling filings of forms 6-K and 10-Q, or texts from company newsrooms
- Any of the open decisions in the roadmap. This package delivers the numbers. Q decides in the specs that follow
- Storing the full text of filings in the repository. The repository holds addresses, checksums, labels and short quotes
- Names or contact details of people in any data file (see "Personal data" in `CLAUDE.md`)

## Acceptance criteria

Step 1, rules and access:

1. The three parts "The rule for a real AI deal", "How things are measured" and "Thresholds" of this spec have not changed since the commit that set the status to approved. That commit is older than the first commit with a data file.
2. With `SEC_USER_AGENT` not set, the fetch program stops with a message before it sends a request.
3. The contact string is in no file, in no commit, and in no log of a workflow run.
4. `.env.example` names `SEC_USER_AGENT` and gives it no value.
5. The request log has one row for every request from a cloud session to the SEC, with the run it belongs to. No run sent more than 1,500 requests, no two requests are less than one second apart, and no address was fetched twice in one run.
6. The numbers file gives, for each of the three SEC hosts, how many requests from a cloud session got which status.
7. The numbers file gives the times at which the schedule on `main` was due to start the probe, and the number of runs the schedule started. If it started any, the file gives how many of them got status 200 from all three hosts and names the band of threshold T4. If it started none, the file says that T4 is not measured.

   Changed by Q on 2026-12-06. Before, this criterion asked for at least 24 runs started by the schedule. GitHub's schedule started none of the 6 runs due by then, and Q decided to take this as the answer to question 4.
8. At the end, the workflow file of the probe is no longer in the repository.

Step 2, counts and labels:

9. The numbers file gives the measured counts next to the reported 754, 637 and 71, the measured sizes of the four groups next to the reported 71, 153, 395 and 18, and the number of all 8-K filings with item 1.01.
10. For one filing day, the list of 8-K filings with item 1.01 was compared with the item codes on each filing's own index page. Both counts are in the numbers file, and every difference is listed by accession number.
11. Every filing of group A and 40 filings of group B have a label and the three recorded facts. Drawing the sample again gives the same 40 filings.
12. Every label "yes" or "borderline" has a quote of at most 30 words. The quote check found each quote word for word in the filing. No quote names a person, and no data file contains an e-mail address or a telephone number.
13. Q's 15 labels are in the repository, in a commit that is newer than the commit with Claude's labels. The numbers file gives the agreement as "x of 15" and names the band of threshold T3.
14. The numbers file gives the share of "yes" in group A and in group B, each with a 95 % interval, and the number of filing days with at least one "yes" in group A. It names the band of threshold T1.

Step 3, coverage, length, results:

15. `docs/source-check.md` names the address of the ledger, the day it was read, the licence stated there, and the number of deals.
16. Every deal of the ledger has exactly one of the five outcomes. Every outcome 1, 2 or 3 names an accession number and a quote, and the quote check found the quote in that filing.
17. The numbers file gives the share of each outcome and names the band of threshold T2.
18. The numbers file gives the median, the 90th percentile and the maximum of the length for each of the three cuts, the three token estimates, the number of filings above 100,000 tokens, and the monthly cost for both volumes. `docs/source-check.md` names the price list and its date.
19. No program in `source_check/` calls a language model.
20. `docs/source-check.md` answers each of the five questions, names for every number its line in the numbers file, and has a section on what could not be measured.
21. Running the report program again changes no file.
22. The section "What we know so far" in `docs/roadmap.md` gives the measured values next to the reported ones.
23. The test command and the lint command from `CLAUDE.md` pass. There are tests for the gap between two requests, the cache, the stop after a refusal, the missing contact string, and the quote check.
24. No fetched filing is in the repository. Git ignores the folder with the fetched files.

## How to check

Four commands. The first three need no network and no contact string, so Q can run them on a fresh clone after the setup command.

- Report: `.venv/bin/python -m source_check.report` writes `docs/source-check-numbers.md` from the data files
- Check: `.venv/bin/python -m source_check.check` tests the data files against the rules and prints one line per rule, ending in `ok` or `FAILED`
- Test: `.venv/bin/pytest`
- Quotes: `.venv/bin/python -m source_check.quotes` compares every quote with the fetched filings. It needs the fetched filings, so Claude runs it in the session and shows the output

| Criterion | What to do | Expected |
|---|---|---|
| 1 | Run `git log --format="%h %ad %s" --date=short -- specs/001-source-check.md` and the same command with `source_check/data` at the end. Then run `git diff <approval commit> HEAD -- specs/001-source-check.md` | The approval commit is older than every commit with data. The diff shows changes only in the status line, in "Decided by Q" lines, in answers under "Open questions", and in criterion 7 and its row in this table, which Q changed on 2026-12-06 |
| 2 | Run `env -u SEC_USER_AGENT .venv/bin/python -m source_check.fetch` | A message that `SEC_USER_AGENT` is not set. No new row in the request log |
| 3 | Run `git grep -i "<your address>"` and `git log --all --oneline -S"<your address>"`. Open the log of one probe run on GitHub | No output from both commands. The log shows no address |
| 4 | Open `.env.example` | The name `SEC_USER_AGENT` with a comment and no value |
| 5 | Run the check command | The lines "requests per run", "shortest gap" and "repeated addresses" end in `ok` |
| 6, 7 | Open `docs/source-check-numbers.md`, parts "Access" and "The probe on GitHub". On GitHub, open the "Actions" tab, choose "SEC probe" and filter the runs by the event `schedule`. Then run `git log --first-parent --format="%h %cI %s" origin/main -- .github/workflows/sec-probe.yml` and compare it with `source_check/data/probe_schedule.csv`. Run the check command | The number of runs started by the schedule matches the list on GitHub. The times in the schedule file match the commits on `main`. The lines "probe runs" and "probe schedule" end in `ok` |
| 8 | Run `git ls-files .github/workflows` | Only the workflow from package 000 |
| 9, 14, 17, 18 | Open `docs/source-check-numbers.md` | Every number named in these criteria is there. For T1 and T2 one band is named |
| 10 | Run the check command | The line "cross-check of one day" ends in `ok` and gives both counts |
| 11 | Run the check command | The lines "labels complete" and "sample can be drawn again" end in `ok` |
| 12, 16 | Read the output of the quotes command that Claude shows. Then pick three rows yourself, open the link of each, and search the page for the quote | The output says how many quotes were checked and that all were found. The three quotes are on their pages |
| 12 | Run the check command. Then read down the column with the quotes in the labels file | The line "no contact details in the data files" ends in `ok`. No quote names a person |
| 13 | Run `git log --format="%h %ad %an %s" --date=iso -- source_check/data/labels_claude.csv source_check/data/labels_q.csv` | The commit with Q's labels is newer than the commit with Claude's labels |
| 15 | Open `docs/source-check.md`, part "Coverage" | Address, day, licence and number of deals are named |
| 16 | Run the check command | The line "every deal has one outcome" ends in `ok` |
| 19 | Open `requirements.txt` and run `git grep -n -i -e "anthropic" -e "openai" -- "source_check/*.py"` | No package for a language model. No output from the command |
| 20 | Read `docs/source-check.md` | Five answers, each number with its line in the numbers file, and the section "Not measured" |
| 21 | Run the report command, then `git status --short` | No output |
| 22 | Open `docs/roadmap.md`, section "What we know so far" | The measured values stand next to the reported ones |
| 23 | Run `.venv/bin/pytest -v` and the lint command | No failed test, no findings. The list of tests shows the five named in the criterion |
| 24 | Run `git ls-files source_check` and `git check-ignore source_check/cache` | Programs and data files only, no fetched filing. The second command prints the folder name |

## Decisions needed

Q decides every part of this section when he approves the spec. Afterwards the first three parts stay fixed.

### The rule for a real AI deal

A filing is labelled from its own text and its exhibits. What is known from the news does not count.

**yes**: the text states all three:

1. **An agreement with a specific other party.** The company that files, or one of its subsidiaries, has signed an agreement or reports it as agreed. The other party is named, or described so that it is clearly one specific party, for example "a leading AI laboratory".
2. **Money or capacity.** Under the agreement one side pays, lends or invests money, or delivers computing capacity, data centre space, power or chips.
3. **AI as the stated purpose.** The text itself says that the money or the capacity is for AI: training or running AI models, AI data centres, AI chips, AI cloud capacity.

**borderline**: two of the three are stated, and the third is unclear. Examples: the purpose is "high-performance computing" or "GPUs", and AI is not mentioned. The proceeds of a loan "may" go into AI data centres. An agreement is announced, and no specific other party can be made out.

**no**: everything else. Examples: AI appears only in the description of the company or in a list of risks. An employment agreement. A loan for general purposes. The purchase of a company that "uses AI".

In doubt, the lower label wins: yes becomes borderline, borderline becomes no.

An agreement that is not binding can be a "yes". Whether it is binding is recorded next to the label and does not change it.

Three facts are recorded for every labelled filing. They are not part of the label:

- the other party: named, described, or absent
- the amount: exact, "up to", or none
- the status as the text gives it: definitive, not binding, or a change to an earlier agreement

| Decision | Recommended | Reason | Alternative |
|---|---|---|---|
| The rule above | As written | It can be applied from the text alone, and each of the three conditions can be shown with a quote | Q changes any part of it before approving |
| Minimum size | None. The amount is recorded | Item 1.01 already asks that the agreement is material for the company. Many filings name no amount, so a minimum could not be applied to them. Deals below the ledger's minimum are what this project adds | At least 100 million dollars, as in the ledger. Easier to compare with the ledger, but filings without an amount fall out |

Decided by Q on 2026-12-05: the rule as written, and no minimum size.

### How things are measured

**The search.** The phrase "artificial intelligence", form 8-K, filed from 2026-11-01 to 2026-11-30. The idea paper does not say whether the phrase was in quotes or whether changed filings (8-K/A) were included. Both variants are measured and reported. The variant closest to the reported 637 filings defines the groups.

**The sources.** Question 1 uses the full-text search, because the reported numbers come from it. The count of all 8-K filings with item 1.01 also comes from the search, by looking for the heading of the item: the SEC's official index does not carry item codes, and reading every 8-K of the month one by one would fetch far more than is needed. One day is checked against the official daily index and the filings' own index pages (criterion 10). If the search misses more than one in ten of that day's filings with item 1.01, the count for the month is reported as a lower bound. Company numbers and lists of a company's filings come from the SEC's JSON files and its service at `data.sec.gov`.

**The groups.** Every filing found belongs to one group:

- Group A: it carries item 1.01 (reported: 71)
- Group B: no item 1.01, no item 2.02, and item 7.01 or 8.01 (reported: 153)
- Group C: item 2.02 and no item 1.01 (reported: 395)
- Group D: all others (reported: 18)

**What is labelled.** Claude labels every filing of group A and a random sample of 40 from group B. Groups C and D are not labelled.

**The samples.** A program draws them with the seed 20261205: the 40 of group B, the 15 for Q (10 from group A, 5 from the 40 of group B), and the one filing day for criterion 10.

**Q's labels.** Claude commits its labels first. Q labels his 15 without opening that file. That Q did not look rests on his word, and `docs/source-check.md` says so.

**Quotes.** A quote counts as found when it is in the text of the filing or of one of its exhibits word for word. Only the kind and the number of spaces and line breaks may differ. A quote is cut so that it names no person and holds no contact detail.

**Coverage of the ledger.** The ledger is read once, and all its deals on that day count. Each deal gets the first outcome that fits:

1. A party to the deal filed an 8-K with item 1.01 that reports the deal, at most 30 days before or after the ledger's date for the deal.
2. A party filed an 8-K that reports the deal in the same period, without item 1.01.
3. Neither, but a party reports the deal in another form (for example 10-Q, 10-K, 6-K) at most 120 days after the ledger's date.
4. At least one party files with the SEC, and no filing that reports the deal was found. The search steps are written down.
5. No party files with the SEC.

A filing reports the deal when it says the agreement was made and names the other party. It also counts when the other party is not named but amount or capacity and date fit this deal and no other. Such a row is marked "party not named".

The share for threshold T2 is outcome 1 divided by all deals. The share among the deals with outcome 1 to 4 is reported next to it, without a threshold.

**Length.** Measured in characters of plain text, for the labelled filings and for all 8-K filings with item 1.01 of the day from criterion 10. Three cuts: the main document alone, the main document with attached press releases (exhibit 99), the main document with all exhibits.

**Tokens and cost.** No model is called. Tokens are estimated as characters divided by 4.0, by 3.3 and by 2.8. The cost is computed for each cut at the highest estimate, with 300 and with 2,000 tokens of output per filing, for two volumes: the size of group A, and all 8-K filings with item 1.01 of the month.

**Requests.** At most 1,500 in one run from a cloud session, and at most 150 from the probe in total. The rules under "Talking to the SEC" in `CLAUDE.md` apply. The probe and a cloud session can fetch at the same time: one request per second from the session and three per hour from the probe, against the SEC's limit of ten per second.

**Fetched files.** They are kept in the folder `source_check/cache`, which git ignores, and are deleted when the package is done. The request log keeps the address and the checksum of each file, so anyone can fetch it again and compare.

Decided by Q on 2026-12-05: as written.

### Thresholds

| | Measured number | Band | What follows |
|---|---|---|---|
| T1 | Filing days in November 2026 with at least one "yes" in group A. The search found filings on 19 days | 14 or more | Item 1.01 alone carries a page that updates every filing day |
| | | 6 to 13 | The page says "several times a week", or the source is widened before the page |
| | | 5 or fewer | Item 1.01 with this keyword cannot carry the page. Widening the source comes before the page |
| T2 | Share of the ledger's deals with outcome 1 | 70 % or more | Item 1.01 is the right first net |
| | | 40 % to under 70 % | Item 1.01 stays the first net. The page states the gap, and Phase 3 follows directly after Phase 1 |
| | | under 40 % | Item 1.01 is the wrong first net. Phase 1 starts from the form and item with the largest share |
| T3 | Filings of Q's 15 where Q and Claude gave the same label | 12 or more | Claude's labels are used for T1 and for question 2 |
| | | 11 or fewer | The rule is not clear enough. T1 and the shares of question 2 are reported as "not reliable". The rule is revised and the labelling repeated before Phase 1 |
| T4 | Share of the scheduled probe runs with status 200 from all three SEC hosts | 90 % or more | The scheduled run stays on GitHub Actions |
| | | 50 % to under 90 % | GitHub Actions, with a second try later on the same day. The spec of "Schedule" says how |
| | | under 50 % | The scheduled run needs another home. Q decides in the spec of "Schedule" |

For T1, only "yes" counts. The number of days with at least one "yes" or "borderline" is reported next to it.

T1 and T2 are in the plan Q approved on 2026-12-05. T3 and T4 were new in the draft of this spec.

Decided by Q on 2026-12-05: all four thresholds as written.

### Other decisions

| Decision | Recommended | Reason | Alternative |
|---|---|---|---|
| Network access for cloud sessions | Allow `efts.sec.gov`, `www.sec.gov`, `data.sec.gov` and the ledger's website `www.regardsofwallstreet.com` | Claude can run, check and repeat the programs where it writes them, and can read the filings it labels | All fetching runs in GitHub workflows. No change to the session's network, but every try needs a push, and Claude cannot read a filing while labelling it |
| Contact string in cloud sessions | The value Q approved on 2026-12-05. It is passed through the environment for each run and written to no file | The SEC asks for a name and an e-mail address. A session has no other way to get the value, because it cannot read GitHub secrets | Fetching only on GitHub, with the secret |
| Fetching and reading pages | Python's standard library | No new dependency. The request rules stay in code that Q can read | The libraries `requests` and `beautifulsoup4`, or `edgartools`, which is made for the SEC's data. Shorter code, but new dependencies, and with `edgartools` the request rules sit in someone else's code |
| Copy of the ledger | A copy of the day it was read, in `source_check/data/`, with name, link and licence, if the site states the licence CC BY 4.0 on that day. Otherwise only the numbers | Without the copy, the numbers of question 3 cannot be recomputed once the ledger changes | Only the numbers and the day. No data of others in the repository, but question 3 can then not be recomputed |
| How the package is cut | One spec, three steps, each reviewed and brought to `main` on its own | The whole is too much to read in 20 minutes. The five questions belong together, and the probe has to be on `main` before the rest is done | Three packages, 001 to 003, each with its own spec. Closer to rule 3 in `CLAUDE.md`, but two more specs to approve before the first number exists |

Decided by Q on 2026-12-05: the recommended choice in every row.

## Open questions

1. Are 15 filings the right size for Q's sample? With 15, the agreement is a rough number: 12 of 15 is 80 %, and the 95 % interval around it reaches from about 55 % to 93 %. With 30 filings it would be narrower and take Q about an hour. Proposal: 15 now. The package "Labelled set" in Phase 1 adds more labels from Q.

   Answered by Q on 2026-12-05: as proposed, 15 filings.

## New concepts

- **8-K, item, accession number**: an 8-K is a company's report on an important event. Items are the numbered sections that say what kind of event it is. The accession number is the SEC's own number for one filing, and it never changes.
- **Exhibit**: a document attached to a filing, for example the contract itself or a press release.
- **Contact string (User-Agent)**: a line sent with every request that says who is asking. The SEC wants a name and an e-mail address in it.
- **Full-text search and daily index**: two ways to find filings. The search finds words in the text. The index is the SEC's official list of everything filed on one day.
- **Threshold fixed in advance**: what a number has to reach is written down before it is measured. Otherwise every result can be explained as a success afterwards.
- **Random sample and seed**: a part of a group picked by chance. The seed is the start value of the chance. The same seed gives the same sample again, so nobody can pick the filings that suit them.
- **95 % interval**: the range in which the true share most likely lies. The smaller the sample, the wider the range.
- **Median and 90th percentile**: half of the filings are shorter than the median. Nine of ten are shorter than the 90th percentile.
- **Checksum**: a short fingerprint computed from a file. If the file changes, the fingerprint changes.
- **Token**: the unit in which a language model counts and bills text. A token is a little shorter than an English word on average.
- **Cache**: a local store of what was already fetched, so that nothing is fetched twice.
