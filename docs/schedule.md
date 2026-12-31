# The daily run

What package 008 built, and what it measured. Spec: `specs/008-schedule.md`.

State on 2026-12-20: the package is done. It is on `main` since 2026-12-12 (pull request 5, merged at 22:21 UTC). The check for names is measured (T11), the rehearsal has run, the first run on GitHub ended without a failure (criterion 15), and GitHub's schedule started the runs on 6 of the 7 days from 2026-12-13 to 12-19 (T12). By the rule of the spec, a small package builds the timer outside GitHub.

## What runs when

The workflow `.github/workflows/daily.yml` starts the program `python -m daily.run` every day at 07:23 and at 13:23 UTC, and when someone clicks "Run workflow". The second start is the reserve. It runs only from `main`, and it works on the newest commit of `main`, also when it had to wait for another run.

A run does this:

0. It takes the lock of the database (spec 014). If another program holds it, the run changes nothing, adds no row to its log, and ends as "busy". A lock older than six hours is left over from a run that stopped, and is taken. A run that cannot reach the database, or that the database refuses, sends no request to the SEC and none to the model, and shows as failed on GitHub.
1. It reads the answers of each batch that an earlier run sent, also when its day is older than seven days, and also when the month has cost its budget: the batch is paid for. A batch that has not ended stays noted, and the next run reads it.
2. It takes the last seven days that are over, the oldest first, and none before 2026-12-05. For each day it runs the Collector, if a filing of the day is not stored as fetched. Then it runs the answer program, if a fetched filing has no answer, or one that failed for a reason that can go away by itself (see "How a run can end"). The answer program reads the filings the Collector fetched, so each filing is requested from the SEC once. A filing that was fetched after its day's batch was sent goes into a batch of its own.
3. Before a quote is stored, the model is asked whether it names a person. A quote that does, or for which no clear answer came, is not stored.
4. It asks for the fields of every row of the page that has none: one request per filing, answered at once. Each quote of a field and the name of the other party are checked for the name of a person, as in step 3. Not if the run stopped early, or if the month has cost its budget. A row whose fields failed is shown without fields, and the next run asks again. Added by package 009, see `docs/fields-and-quality.md`.
5. It writes one row into the table `daily_runs`: when it started, who started it, which days, how many filings and answers were new, what it cost, how it ended.
6. It rebuilds the numbers file and the page from the database, and writes the copy of every table into `data/`. Then it runs the tests and three check programs: `extraction.check`, `page.check` and `fresh_sample.check`. One of the tests runs `fields.check` on the stored fields.
7. It frees the lock and writes the copy once more, so that `data/` matches the database also after a check failed.

A day that is complete costs no request. A run that finds nothing new sends one request to the SEC, for the list of the daily index files, and changes nothing but the logs and their copy.

The workflow then commits what the run wrote and pushes it to `main`. If the page changed, it starts the workflow "Page", which publishes it. It commits only after a run that reached its end. A run that GitHub stopped half way, for example at the limit of 240 minutes, leaves files that nobody checked, and none of them is committed.

If `main` moved while the run worked, the push is refused. The workflow then puts the commit of the run on top of the new `main`, runs the tests once more on the two together, and pushes again. If the tests fail there, it pushes nothing.

## What a run may commit

The program `python -m daily.commit` makes the commit. It allows changes in `data/` and `page/site/`, and in the file `docs/extraction-numbers.md`. Until spec 014 it allowed the data folders of the Collector, the answers, the fields and the daily run instead. If any other file changed, it commits nothing and the run fails. The commit carries the name of GitHub's account for workflows, and its message starts with "run:".

This is the one place where something reaches `main` without a pull request.

## How a run can end

The column `outcome` of the table `daily_runs` holds one of these. A run that ends as "busy" adds no row; it shows only on GitHub.

