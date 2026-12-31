# 023 Count a batch once in the budget

Status: done, on `main` since 2026-12-31 (pull request 25); approved by Q on 2026-12-27, with both decisions as recommended

## Goal

The monthly budget of the model counts what was paid. A batch whose answers are read a second time, after a run was put back, no longer counts a second time.

## Context

When a run fails a check, its data goes back and the note of each batch it read stays, so that the next run reads the same answers again without paying (spec 008, `docs/schedule.md`). But the answer program writes a row into `answer_runs` with the full cost each time it reads a batch, and the budget adds up these rows.

Between 2026-12-22 and 12-27 three runs were put back. The batches of 2026-12-21, 12-22 and 12-23 were paid for once, 0.89 dollars together, and stand in the log ten times. The seven repeats add 2.14 dollars. So December counts 18.20 of its 20 dollars, and 16.07 were spent.

The last three filing days cost about 0.54 dollars each. With 1.80 dollars left, the budget may just last for the days the runs of December still have to read; a day of 0.91 dollars, as on 2026-12-16, would end it early. Without the repeats 3.93 dollars are left.

## In scope

1. `extraction/files.py`: `spent_in_month` leaves out a row of `answer_runs` that read a batch again. Such a row has a note that starts with "picked up batch", and an earlier row has the same model, the same filings and the same tokens in and out.
2. A batch that is picked up for the first time, because the run that sent it did not wait for its end, still counts: no earlier row has its tokens.
3. The table "Cost per month" in `docs/extraction-numbers.md` uses the same rule and says so in its text. The file is built again.
4. Tests for 1 to 3.
5. The paragraph on the batch counted twice in `docs/schedule.md` and the section "Where we stand" in `docs/roadmap.md` are brought up to date.

## Out of scope

- Changing a row of a log. The logs are only added to; the repeats stay in them and are left out when the month is added up.
- The amount of the budget: it stays at 20 dollars (spec 021).
- The fields of the rows. After a run was put back they are asked again and paid again, so they rightly count each time.
- The column `cost` in `daily_runs`: for a run that read a batch again it still holds the cost of its answers. No budget reads it.
- That GitHub shows "stopped: budget" as failed.

## Acceptance criteria

1. A batch that is read, put back and read again counts once in the month.
2. A batch that is sent in one run and read for the first time in the next counts in full.
3. A batch first read in one month and read again in the next counts in the first month only.
4. On the copy in `data/` as of the run `daily-20261227T000142Z`, December counts 16.07 dollars instead of 18.20.
5. `docs/extraction-numbers.md` names the same dollars for the answers and their checks as `spent_in_month`.
6. The tests and the linter pass.

## How to check

- 1 to 3: `.venv/bin/pytest tests/test_extraction.py tests/test_daily.py`
- 4: the summary of the change shows the number before and after, with the command that prints it. A later run adds to both numbers.
- 5 and 6: `.venv/bin/pytest` and `.venv/bin/ruff check . && .venv/bin/ruff format --check .`

## Decisions needed

| Decision | Recommended | Note |
|---|---|---|
| Where a repeat is left out | When the month is added up | It also corrects December, and no log changes. The alternative is to write such a row with a cost of 0 from now on: simpler, but December keeps its 2.14 dollars too many |
| How a repeat is recognised | Note "picked up batch", and an earlier row with the same model, filings and tokens | The rows written when a batch is sent do not name the batch, so its number alone cannot tell. Two different batches of one day with exactly the same tokens in and out are practically impossible |

Neither goes against a plan Q stated earlier.

## Open questions

None.
