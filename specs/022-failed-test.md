# 022 Name the test that failed, and find out why

Status: approved by Q on 2026-12-23, extended by Q the same day ("Erweitern und beheben"): items 8 and 9, criteria 6 and 7. Done on 2026-12-27, with items 10 and 11 added on 2026-12-26

## Goal

A daily run that fails its tests says which tests failed, and the cause of the failed run of 2026-12-22 is found and written down.

## Context

The run `daily-20261222T150508Z` read 346 filings of 2026-12-15 to 12-21, found 9 new rows for the page and ended as "failed check": "failed: the tests". The data went back to where it was, as `docs/schedule.md` says it should. The two runs after it, on 12-22 at 19:57 UTC and on 12-23 at 14:57 UTC, rested. Each of the three shows as failed on GitHub.

Which test failed is nowhere. The run does not print what the tests wrote, because the log of a run is public and the output could hold a piece of a filing. A cloud session cannot repeat the failure: the new rows are gone, and it has no key for the model. The last state that passed (commit `6e883e4`) still passes all 1,006 tests on 2026-12-23, so the date alone is not the cause. The cause lies in what the run of 12-22 wrote, or in its environment.

A file name and a function name of a test are text of our own code, already public. So they can be printed where the output of the test cannot.

`main` also fails its tests now: the logs of the failed run are committed, and the numbers file and the pages are those from before it. `docs/schedule.md` says this is meant, until a run by hand has passed. A pull request from that state would show failed checks.

## In scope

1. `daily/run.py`: when the tests fail, the run takes from their output the names of the failed tests and nothing else, in the form `tests/<file>.py::<function>`, without the values in square brackets and without the message. At most 10 names.
2. The names are printed in the log of the run and stand in the note of its row in `daily_runs`: "failed: the tests (tests/test_page.py::test_x)". So the copy in `data/` keeps them, and a later session reads them without GitHub's log, which GitHub deletes after some months.
3. Tests for 1 and 2, among them one that shows that the message of a failed test reaches neither the log nor the note.
4. The numbers file and the pages on this branch are rebuilt from the copy in `data/`, so the checks of the pull request can pass.
5. After the merge Q starts "Daily run" by hand, at the latest on 2026-12-28.
6. The result is written into `docs/schedule.md`, section "Results": the failed test and its cause, or that the run by hand passed and the cause is not known.
7. If the run by hand fails and the cause is a mistake in a test or in the code that builds or checks the page, it is fixed in this package, with a test that fails without the fix, and Q starts a second run.

Added after the run by hand of 2026-12-23 (`daily-20261223T164946Z`), which ended as "broke off: StoreError" before any test ran. The run of 12-22 had been put back: its filings left the database, the note of its paid batch for 12-21 stayed. The next run read that batch first, and the database refused the answers, because no filing stood behind them (the foreign key `answers_accession_fkey`, seen in the database's log). Every run would end this way. No test saw it, because the folder of tables that stands in for the database does not keep that rule.

8. `daily/run.py`: before it reads a waiting batch, the run collects the batch's day if a filing of the batch is not stored as fetched. While one is not, the batch stays noted and is not read.
9. In the tests the stand-in for the database refuses an answer or fields without their filing, as the database does, and two tests show item 8: they fail without it.

Added after the run by hand of 2026-12-26, when Q asked for the complete fix ("fixe es komplett"). It changes what is stored, which "Out of scope" leaves to a spec of its own; Claude put it here and told Q so.

10. `deals/seats.py`: a city of the SEC with a digit in it is not stored. The field stays empty, and the test that found it is unchanged.
11. `fields/check.py`: the check of the budget of package 009 counts the runs up to 2026-12-13, the day that package was done, and no longer all of December. Added after the second run by hand of 2026-12-26.

## Out of scope

- A fix that changes stored data, a rule of what counts as an AI deal or as one deal, a number shown on the page, or a sentence of the page. Claude then shows Q the cause and the choices, and the fix gets its own spec.
- Switching off, skipping or loosening a test to get a run through.
- The output of the check programs (`extraction.check`, `page.check`, `fresh_sample.check`): their lines hold details of the data. Their names are printed already.
- Printing or storing the message or the traceback of a failed test.
- Keeping the data of a failed run for later study. After a failed check it still goes back.
- The tests the workflow repeats when `main` moved during a run: their output stays unprinted.

## Acceptance criteria

1. When a test fails in a run, the log and the note of the run hold its file and function name.
2. Neither holds the message, a value in square brackets or any other text the tests wrote.
3. `.venv/bin/pytest` and the linter pass on the branch.
4. The run started by hand has ended, and `docs/schedule.md` says how, with the failed test and its cause or with "cause not known".
5. If item 7 applied: the next run ends without "failed check".
6. After a run that was put back, the next run reads the batch again, stores its answers and sends no second batch.
7. While a filing of a waiting batch cannot be fetched, the run ends as "waiting", the note stays and no answer of that batch is stored.

## How to check

1. and 2. `.venv/bin/pytest tests/test_daily.py`: all pass. The new tests give the program the output of a failed test with a message and a value in brackets, and expect the name alone.
3. `.venv/bin/pytest` and `.venv/bin/ruff check . && .venv/bin/ruff format --check .`, and the checks on the pull request are green.
4. Read the section in `docs/schedule.md`, and compare it with the row of the run in `data/daily_runs.csv`.
5. The tab "Actions", workflow "Daily run": the run is green.
6. and 7. `.venv/bin/pytest tests/test_daily.py`: `test_a_batch_is_read_after_the_run_that_stored_its_filings_failed` and `test_a_batch_waits_while_one_of_its_filings_cannot_be_fetched` pass.

## Decisions needed

| Decision | Recommended | Note |
|---|---|---|
| Where the names go | The log and the note in `daily_runs` | The alternative is the log alone: then GitHub holds the only record |
| What is printed of a failed test | File and function name alone | The alternative adds the line of the failed assertion. It would often show the cause at once, but it can hold text of a filing, and the log is public |
| A fix in the same package | Yes, within the limits of item 7 and "Out of scope" | A measurement and the work on its result are normally two packages (`CLAUDE.md`, "How we work", 3). Here the cause is a fault to repair before 12-28, not a measurement against a threshold. The alternative is a second spec and a second merge |
| Rebuilding the pages on the branch | Yes | The published page then names the failed run of 12-22 as its last run, until the run by hand. The alternative is a pull request with failed checks |
| When to start the run by hand | Right after the merge | It costs about 0.30 dollars for the fields of the 9 rows, asked a second time, and small checks for names. The labels are read again from their batch and cost nothing |

## Open questions

None.

What can happen: the run by hand passes. The fields come from the model, and a second answer can differ from the first. Then the cause stays unknown, and a run that fails the same way later names its test.

## New concepts

- **Test name**: the file and the function of a test, such as `tests/test_page.py::test_the_committed_page_passes_every_check`. It says what was checked, not what was found.