| Outcome | What happened | What follows |
|---|---|---|
| published | New filings, answers or fields were stored, and every check passed | The page is published |
| nothing new | Nothing to fetch and nothing to ask | Only the logs grow |
| no filing day | Nothing new, and the newest filing day the run knows is more than five days before the day of the run (package 009) | The run on GitHub shows as failed, so that a person looks. The schedule does not rest: the next run works as usual. Without a fault the gap is at most four days, over a weekend with a holiday, and five when the index of a day comes late |
| waiting | A batch had not ended after 120 minutes | Its note is committed. The next run reads its answers and sends no second batch |
| stopped: budget | The month has cost 20 dollars or more (15 until spec 021, 2026-12-17) | No day is collected and no batch is sent until the next month. A batch that an earlier run sent is still read. The run on GitHub shows as failed |
| failed check | The tests or a check program failed on what the run wrote | The tables the run changed, the numbers file and the page are put back as they were. The logs are kept, and the note of every batch the run read. So the next run fetches the filings of such a batch again, reads those answers and pays nothing for them (spec 022). The note of the row and the log on GitHub name up to ten failed tests by file and function, and nothing else the tests wrote (spec 022) |
| broke off | The program met an error it does not handle | The same as after a failed check. The log keeps the kind of error, not its text |
| resting | The run before ended as "failed check" or "broke off", and the schedule started this one | It does nothing. A run started by hand works again |
| busy | Another program held the lock of the database (spec 014) | The run changed nothing and shows as failed on GitHub. The schedule does not rest: the next run works as usual |

When the SEC or the model gives no answer, the run does not fail. The filing or the answer is stored as failed, and the next run asks again. After a refusal by the SEC (status 403 or 429) the run goes to no further day. The next run goes on, at half speed for 24 hours. The run also goes to no further day when the service takes no batch, for example because the key is not valid: the filings of that day are stored as failed, and the run fetches no filings it could not send.

A failed answer is asked for again only if it failed for a reason that can go away by itself (decided by Q on 2026-12-12): the batch was not sent, no result came for the request, the filing could not be fetched, the check for names got no answer, the request was canceled or expired, or the service was busy or had an error of its own. Every other failed answer stays as it is: the model refused, cut its answer off or broke the fixed form, or the service found the request not valid, as for the filing that is too long for the model. Asked again, it would cost the same and end the same. The list is `ASKED_AGAIN` in `extraction/answer.py`. It also holds a reason from before spec 006, "the quote has more than 30 words": such an answer now keeps its label, so asked again it ends otherwise.

After a "failed check" or "broke off" the logs hold runs whose data is gone. The numbers file and the page are built from both, so the tests fail on that state, also on `main`, until a run by hand has passed. That is meant: such a state needs a person.

## The check for names (T11)

Measured on 2026-12-12, once, before the first daily run. The two test sets were committed before the first number, in `extraction/data/name-check-sets.csv`: 30 invented sentences that name a person (set A), and the 68 quotes stored before this package, none of which names one (set B). The instructions of the check are in `extraction/name_check.md`.

| Set | Texts | Held back | Threshold | Met |
|---|---|---|---|---|
| A, each names a person | 30 | 30 | 30 of 30 | yes |
| B, none names a person | 68 | 0 | at most 3 | yes |

So the daily run stores the quotes that pass the check, as the table of T11 in the spec says. The verdict for each text is in `extraction/data/name-check-measurement.csv`, and `docs/name-check-numbers.md` is written from it by `python -m extraction.names_measure report`. The program refuses a second measurement with the same instructions.

What this does not show: the sentences of set A are invented, by Claude, in the style of a filing. A real quote may name a person in a way none of the 30 does.

In the rehearsal the check read its first 16 real quotes and held none back. Claude read the same 16 and found no name of a person in them either: the two differ in 0 of 16. The spec sets no threshold for this number. It says nothing about names the check misses, because none of the 16 holds one.

## The SEC changed its daily index

The first run of the rehearsal, on 2026-12-12 at 20:46 UTC, fetched nothing and ended as "nothing new". The reason was not in the code. The SEC's folder of daily index files held, for every day up to 2026-12-04, the index in several orders, among them `form.YYYYMMDD.idx`, sorted by form. For 2026-12-07 to 12-11 it held only `company.YYYYMMDD.idx`, sorted by company name. The Collector read the file sorted by form, as spec 003 names it, so it took each of the five days for a day without filings.

Q decided on 2026-12-12: the Collector reads the file sorted by company name, for every day. A line of it holds the same fields in another order.

Checked on the four stored days, 2026-12-01 to 12-04, for which the SEC has both files. `python -m collector.check` read the new file of each day, four requests, and found the same 802 filings. Read with the Collector's own code, the form, the CIK and the company name are the same in 802 of 802.

Whether the SEC stays with this, nobody here knows. The folder also holds a new kind of file for three days, `index.YYYYMMDD.json`. No program of this project reads it.

