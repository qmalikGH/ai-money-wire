# 008 Schedule

Status: done, T12 at 6 of 7 days: a small package builds the timer outside GitHub

## Goal

From this package on, the chain runs on GitHub every day without anyone starting it: it collects the 8-K filings of the last filing days, asks the model, checks the answers, rebuilds the page and publishes it. A run that fails leaves no gap in the data and nothing wrong on the page.

## Context

Until now every run was started by hand in a cloud session. The data ends on 2026-12-04. The filing days 2026-12-07 to 12-11 are missing.

What earlier packages found and sent to this spec:

| Finding | From |
|---|---|
| GitHub's own schedule started 0 of 6 runs that were due. That was in the private repository `AI-Money-Map`, one day old, within about five hours. The SEC answered all 3 test runs from GitHub with 200. Q chose on 2026-12-06 the timer built into Supabase, "if no fix within GitHub is found" | Package 001, review of 2026-12-06 |
| A push that a workflow makes with GitHub's own token starts no other workflow. So a run that commits new answers does not start "Checks" or "Page" by itself | Spec 006 |
| The privacy notice says: "Before a quote is published, it is read, and a quote that names a person is left out." In a run without a person, nobody reads it | Spec 006 |
| `extraction/report.py`, `extraction/check.py` and `page/check.py` name the four days of December in their code | Spec 006 |
| The request logs grow by one row per filing | Spec 006 |
| One month of the source costs about 5 dollars with the Batch API. The four days of December cost 0.61 dollars for 802 filings. 4 of the 802 filings cause 35 % of that | Package 004, spec 006 |

What Claude found while writing this spec:

- **Every filing would be fetched twice.** The Collector fetches a filing and keeps the readable text. The answer program fetches the same filing again, because it keeps its cut in another cache. In a cloud session that was hidden by the cache. On GitHub every run starts with empty caches.
- **A batch is lost when the machine goes.** The answer program notes a batch that was sent but not answered in its cache. On GitHub the cache is gone after the run. The batches of December each ended within about seven minutes, but Anthropic gives a batch up to 24 hours.
- **The log of a run on GitHub is public**, because the repository is public. Whatever a program prints can be read by anyone.
- **No quote named a person so far.** Claude read the 68 quotes stored up to now and took none out. So the share is small, but 68 quotes cannot show that it is zero.
- **A change in the answers of 2026-12-01 to 12-04 would change the sample of package 007**, because the draw is made from those answers. So this package leaves them alone.

Two facts that this project has not measured: the SEC puts the daily index of a filing day online in the night after it, at about 03:00 UTC as far as Claude knows. And GitHub switches a schedule off in a public repository after 60 days without activity in it. The run log will show the first. Claude checks the second when the workflow is built.

## In scope

1. **The daily run**, `python -m daily.run`: one program that runs the chain for the last days, as decided below. It is safe to run twice. Every run adds one row to its log, `daily/data/runs.csv`: when, started by the schedule or by hand, which days, how many filings and answers were new, what it cost, and how it ended.
2. **The workflow** `.github/workflows/daily.yml`: starts the daily run at the two times decided below, and by hand. It commits what the run wrote to `main` and starts the publishing of the page, as decided below.
3. **Each filing is fetched once.** The answer program reads the cut that the Collector fetched in the same run.
4. **A batch that takes too long.** The run waits up to 120 minutes for the answers. After that it ends as "waiting", and the next run takes the answers of the same batch. No filing is sent to the model twice for this reason.
5. **The check for names.** A program asks the model whether a quote names a person, before the quote is stored. Thresholds T11 below. The privacy notice says what happens.
6. **The budget.** The run adds up what the month has cost. At the ceiling decided below it sends nothing more to the model.
7. **Every collected day, not four.** The numbers file, the page and the check programs cover every filing day that was collected. The sample of package 007 keeps its four days.
8. **The request logs**, one file per month, as decided below.
9. **A rehearsal** in the cloud session: the daily run for the missing days 2026-12-07 to 12-11. Its data is part of the pull request, so Q sees the page with the new days before he merges.
10. **The first runs on GitHub**, after the merge: one started by hand, then seven days of the schedule, measured against T12 below.
11. A check program, `python -m daily.check`, and tests for everything new.
12. `docs/schedule.md`: what runs when, what the rehearsal and the two thresholds showed, and a section "Not measured". `CLAUDE.md`, `README.md` and "Where we stand" in `docs/roadmap.md`, brought up to date.

