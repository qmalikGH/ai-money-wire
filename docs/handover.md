# Handover

The state of unfinished work, for the next session. Read it after `CLAUDE.md` and before the spec it names. It changes when a session ends with work left over, and it is deleted when that work is merged.

State on 2026-12-06, 15:25 UTC.

## Where things stand

- **Package 001** is done and on `main` (pull request 7, merged on 2026-12-06).
- **Package 002** (`specs/002-rule-source-labelled-set.md`) is approved: Q chose the recommended option everywhere on 2026-12-06. The spec is the version a review session corrected: with part P and with T5 as 16 or more of 20. The spec, its approval and this handover reached `main` before the work started.
- **Done:** steps 1 to 6 below, except what waits for Q. The rule (`docs/ai-deal-rule.md`), the roadmap (approved by Q on 2026-12-06), the source (6,256 filings), the set (337 filings), Claude's labels (`labelled_set/data/labels_claude.csv`, committed after the rule; 47 of 47 quotes found), the check and report programs, `docs/labelled-set.md` and `docs/labelled-set-numbers.md`. The cache `labelled_set/cache` was deleted; `python -m labelled_set.fetch` fetches the 337 filings again if a filing has to be read.
- **Branch of package 002:** `claude/festive-turing-qdvh2x`. All work of the package goes there, and reaches `main` through one pull request at the end.
- **Waits for Q:** his 30 labels (open question 1 of the spec, about one hour). He has no time yet and says when he is ready. Then give him a template `labelled_set/data/labels_q.csv` with the columns `accession,label`, the 30 accession numbers of `labelled_set/data/q_list.csv` and an empty label. His file is committed by itself, after Claude's labels. Then run `python -m labelled_set.check` and `python -m labelled_set.report`, add the fifth changed label to the table in `docs/labelled-set.md`: 0001045810-26-000073, one of Q's 30, where the helper said yes (Claude's label and reason are in `labelled_set/data/labels_claude.csv`), write T5 into the answers of that file, update "Where we stand" in `docs/roadmap.md`, and run every check of "How to check".
- **Tell Q before he labels:** in a chat message of 2026-12-06 Claude named its label for 0001045810-26-000073, one of Q's 30. `docs/labelled-set.md` names how Claude read the rule, so Q reads it only after labelling.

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