## The rehearsal

The daily run in a cloud session, started by hand on 2026-12-12 at 20:51 UTC, for the seven days 2026-12-05 to 12-11. It ended about 35 minutes later as "published". Its row in `daily/data/runs.csv`: 1,071 filings fetched, 1,070 answered, 1 failed, 16 new rows for the page, 1,077 requests to the SEC, 1.01 dollars.

| Filing day | Filings | yes | borderline | no | Failed | Requests to the SEC | Dollars for the model |
|---|---|---|---|---|---|---|---|
| 2026-12-07 | 217 | 1 | 2 | 214 | 0 | 218 | 0.13 |
| 2026-12-08 | 230 | 1 | 5 | 223 | 1 | 231 | 0.16 |
| 2026-12-09 | 200 | 1 | 1 | 198 | 0 | 201 | 0.47 |
| 2026-12-10 | 218 | 0 | 4 | 214 | 0 | 219 | 0.17 |
| 2026-12-11 | 206 | 1 | 0 | 205 | 0 | 207 | 0.09 |
| All | 1,071 | 4 | 12 | 1,054 | 1 | 1,076 | 1.01 |

2026-12-05 and 12-06 are a Saturday and a Sunday, and the SEC has no index for them. One more request went to the SEC for the listing of the index files, which makes 1,077.

What the rehearsal showed:

- **Each filing was requested once.** The five runs of the answer program sent 0 requests to the SEC: they read what the Collector had fetched. No two requests were less than a second apart, the shortest gap was 1.17 seconds.
- **No batch had to wait for a later run.** Each of the five batches ended within about two minutes.
- **The check for names** was asked for 16 quotes and let all 16 pass, for 0.0014 dollars.
- **One filing has no answer.** The cut of a filing of 2026-12-08 has about 3.0 million characters, which the service counts as 2.9 million tokens. The model reads at most 1 million, so the service refused the request: "prompt is too long". The filing is stored as failed, with the reason, and the page counts it under "Failed". Q decided on 2026-12-12 to let it stand. Whether a filing that long is read in part is a question for the next package.
- **The cost depends on a few long filings.** 2026-12-09 cost 0.47 dollars, three times the other days, because two of its filings have 549,000 and 786,000 tokens, and a prompt above 100,000 tokens has a higher price. At 0.20 dollars per filing day on average, a month of 22 filing days costs about 4.50 dollars, under the budget of 15.
- **The page** now shows 35 rows, 8 "yes" and 27 "borderline", from 9 filing days. The 16 new rows carry "not checked" where the 19 older ones carry Q's label.

The first run of the rehearsal, at 20:46 UTC, found nothing, for the reason the section above tells. Its row is in the log too.

A third run, at 21:32 UTC on the final code, had nothing to do. It sent one request to the SEC, for the listing, fetched nothing, and asked once more for the filing that is too long, which the service refused again at no cost. Since the change of 2026-12-12 a run no longer asks for it, see "How a run can end". The files of the filings and of the answers are the same byte for byte before and after. Besides the logs, one line changed in each of two files that are built from the logs: the count of runs in `docs/extraction-numbers.md`, and the time of the last run on the page.

After the rehearsal, `python -m daily.check`, `extraction.check`, `page.check`, `fresh_sample.check` and `collector.check` ended no line in "FAILED". `collector.check` read the daily index of all nine stored days again: 1,873 filings stored, the same 1,873 in the index.

## The first run on GitHub

Criterion 15 asks for a run on GitHub, started by hand after the merge. Q clicked "Run workflow" on 2026-12-12 at 22:23 UTC. The cloud session could not start it: GitHub answered its request with 403, "Resource not accessible by integration". The session's access to GitHub reads runs and starts none.

| What criterion 15 asks | What happened |
|---|---|
| The run ends without a failure | Run 49034039702 of "Daily run" ended as "success" after 42 seconds. Every step passed. Its log says "the tests: ok", "extraction.check: ok", "page.check: ok", "fresh_sample.check: ok" |
| Its commit carries a no-reply address | Commit `dbaedb5` on `main`: author and committer are GitHub's account for workflows, both with a no-reply address |
| It changes only the files of criterion 10 | Three files, four lines added, all logs: one row in `daily/data/runs.csv`, two in `collector/data/runs.csv`, one in `collector/data/requests-2026-12.csv` |
| After it, the page on the web is the committed file | `cmp` of the page on the web and `page/site/index.html` on `main` printed nothing, before the run and after it |