Q's part, about 15 minutes in all:

- Approve this spec, its decisions and the plan with one "yes"
- Create two keys in Anthropic's console. Enter one in a form that the Claude app shows, for the rehearsal. Store the other as the secret `ANTHROPIC_API_KEY` of `ai-money-wire`. If the console offers a monthly limit, set it to 20 dollars
- Store the SEC contact string as the secret `SEC_USER_AGENT` of `ai-money-wire`
- Revoke the key of package 004, if not done yet
- Merge the pull request. Claude gives the steps for each of these when it is their turn

## Out of scope

- The timer outside GitHub. It is built only if T12 says so, in a small package of its own
- Any change to the instructions of the model, to the rule, or to a stored answer of 2026-12-01 to 12-04. Snowflake's filing of 2026-12-02 stays failed
- A person's check of the new rows. The page says for each of them "not checked"
- Filings that the SEC adds to a day after the run has collected it
- More than one update per filing day. The SEC's daily index comes once a day
- A message to Q when a run fails. The page shows the time of the last run, and Claude reads the run log at the start of every session
- Pages for older days, a search, a feed. The table of the page grows by about five rows per filing day until the package "Map and design"
- A rule that protects the branch `main`
- The forms 6-K and 10-Q, and every other source

## Acceptance criteria

1. The parts "T11" and "T12" of this spec have not changed since the commit that set the status to approved. The two test sets of T11 were committed before the first number of T11.
2. The daily run handles the last seven days that are over, oldest first, and none before 2026-12-05. No row of 2026-12-01 to 12-04 in the files of filings and answers changed in this package, and `python -m fresh_sample.check` still ends every line in "ok".
3. A second run right after a complete one fetches no filing, sends nothing to the model, and changes nothing but the logs.
4. In one run, no filing is requested from the SEC twice. The run logs of the rehearsal show 0 requests to the SEC by the answer program.
5. A run whose batch has not ended after 120 minutes ends as "waiting" and stores which batch it sent. The next run reads the answers of that batch and sends no second one.
6. No quote is stored unless the check for names answered that it names no person. Every quote of a filing day from 2026-12-05 on has a row in the log of that check. The log holds no quote.
7. `docs/name-check-numbers.md` holds the numbers of T11, written by a program from files in the repository.
8. When the month has cost 15 dollars or more, the run sends nothing to the model and ends as "stopped: budget".
9. When the tests or a check program fail on what a run wrote, the run commits only its logs, and the page stays as it was. After such a run, a run started by the schedule does nothing but write its log row. A run started by hand works again.
10. A commit of the daily run changes only files in `collector/data/`, `extraction/data/` and `daily/data/`, the file `docs/extraction-numbers.md` and the files of `page/site/`. The workflow refuses to push anything else.
11. The numbers file and the page show every collected filing day, the newest first. A test fails while the committed page differs from what the build writes.
12. The privacy notice says that a program checks each quote for names and that no person reads it before it is published. Each row of the page from 2026-12-05 on says "not checked" under "Person".
13. The workflow starts only by its schedule and by hand, never from a pull request. A secret is handed only to the step that needs it. What the daily run prints holds no quote.
14. The rehearsal collected and answered every filing of 2026-12-07 to 12-11. No two requests to the SEC were less than one second apart. `python -m daily.check`, `python -m extraction.check` and `python -m page.check` end no line in "FAILED".
15. After the merge: a run on GitHub started by hand ends without a failure. Its commit on `main` carries a no-reply address and changes only the files of criterion 10. After it, the page on the web is the committed file, byte for byte.
16. After the merge: `docs/schedule.md` holds the result of T12 for the first seven days.
17. `docs/schedule.md` exists and has a section "Not measured". No file holds a secret, an e-mail address or the name of a person. The caches of this package are deleted.

Criteria 15 and 16 can only be checked after the merge. Until then the status says so, as `specs/README.md` allows.

## How to check

Claude runs these and shows the output. Q can run them too.

