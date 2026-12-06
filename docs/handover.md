# Handover

The state of unfinished work, for the next session. Read it after `CLAUDE.md` and before the spec it names. It changes when a session ends with work left over, and it is deleted when that work is merged.

State on 2026-12-06, 14:35 UTC.

## Where things stand

- **Package 001** is done and on `main` (pull request 7, merged on 2026-12-06).
- **Package 002** (`specs/002-rule-source-labelled-set.md`) is approved: Q chose the recommended option everywhere on 2026-12-06. The spec is the version a review session corrected: with part P and with T5 as 16 or more of 20. The spec, its approval and this handover reached `main` before the work started.
- **Done:** step 1 below, `docs/ai-deal-rule.md`, on the branch of the package. No label exists yet, so the rule is older than every label (criterion 2). Step 2, `docs/roadmap.md`, except its status line: Q reads the changed roadmap, and his okay is the approval. Only then the status line says "approved", with that date. Step 3: 6,256 filings in the source, 337 in the labelled set, Q's 30 in `labelled_set/data/q_list.csv`. The fetch of step 5 is done too: all 337 filings are in `labelled_set/cache`, which a new session does not have (`python -m labelled_set.fetch` fetches them again). Next: Claude labels.
- **Branch of package 002:** `claude/festive-turing-qdvh2x`. All work of the package goes there, and reaches `main` through one pull request at the end.
- **Open question 1 of the spec:** when Q labels his 30 filings, about one hour. Ask him once his list exists.

## Order of the work

As the spec sets it:

1. `docs/ai-deal-rule.md`: the rule of spec 001, with the three parts as Q decided them, and the cases of package 001 as examples. Commit it before any label (criterion 2).
2. `docs/roadmap.md`: source A and the reasons for it (the section "Why item 1.01 comes first" is replaced), the open decisions that remain, the status line "approved" (criterion 3).
3. `labelled_set/`: count the source of November 2026 from the daily index (criterion 4). Draw part R (200 filings, seed 20261206), take part K (the 31 filings of type 8-K with outcome 1 or 2 in `source_check/data/coverage.csv`) and part P (the 111 filings of `source_check/data/labelling_set.csv`). Draw Q's 30: 10 from K, 10 from R with an AI word, 10 from R without, none labelled in package 001.
4. Give Q his list as soon as it is drawn: accession number and link only, no part, no label. He can label while Claude labels. His file is committed only after Claude's labels.
5. Fetch the cut (main document and exhibits 99) of about 340 filings into `labelled_set/cache`. Claude labels from that cut, commits the labels, and runs the quote check.
6. Report and check programs, `docs/labelled-set.md`, `docs/labelled-set-numbers.md`, tests. Delete the cache. Run every check of "How to check" and show the output. Push, then a pull request with a reading order, when Q asks for it.

## What helps from package 001

- Cloud sessions may reach `www.sec.gov`, `data.sec.gov` and `efts.sec.gov`. `SEC_USER_AGENT` is set in the cloud environment. Never print it. A log scan prints counts only.
- `source_check/sec_client.py` keeps the request rules. Its request log and cache sit in `source_check/` (`LOG_PATH`, `CACHE_FOLDER`). The cache folder can be passed in. Spec 002 says the files of 001 are read, not changed, and wants its cache in `labelled_set/cache`. If the log path has to become a parameter, ask Q first.
- `text.py`, `quotes.py` and `filings.py` in `source_check/` turn filings into plain text and check quotes word for word.
- Labelling in 001: helper agents with the rule quoted word for word, about 8 filings each. A save step checked every label. Claude then read every "yes" and "borderline" itself.
- The SEC once answered 504 three times for one filing. A run eight minutes later got it.
- `gh api` works for GitHub's REST interface. `gh pr` and GraphQL are refused.
- 14 commits on `main` carry Q's e-mail address: those made in the browser, the merges of pull requests 1 to 8 among them. Each new merge in the browser adds one. Q decides before the repository becomes public whether the history is rewritten. Not part of 002. Check every new commit by hash and kind of address, and never print the address.