The run found nothing new, as the rehearsal had stored every day up to 2026-12-11: outcome "nothing new", 0 filings fetched, 0 answered, 1 request to the SEC, 0 dollars. The SEC answered that request with 200, so the secret `SEC_USER_AGENT` is in place.

The public log of the run holds no e-mail address and no key. Where a secret stands, GitHub printed "***": for `ANTHROPIC_API_KEY`, for `SEC_USER_AGENT` and for the token of the workflow. So a secret is stored under each of the two names.

What this run did not show:

- **Whether the key for the model on GitHub works.** The run asked the model nothing, so the secret `ANTHROPIC_API_KEY` was not used. The first run that finds a new filing day uses it. That is the run of 2026-12-15, for the filings of Monday 2026-12-14. With a key that is not valid, the batch is not sent: each filing of the day is stored as failed with that reason, the run goes to no further day, and the next run asks again. Such a run does not fail on GitHub. Its row in the table `daily_runs` shows it, in the column `failed` and in the note.
- **Whether the start of "Page" works.** The page did not change, so the run did not start "Page". The same run of 2026-12-15 shows it.

## GitHub's schedule (T12)

Measured on 2026-12-20 over the seven days after the merge, 2026-12-13 to 12-19, from GitHub's list of the runs of "Daily run" with the event "schedule". The start times in `.github/workflows/daily.yml` are 07:23 and 13:23 UTC, and did not change in the week.

**Result: 6 of 7 days.** On 2026-12-13 the first run that the schedule started began at 22:55 UTC, after 17:00. On each of the six other days a run started by the schedule began before 17:00 UTC. Under spec 008 this is "6 or fewer": a small package builds the timer outside GitHub, with Supabase, as Q chose on 2026-12-06.

| Day | First run started by the schedule (UTC) | Started before 17:00 |
|---|---|---|
| 2026-12-13 | 22:55 | no |
| 2026-12-14 | 04:28 | yes |
| 2026-12-15 | 03:46 | yes |
| 2026-12-16 | 02:58 | yes |
| 2026-12-17 | 14:27 | yes |
| 2026-12-18 | 13:58 | yes |
| 2026-12-19 | 13:21 | yes |

The schedule started 14 runs in the seven days, for 14 start times. GitHub does not say which start time a run belongs to, so the table below gives for each run the latest start time before it, and how long after it the run began. On the first days the runs came up to 17 hours late, and the runs of 2026-12-14 to 12-16 began in the night, before the first start time of their day. From 2026-12-17 every run began within six hours of a start time.

| Run started (UTC) | Latest start time before it | Later by |
|---|---|---|
| 12-13 22:55 | 12-13 13:23 | 9 h 32 min |
| 12-14 04:28 | 12-13 13:23 | 15 h 05 min |
| 12-15 03:46 | 12-14 13:23 | 14 h 23 min |
| 12-15 10:54 | 12-15 07:23 | 3 h 31 min |
| 12-16 02:58 | 12-15 13:23 | 13 h 35 min |
| 12-16 06:39 | 12-15 13:23 | 17 h 16 min |
| 12-16 18:04 | 12-16 13:23 | 4 h 41 min |
| 12-16 21:51 | 12-16 13:23 | 8 h 28 min |
| 12-17 14:27 | 12-17 13:23 | 1 h 04 min |
| 12-17 18:30 | 12-17 13:23 | 5 h 07 min |
| 12-18 13:58 | 12-18 13:23 | 0 h 35 min |
| 12-18 18:13 | 12-18 13:23 | 4 h 50 min |
| 12-19 13:21 | 12-19 07:23 | 5 h 58 min |
| 12-19 17:43 | 12-19 13:23 | 4 h 20 min |

13 of the 14 runs ended without a failure. The run of 2026-12-16 at 06:39 failed in its first step, because the database did not answer in time (error 522 of the service in front of it). That is no fault of the schedule: the next run, at 18:04, read the filings of 2026-12-15. Besides, Q or a session started three runs by hand, on 2026-12-13 at 20:09 and 20:16, and on 2026-12-17 at 15:00. They do not count for T12.

