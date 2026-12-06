# Handover

The state of unfinished work, for the next session. Read it after `CLAUDE.md` and before the spec it names. It changes when a session ends with work left over, and it is deleted when that work is merged.

State on 2026-12-06, 18:50 UTC, after the trial.

## Where things stand

- **Packages 001 to 003** are done and on `main` (pull requests 7, 10 and 11).
- **Package 004, Extraction of one field:** `specs/004-extraction.md` is approved. Every decision is in its "Decided by Q" lines, the last one about the key. The programs and their tests are built in `extraction/` and `tests/test_extraction.py`. No model has answered yet.
- **Branch:** `claude/affectionate-curie-bg054z`. Not yet on `main`. A new cloud session gets another branch name: Q names this one, and the session works on it.
- **The key:** the settings of the cloud environment "ai-money-map" hold it as `MONEY_MAP_API_KEY`, with a small amount for testing (the last "Decided by Q" line under "The service, the key and the data sent" in the spec). A variable named `ANTHROPIC_API_KEY` never reached a session. A new session receives `MONEY_MAP_API_KEY`; a test session at 18:43 UTC confirmed it. A session that only resumed after the change does not. Check it without printing it: `test -n "$MONEY_MAP_API_KEY" && echo set`. The programs read `ANTHROPIC_API_KEY`, so every run of `extraction.answer` in a cloud session starts with `ANTHROPIC_API_KEY="$MONEY_MAP_API_KEY"`, as in the commands below. The address `api.anthropic.com` is reachable without a change to the network.
- **The trial is done** (run `answer-20261206T184622Z` in `extraction/data/runs.csv`): Claude Haiku 5.5 answered all 5 filings, none failed. All 5 are "no", and Claude read the AI passages of the three with an AI word: risk lists, the company's own use of AI, and "computes" in a pension note, so "no" is right. Each answer took 18 tokens out: the model did not think. 272,572 tokens in, because one filing has 192,068. Cost 0.05 dollars. The batch was answered in about two minutes. The answers are in `extraction/cache/answers-trial.csv`, which git ignores. No measurement answer exists yet.
- **The instructions** in `extraction/instructions.md` are unchanged after the trial: it gave no reason for a change. They stay as they are from the first answer of the measurement set on.

## Next

The plan Q approved on 2026-12-06. Commit and push after each step with data.

1. **Trial (done, see above):** `ANTHROPIC_API_KEY="$MONEY_MAP_API_KEY" .venv/bin/python -m extraction.answer haiku trial`. 5 filings of 2026-12-01. Its answers stay in `extraction/cache`, its run in `extraction/data/runs.csv`. Read the answers and the tokens out. If the tokens point to a cost of the package above 60 dollars, stop and ask Q. If the instructions need a change, make it now, then commit them before the measurement (criteria 1 and 2 compare the commit times).
2. **Measurement:** `ANTHROPIC_API_KEY="$MONEY_MAP_API_KEY" .venv/bin/python -m extraction.answer haiku measurement-set`, 332 filings. Then read every quote of a "yes" and a "borderline". A quote that names a person: `.venv/bin/python -m extraction.withhold measurement-set <accession> haiku`. Commit. Run the same command again for failed answers.
3. **Choice:** `.venv/bin/python -m extraction.report`, then read "The choice of the model" in `docs/extraction-numbers.md`. If Haiku passes T6, T7 and T8 at 25 dollars a month or less, it answers December. If it does not pass, the second round: Sonnet and Opus, each the trial first, the instructions unchanged. If only models above 25 dollars pass, Q decides.
4. **December:** the chosen model, one run per day: `2026-12-01` to `2026-12-04`, 802 filings, each command started as in step 1. Read the quotes as in step 2, with the day in place of `measurement-set`.
5. **Close:** run the report, write `docs/extraction.md` (the answers in words, the method, what was not measured), run `.venv/bin/python -m extraction.check` until every line ends in `ok`, run the report again (no change). Update "Where we stand" in `docs/roadmap.md` and the Stack line in `CLAUDE.md` with the chosen model. Delete `extraction/cache` and this file. Remind Q to revoke the key of the cloud environment. Give Q the summary with the order in which to read the files.

## What helps

- **How Q wants messages:** German, "du", a few short sentences, at most one decision per message. Quote the passage and name the file and its heading; never line numbers. No talk about working rules. Say clearly when nothing is needed from him.
- **Waiting for a batch:** a run waits until its batch has ended, mostly within an hour, up to 24 hours. Start it in the background with a long timeout. If the run stops, the batch is kept in `extraction/cache/pending-<model>-<filings>.json`, and the next run of the same command picks it up without paying again.
- **The SEC:** a new session starts without the caches, so each run fetches the cuts again, at most one request per second. About 1,140 requests for the whole package, at most 1,500 in one run. `SEC_USER_AGENT` is set in the cloud environment. Never print it, and never print the key.
- **Cost:** the run log has the cost of each run at Batch prices, the trial included. The numbers file adds them up against the budget of 60 dollars.
- **Criterion 6:** the check scans every file of the repository for e-mail addresses, telephone numbers and keys. It lets pass the addresses at `example.com` and the numbers 555-0100 to 555-0199, which are reserved for examples and used by the tests and `.env.example`. Say so in the summary to Q.
- **Git:** `gh api` works for GitHub's REST interface; `gh pr` and GraphQL are refused. Check every new commit for a personal e-mail address before pushing, and never print the address.
