# Handover

The state of unfinished work, for the next session. Read it after `CLAUDE.md` and before the spec it names. It changes when a session ends with work left over, and it is deleted when that work is merged.

State on 2026-12-06, 16:00 UTC.

## Where things stand

- **Packages 001 and 002** are done and on `main` (pull requests 7 and 10). Results in `docs/source-check.md` and `docs/labelled-set.md`.
- **Package 003, Collector:** `specs/003-collector.md` is a draft. Q has not decided it yet. Nothing is built.
- **Branch:** `claude/festive-turing-qdvh2x`, started again from `main` after pull request 10. It holds the draft of spec 003, this handover, and small updates of `CLAUDE.md` (the folder `labelled_set/` under "Layout"), `docs/roadmap.md` ("Where we stand") and spec 002 (status "done"). Not yet on `main`.

## Next

1. Q decides the four parts of spec 003 under "Decisions needed". Show him one decision at a time if he asks, with the recommendation.
2. Write his decisions into the spec as "Decided by Q" lines and set the status to "approved". If he chooses Supabase or a GitHub Actions workflow, ask before adding the dependency or the key, as `CLAUDE.md` says.
3. Then build: plan first (files, approach, check), wait for his okay, then `collector/` with tests, runs for the test days, the check program, and a pull request when Q asks.

## What helps

- **How Q wants messages:** German, "du", a few short sentences, at most one decision per message. Quote the passage and name the file and its heading; never line numbers. No talk about working rules. Say clearly when nothing is needed from him.
- **Reuse:** `labelled_set/source.py` lists a day from the daily index (`source_rows`). `labelled_set/fetch.py` has `cut()`. `source_check/filings.py` has `documents()` and `readable_text()`. `labelled_set/files.py` shows how a package gets its own request log and cache from `SecClient`.
- **SEC:** cloud sessions may reach `www.sec.gov`, `data.sec.gov` and `efts.sec.gov`. `SEC_USER_AGENT` is set in the cloud environment. Never print it. The daily index of a day is read after the day is over.
- **Size:** one request per filing. The complete submission files of 337 filings took 1.1 GB in the cache, so keep only the plain text of the cut, and delete the cache at the end of the package.
- **Labelling decisions of 002:** Q decided not to label his 30 filings. `CLAUDE.md` no longer asks for labels checked by a person: Q checked the rule on his 15 labels of package 001.
- **Git:** `gh api` works for GitHub's REST interface; `gh pr` and GraphQL are refused. Check every new commit for a personal e-mail address before pushing, and never print the address.