No filing day was lost: each run looks back seven days, so a late start delays the page and costs no data. The runs that published the filing days 2026-12-14 to 12-18 began between 4 and 18 hours after the end of their day. Part of that is the SEC: the run of 2026-12-16 at 02:58 found no index yet for 2026-12-15.

## A run that could not read its own batch (2026-12-23)

The run of 2026-12-22 failed its tests and was put back. The run by hand of 12-23 at 16:49 UTC ended as "broke off: StoreError": it read the batch that was still noted, and the database refused the answers, because their filings had been put back. No request had gone to the SEC and no dollar to the model. Since spec 022 the run fetches the filings of a waiting batch before it reads it. A batch waits while one of its filings is not fetched.

## The failed test of 2026-12-22, replayed (2026-12-26)

The run of 2026-12-22 did not keep the name of its failed test. On 2026-12-26 it was replayed in throwaway copies of the repository, with nine invented rows that have the same number of quotes and names as the real log of the checks for names. `page.check` passed in the real run, so only a test that asks for more than it can be the one.

- **Found and fixed.** `tests/test_story_data.py::test_every_company_with_money_and_a_seat_is_on_the_map` failed in 2 of 28 replays, in both because of a deal of a few dollars. The list of the page holds billions with six digits, so an amount of 500 dollars or less is 0 there. The test added up that list and expected the company not to be on the map, while the page, rightly, showed it. The test now takes the exact dollars from the tables. The page and the data were right and did not change.
- **The run by hand of 2026-12-26** (`daily-20261226T141542Z`) read 1,003 filings, found 21 new rows and failed one test, named in its note: `tests/test_seats.py::test_the_seats_of_the_repository_break_no_rule_and_hold_no_street`. The test finds a digit in the city of a seat, which would be a piece of a street. The run stores the city as the SEC writes it, and a company can write a postcode or a street there. The rows were put back, so the company is not known; of 240 invented answers of the SEC, only those with a digit in the city break the test.
- **Fixed.** The run leaves such a city empty (`deals/seats.py`). The test is unchanged.
- **The cause of 12-22** is the same. The run of 2026-12-27 stored one seat of the SEC without a city, that of Pasqal Holding SA (`cik-2119292`, France), and the run of 12-22 had asked the SEC for the same company. The only assumption is that its address at the SEC did not change in between.

## The old budget in a check (2026-12-26)

The second run by hand of 2026-12-26 (`daily-20261226T223905Z`) stored the seats and failed another test: `tests/test_fields_check.py::test_no_line_of_the_check_fails_on_the_committed_files`. Its line "13 the budget of the daily run" compared all of December, 16.59 dollars, with 15 dollars. The budget has been 20 since spec 021, which left the 15 in `fields/check.py` on purpose, as the check of the closed package 009. But the check counted the whole running month, so it had to fail once December passed 15 dollars. It now counts the runs up to 2026-12-13, the day package 009 was done. `daily.run` still holds the month to 20 dollars.

A batch that is read again after a run was put back is written into `answer_runs` with its cost a second time, although it is paid once. So the 16.59 dollars held 1.25 dollars that were not spent. Since spec 023 the budget leaves such a repeat out (`paid_runs` in `extraction/files.py`), and the log keeps it: December counted 18.20 dollars after the run of 2026-12-27 and counts 16.07 now. The column `cost` of `daily_runs` still holds the cost of the answers a run read again; no budget reads it.

The run by hand of 2026-12-27 (`daily-20261227T000142Z`) passed every test and check and ended as "published": 1,003 filings of 2026-12-21 to 12-23, 21 new rows, 20 new deals. The schedule works again.

## What differs from the spec