| Criterion | Command | What should appear |
|---|---|---|
| 1, 2, 4, 6, 7, 10, 14 | `.venv/bin/python -m daily.check` | One line per criterion, each ending in "ok" |
| 2 | `.venv/bin/python -m fresh_sample.check` | Every line ends in "ok" |
| 3, 5, 8, 9, 10, 13 | `.venv/bin/pytest tests/test_daily.py` | All tests pass. They use a stand-in for the SEC and for the model |
| 11, 12 | `.venv/bin/python -m page.check` and `.venv/bin/pytest` | Every line "ok", all tests pass |
| 14 | `.venv/bin/python -m extraction.check` | No line ends in "FAILED" |
| 15 | `curl -s https://qmalikgh.github.io/ai-money-wire/ \| cmp - page/site/index.html` | Nothing |
| 15, 16 | `gh api "repos/qmalikGH/ai-money-wire/actions/workflows/daily.yml/runs?per_page=30"` | The runs, each with how it was started, when, and how it ended |
| 17 | `.venv/bin/pytest` and `ls collector/cache extraction/cache` | All tests pass. The folders are gone |

Q looks in the browser: at the page with the new days in the pull request, and after the merge at the tab "Actions" of `ai-money-wire`, where each run is listed.

## Decisions needed

Each decision holds the recommended choice already. One "yes" approves them all.

No new dependency, service or tool. The check for names uses the package `anthropic`, which package 004 added.

### How often, and when

**Recommended:** the page updates once per filing day. The workflow starts every day at 07:23 and at 13:23 UTC. The second start is the reserve: if the first one did everything, the second sends one request to the SEC, finds nothing new and writes its log row. On Saturdays, Sundays and holidays the SEC lists no day, and the run ends the same way.

Why these times: the index of a filing day should be online at about 03:00 UTC. 07:23 leaves four hours. The page is new before 09:00 in Germany. Minute 23, because GitHub starts runs late at the full hour.

**Alternative:** one start a day. Half as many commits of the run on `main`, about 365 a year and not 730. A start that GitHub drops then delays the page by a day.

### The timer

**Recommended:** GitHub's own schedule, tested again in `ai-money-wire` under T12. The timer of Supabase is built only if T12 fails. Reason: it needs a Supabase project, a second secret that may start workflows, and code in a second place. The test of package 001 ran in a private repository one day old. Seven days in the public repository say more.

Until T12 is measured, nothing waits for it: each run looks back seven days, so a start that did not happen costs a delay and no data. The next package starts right after the merge.

**Alternative:** build the timer of Supabase now, without a new test. One to two more days of work, and one more place where something can break.

### T12: does GitHub's schedule start the runs

Measured over the first seven days after the merge on which both start times lie. A day counts as started when a run started by the schedule began before 17:00 UTC of that day. Read from GitHub's list of runs.

| Days started | What follows |
|---|---|
| 7 of 7 | GitHub's schedule stays. No timer outside GitHub |
| 6 or fewer | A small package builds the timer outside GitHub, with Supabase, as Q chose on 2026-12-06 |

`docs/schedule.md` also gives, for each of the 14 start times, whether a run started and how late.

### The run commits to `main`

`CLAUDE.md` says: "Never commit to `main`." The page is published from `main`, so new data has to get there every day.

**Recommended:** the workflow commits to `main` directly, under four conditions. Only the files of criterion 10: data, logs, the numbers file, the page. Never code. Only after the tests and the check programs passed on the machine of the run. With GitHub's own account for workflows, which carries a no-reply address. With a message that starts with "run:" and not with a package number. `CLAUDE.md` then says that the rule holds for Q and for Claude, and that the daily run is the one exception.

**Alternative:** the run opens a pull request every day and Q merges it. Q sees every change before it is public. The page then updates only when Q has time, and the project is no longer a run without a person.

### Quotes that name a person

**Recommended:** before a quote is stored, a program asks Claude Haiku 5.5 one question: does this text name a person? A quote for which the answer is "yes", or for which no clear answer came, is not stored. The answer keeps its label, and its quote check says "names a person", as `extraction/withhold.py` does it by hand today. The row is then not in the table of the page, but it counts in the numbers of its day. The question goes out as a single request, not in a batch, because the answer is needed at once. About five quotes a day cost less than a cent.

What counts as naming a person: the name of a human being, also a title with a family name. A company whose name comes from a person does not count, nor does a role without a name.

The privacy notice then says: "Before a quote is published, a program asks a language model whether it names a person. A quote that does is left out. No person reads a quote before it is published." This is not legal advice. Q checks.

**Alternative A:** no check. The notice says that nobody reads the quotes, and a name is taken out when someone reports it. Simpler. But a name that was committed stays in the history of a public repository.

