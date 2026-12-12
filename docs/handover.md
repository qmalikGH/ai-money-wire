# Handover: package 008, "Schedule"

State on 2026-12-12. This file holds what the next session needs to finish the package. Delete it when the package is done.

## What is done

On the branch `claude/funny-planck-lah1q7`, pushed, with green checks:

- The spec `specs/008-schedule.md`, approved by Q on 2026-12-12 with one "yes", all decisions as recommended.
- The check for names: `extraction/names.py`, its instructions `extraction/name_check.md`, the two test sets in `extraction/data/name-check-sets.csv`, and the program of the measurement, `extraction/names_measure.py`.
- The answer program reads the cut the Collector fetched, and notes a batch in `extraction/data/`.
- The numbers file, the page and the check programs cover every collected day.
- The daily run `daily/run.py`, the program that commits for the workflow, `daily/commit.py`, the workflow `.github/workflows/daily.yml`, and the check of the package, `daily/check.py`.
- `docs/schedule.md` in a first version. Its parts on T11, the rehearsal and T12 say "not yet".

## What is open, in this order

1. **The key.** `env | grep -c MONEY_MAP_API_KEY` must print 1. Q enters the key as a variable of that name in the settings of the cloud environment "ai-money-map". A session that was running before does not see it. The form of the Claude app (`request_credential`) refuses keys for Anthropic's hosts.
2. **T11.** `ANTHROPIC_API_KEY="$MONEY_MAP_API_KEY" .venv/bin/python -m extraction.names_measure ask`, then `.venv/bin/python -m extraction.names_measure report`. The table of T11 in the spec says what each result means. If a sentence of set A is missed, stop and tell Q: the schedule is then not switched on. The program refuses a second measurement with the same instructions.
3. **The rehearsal.** `ANTHROPIC_API_KEY="$MONEY_MAP_API_KEY" .venv/bin/python -m daily.run hand`. It handles the last seven days that are over. Up to 2026-12-14 these hold 2026-12-07. From 2026-12-15 on, the days that fell out are collected and answered by hand, right after each other, so the answer program finds the Collector's cache: `python -m collector.collect DAY`, then `python -m extraction.answer haiku DAY`. About 1,000 filings, about 20 minutes of fetching, about one dollar.
4. Read every new quote of the rehearsal and count where the check for names and Claude differ. The number goes into `docs/schedule.md`.
5. Set `REHEARSAL_UNTIL` in `daily/check.py` to the day the rehearsal ran. Then `python -m daily.check`, `extraction.check`, `page.check`, `fresh_sample.check` and once `collector.check`, which sends one request per stored day.
6. Complete `docs/schedule.md` and "Where we stand" in `docs/roadmap.md`. Delete `collector/cache` and `extraction/cache`, and this file.
7. The summary for Q, with the order in which to read the files. Q stores the secrets `ANTHROPIC_API_KEY` (a second key) and `SEC_USER_AGENT` in `ai-money-wire`, sets the limit of 20 dollars in Anthropic's console if it offers one, and revokes the key of package 004. A pull request only when Q asks for it.
8. After the merge: start the first run with `gh api -X POST repos/qmalikGH/ai-money-wire/actions/workflows/daily.yml/dispatches -f ref=main`, or Q clicks "Run workflow". Check criterion 15. Seven days later, write T12 into `docs/schedule.md`.

## What is not obvious in the code

- The daily run writes its row into `daily/data/runs.csv` before it rebuilds the page, because the page reads that log: its sentence on who starts the runs changes with the first run of the schedule that passed its checks. If a check fails afterwards, the row is written again with the outcome "failed check".
- After a failed check the logs stay and the data goes back. The numbers file and the page then no longer match the logs, and the tests fail on that state until a run by hand has rebuilt them. That is meant: it is a state that needs a session.
- After a failed check the note of each batch the run read is put back too, so the next run reads the batch again and does not pay again. The answer program hands these notes to the daily run in the argument `read_notes`.
- The run writes `finished=yes` into the file GitHub names in `GITHUB_OUTPUT`. The workflow commits only if that line is there.
- The Collector reads `company.YYYYMMDD.idx`, not `form.YYYYMMDD.idx`: the SEC stopped the second one after 2026-12-04. Q decided that on 2026-12-12. `docs/schedule.md` has the story.
- The workflow has not run on GitHub yet. Three things only the first run can show are listed in `docs/schedule.md` under "Not measured".