- **Where the key of the cloud session is entered.** The spec says: in a form that the Claude app shows. That form stores no key for Anthropic's hosts. The key is a variable named `MONEY_MAP_API_KEY` in the settings of the cloud environment, as in package 004.
- **The source of a day's list.** Spec 003 names the daily index sorted by form. The Collector now reads the one sorted by company name, see "The SEC changed its daily index". Step 1 of the test instructions of spec 003 works with `company.<day>.idx` in place of `form.<day>.idx`.
- **Criterion 14 asks for an answer to every filing of the rehearsal.** 1,070 of 1,071 have one. The one that is too long for the model is stored as failed with its reason, and `python -m daily.check` counts such a filing and says how many there are (decided by Q on 2026-12-12).
- **A run with nothing new can change more than the logs.** Criterion 3 says it changes nothing but the logs, and sends nothing to the model. That holds while no answer is stored as failed for a reason that can go away by itself: the first run on GitHub changed three log files and nothing else. An answer that failed for such a reason is asked for again. Then the answer program writes a row into its run log, and the numbers file and the page, which are built from that log, change one line each: the count of runs, and the time of the last run. The third run of the rehearsal did that. An answer that failed for good, like the one of the filing that is too long for the model, is not asked for again (decided by Q on 2026-12-12).
- **At the budget a batch is still read.** Criterion 8 says that at 15 dollars the run sends nothing to the model. A batch that an earlier run sent is read all the same, and the check for names is asked for each of its quotes, a fraction of a cent. The batch is paid for, and without the check no quote of it can be stored (decided by Q on 2026-12-12). No new batch is sent.
- **What a failed run keeps.** The spec says: only its logs. The run also keeps the note of each batch it read, a small file with the number of the batch and its filings. Without it the next run would send the same filings to the model and pay again.
- **A run that breaks off.** The spec lets the schedule rest after a failed test or check program. The program does the same after an error it does not handle. Otherwise such a run would fetch the same filings and pay the model again twice a day.
- **The Collector's check program** is not among the checks of a run. It asks the SEC for the daily index of every stored day, one request per day, and the number of days grows.
- **The limit of 120 minutes** counts for all batches of a run together, not for each. So a run ends well before GitHub's limit of six hours.

## Not measured

- **When the SEC puts the daily index online.** The spec assumes about 03:00 UTC. The log of the Collector will show at which of the two starts a day was first found.
- **A weekday without a daily index.** The Collector logs such a day as "no filing day, or not out yet", and a run that finds only such days ends as "nothing new". That is right for a holiday and wrong when the SEC changes a file name, as it did on 2026-12-07. Since package 009 a run that finds nothing new while the newest filing day it knows is more than five days old ends as "no filing day" and shows as failed on GitHub. A gap of a day or two still warns no one: only the log of the Collector and the last day on the page show it.
- **Whether GitHub starts the runs on time after the first week.** T12 measured the first seven days: 6 of 7 (see "GitHub's schedule (T12)").
- **Whether the logs of a failed run reach `main`.** The workflow commits after a failed run only if the run wrote that it reached its end. GitHub's runner reads that line also after a step that failed. The first failed run on GitHub shows it.
- **Whether the start of "Page" works.** GitHub's documentation says that a workflow may start another one through `workflow_dispatch` with its own token. The first run on GitHub that changes the page shows it. The first run on GitHub did not change the page.
- **Whether the key for the model on GitHub works.** See "The first run on GitHub".
- **Whether GitHub switches the schedule off.** GitHub does that in a public repository after 60 days without activity. Each run commits at least a row of its log. Whether that counts as activity is not checked.
- **Whether the list of reasons that are asked again is complete.** It holds the reasons the code knows. If the service fails in a new way that goes away by itself, its filings stay failed until someone adds the reason to `ASKED_AGAIN`. `python -m daily.check` counts the failed answers.
- **Filings the SEC adds to a day later.** A day counts as complete once every filing of its index is fetched.
- **A day that falls out of the seven days unfinished.** That happens if the runs rest, or the budget stops them, for longer than seven days. A batch that was sent is still read. But a day that was never fetched, or a filing for which no batch was sent, is left behind, until someone runs the Collector and the answer program for that day by hand.
- **A merge into `main` while a run works.** Q merges a pull request only while no daily run is active (decided on 2026-12-12, see "Git" in `CLAUDE.md`), so this should not happen. If it does, the commit of the run goes on top of the new `main`, and the tests run again. The three check programs do not. If both changed the same file, for example a log or the page, or if the tests fail, nothing is pushed, and the next run does the work again: it fetches the filings again and pays the model again for batches that were already read.
- **What a second reading of a batch costs.** After a failed check the next run reads the batch again. The batch itself costs nothing then. The check for names is asked again for each quote, a fraction of a cent per run. And the cost of the batch is logged a second time, so the sum the budget is compared with can be higher than what was paid, never lower.
- **A line of the daily index where name and form touch.** The Collector and its check program both take the form as the word before the CIK. In the 18,739 lines of the four stored days, the company name has at most 60 characters and two spaces stand before the form. If the SEC ever wrote a name up to the form without a space, that filing would be missed, and the check program would not see it either.