**Alternative B:** the run publishes a row without its quote until Claude has read it in a session. Then the newest rows of the page, the ones a reader comes for, stand there without what shows that they are true.

### T11: does the check for names work

Measured in the cloud session, before the rehearsal. Two sets, committed before the first request of the measurement:

- **Set A:** 30 sentences that name a person, written by Claude in the style of a filing, with invented people and invented companies. No real filing is used, so that no name of a real person is stored.
- **Set B:** the 68 quotes stored so far. Claude reads them once more and confirms that none names a person.

| Result | What follows |
|---|---|
| The check finds the name in 30 of 30 of set A, and wrongly reports one in at most 3 of the 68 of set B | The daily run stores the quotes that passed the check |
| It misses a name in set A | The schedule is not switched on. Runs are started by hand and Claude reads the quotes, as until now. Q decides how to go on |
| 30 of 30, but more than 3 false reports in set B | The check is safe but costs rows. Q decides whether to accept that |

The instructions of the check are committed before the measurement. If they change afterwards, the measurement is repeated in full. In the rehearsal Claude also reads every new quote, and `docs/schedule.md` says how often the check and Claude differed. That number has no threshold.

### The budget

**Recommended:** 15 dollars per calendar month, three times what a month cost by the measurement of package 004. The run adds up the cost column of the run logs of the month before it sends a batch. At 15 dollars it sends nothing and ends as "stopped: budget". The limit in Anthropic's console, 20 dollars, is the second lock, outside the code.

**Alternative:** 25 dollars, the ceiling of package 004. More room for a month with many long filings, and more money gone before a mistake in the code is noticed.

### When a check fails

**Recommended:** if the tests or a check program fail on what a run wrote, the run commits only its logs. From then on a run started by the schedule does nothing, until a run is started by hand. Reason: a failed check means the code met data it does not understand. Repeating the run twice a day would fetch the same filings from the SEC and pay the model again, each time for nothing.

A failure of another kind, such as no answer from the SEC or from the model, does not stop the schedule. What was stored is kept, and the next run goes on from there.

**Alternative:** every run tries again. No person is needed when the cause goes away by itself. The budget is then the only brake.

### Other decisions

| Decision | Recommended | Why | Alternative |
|---|---|---|---|
| How far a run looks back | Seven days that are over, none before 2026-12-05 | Covers a long weekend and several failed runs. A day that is complete costs no request | Three days: fewer rows in the log, and a gap after four bad days |
| Where the rehearsal runs | In the cloud session, on 2026-12-07 to 12-11, with its data in the pull request | Q sees the result before the merge. The first run on GitHub then has little to do | The first run on GitHub fills the gap. Nothing is tried before the merge |
| How long the run waits for a batch | 120 minutes | December's batches took about seven minutes. GitHub charges nothing for the minutes of a public repository | 24 hours is not possible: GitHub ends a job after six |
| The request logs | One file per month, as for the filings. The files of today are renamed | A log of a year would be about 15 megabytes in one file that changes every day | Leave them until "History and the ledger", where they would grow by about 140,000 rows |
| The name of the folder | `daily/` | Says what it is. `schedule/` would name the timer, not the run | `schedule/` |
| Two keys or one | Two: one for the cloud session, one for GitHub | Each can be revoked without stopping the other | One key in both places |
| Who starts the first run on GitHub | Claude, through GitHub's API. If the cloud session may not, Q clicks "Run workflow" in the tab "Actions" | One click less for Q | Q always |

## Open questions

None.

## New concepts

- **Cron line:** the line in a workflow file that says when it starts. `23 7 * * *` means 07:23 UTC on every day.
- **`workflow_dispatch`:** a start by hand, with a button on GitHub or through GitHub's API.
- **GitHub's own token:** a key that GitHub hands to a running workflow, valid for this run only. The workflow commits with it. A push made with it starts no other workflow.
- **Looking back:** each run handles the last seven days and not only yesterday. What an earlier run missed, the next one catches up.
- **Safe to run twice:** a second run finds the work done and changes nothing. That is what makes the reserve start and the looking back harmless.
- **Failing closed:** when the check for names gives no clear answer, the quote is treated as if it named a person. A fault then costs a row, not someone's privacy.
- **Stand-in:** in the tests, a small piece of code that answers in place of the SEC or the model. So the tests send no request and cost nothing.
