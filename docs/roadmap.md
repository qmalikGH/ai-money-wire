# Roadmap

The order in which AI Money Wire gets built. Each row below is one work package: one spec, one branch, one small change.

This file is a plan, not a promise. It changes when we learn something. A package gets a detailed spec in `specs/` shortly before it starts.

Status of this file: approved by Q on 2026-12-06, in package 002. On 2026-12-12 Q decided to cut the twelve packages that were left into seven ("How the packages are cut").

## Where we stand

State on 2026-12-31: package 023 is on `main` since 2026-12-31 (pull request 25). Package 024 (`specs/024-clean-up.md`), approved by Q on 2026-12-31, cleans up after the start page that Q published on 2026-12-19. Its part A is on `main` since 2026-12-31 (pull request 26): the published start page has tests, a Content Security Policy and links to the other pages, and the privacy notice and the documents describe it (`docs/design.md`). The list "Latest deals" stands under the headline of the start page since 2026-12-31 (pull request 27); it is design and needed no spec. Its part B removed the old report with its map on 2026-12-31 (pull request 28); the published start page stayed the same byte for byte. Open from it: Q deletes the old branches on GitHub, because GitHub refused it from a cloud session. Later, asked for by Q on 2026-12-31, the start page is built without the story page ("Start page without the story page", phase 5). Package 025 (`specs/025-amounts-in-dollars.md`), approved by Q on 2026-12-31, converts amounts in other currencies into dollars at the rates of the European Central Bank (`docs/rates.md`). It is on `main` since 2026-12-31 (pull request 29), and the published pages were the built ones byte for byte. On the same day Q had the kind of one deal corrected, XMax and kt cloud: a security deposit is no loan (`docs/design.md`, "Corrections of stored fields"). Q's idea of stock prices next to the deals is worked on in a session of its own.

State on 2026-12-27: package 022 (`specs/022-failed-test.md`) is done and on `main` (pull requests 19 to 23). The daily run works again: the run by hand of 2026-12-27 ended as "published", with 1,003 filings of 2026-12-21 to 12-23 and 21 new rows, and the schedule no longer rests. It had failed since 2026-12-22 because the city of Pasqal Holding SA at the SEC held a digit, and the test that no street is stored stopped the run; such a city is now left empty. On the way two more faults were fixed: the check of the closed package 009 held all of December to the old budget of 15 dollars, and a test failed on deals of 500 dollars or less. Results in `docs/schedule.md`. Package 023 (`specs/023-count-a-batch-once.md`, approved by Q on 2026-12-27) is on `main` since 2026-12-31 (pull request 25): a batch that is read again after a run was put back counts once in the budget, so December counted 16.07 of its 20 dollars instead of 18.20 after the run of 2026-12-27, and counts 16.46 instead of 18.60 on 2026-12-31. If the month still reaches 20 dollars, the run ends as "stopped: budget", which GitHub shows as failed. Pasqal is not on the map until its place is named in `listed_as`.

State on 2026-12-20: package 008 is done. GitHub's schedule started the daily run on 6 of the 7 days from 2026-12-13 to 12-19 (T12, `docs/schedule.md`), so by spec 008 a small package builds the timer outside GitHub. Package 021 is on `main` since 2026-12-17 (pull request 18). Until 2026-12-17, night: package 021 was done on the branch `claude/021-budget`; packages 019 and 020 are on `main` since 2026-12-17 (pull requests 16 and 17 of `ai-money-wire`). After 019 Q looked at the published page and named six points, and package 020 (`specs/020-explore-and-intro.md`, approved by Q on 2026-12-17) answers each: Explore's city draws its towers as chapter 1 does, and a switch "Receives | Pays" shows what a company pays instead; the lines of an opened tower stand still, with an arrow and their dollars, and no cube travels; Explore begins in the city and turns to the world map; the maps zoom with the wheel, two fingers and "+" and "−", and a drag moves them; the intro lays the 4,129 filings out in rows by filing day and says in three lines what a filing and a deal are and what the colours mean; and the top says "Updated every filing day" where there is room. `page.check` counts the filings of each day again. Results in `docs/design.md`. The daily run: on 2026-12-17 the run planned for 07:23 UTC started only at 14:27 UTC and published 14 new rows; the runs of 15:00 UTC (by hand) and 18:31 UTC found nothing new. In December $11.79 of the model's budget are spent, and at about $0.91 a filing day the $15 of spec 008 would have lasted three more days; so package 021 (`specs/021-budget.md`) raises the budget to $20 a month, as Q decided on 2026-12-17. Open: whether the limit in Anthropic's console, $20 by spec 008, lies above it. Next: Q merges package 021; then his decisions on the questions that packages 018 to 020 left open, the budget of the model, and the package for the sites of data centres, with its own spec. This section is updated at the end of every package.

| Phase | Package | State |
|---|---|---|
| 0 | 000 Setup | Done |
| 0 | 001 Source check | Done, on `main` since 2026-12-06 (pull request 7). Results in `docs/source-check.md` |
| 0 | 002 Rule, source and labelled set | Done. Source A: every 8-K, every item, no keyword, 6,256 filings in November 2026. The rule as a document of its own (`docs/ai-deal-rule.md`), the labelled set of 337 filings, and the results (`docs/labelled-set.md`). T5 is not measured: Q decided on 2026-12-06 not to label his 30 filings, and his 15 labels of package 001 are compared instead |
| 1 | 003 Collector | Done, on `main` since 2026-12-06 (pull request 11). `python -m collector.collect <day>` collected 2026-12-01 to 12-04: 802 filings, all fetched, none failed. Data in `collector/data/` |
| 1 | 004 Extraction of one field | Done, on `main` since 2026-12-06 (pull request 12). Claude Haiku 5.5 passed T6 (22 of 25 "yes"), T7 (0 wrong "yes" of 288) and T8 (96.1 % of quotes found) and is the chosen model. It answered the 802 filings of 2026-12-01 to 12-04. The package cost 1.02 dollars. Results in `docs/extraction.md` |
| 1 | 005 Page v0 | Done, on `main` since 2026-12-06. The page is online at `https://qmalikgh.github.io/ai-money-wire/`, published by the workflow "Page" from the public repository `ai-money-wire`: 19 rows (4 "yes", 15 "borderline"), the counts per filing day, the accuracy and the time of the last run. `python -m page.check` finds criteria 2 to 9 met, `python -m page.history` criteria 10 and 11. Criterion 12 was checked on 2026-12-07, in package 006: the page on the web is the committed file byte for byte, and the legal notice and the privacy notice answer. Not checked: Q's search for his street in both histories (criterion 13), which only Q can run |
| 1 | 006 Corrections from the review | Done, on `main` since 2026-12-07 (pull request 3 of `ai-money-wire`). A review of packages 001 to 005 found no wrong number and no broken check, and a list of mistakes and weak spots. The package corrects those that need no new measurement (`specs/006-corrections-from-the-review.md`). The numbers files and the page are unchanged. After the merge was published, `curl -s https://qmalikgh.github.io/ai-money-wire/ | cmp - page/site/index.html` printed nothing (criterion 14) |
| 1 | 007 Fresh sample and walkthrough | Done, on `main` since 2026-12-12 (pull request 4 of `ai-money-wire`). On 2026-12-07 Q labelled 40 filings of December without seeing the model's answers: the 19 rows of the page and 21 of the model's "no". After a second look at the 16 filings where the two differed, he labels 1 of the 19 rows "no" (T9, band "0 to 4") and none of the 21 "no" as "yes" (T10, band "0"). With his first labels, T9 would be 12. The page shows both labels in each row and both numbers. Results in `docs/fresh-sample.md`. Q went through the seven stops of the walkthrough with Claude in the chat, from 2026-12-07 to 2026-12-12, and answered the question of each stop. His answers are in the section "Questions" of `docs/walkthrough.md`. After the merge was published, the page on the web was the committed file byte for byte, and the four check programs passed |
| 1 | 008 Schedule | Done, on `main` since 2026-12-12 (pull request 5 of `ai-money-wire`). T12, measured on 2026-12-20: GitHub's schedule started a run before 17:00 UTC on 6 of the 7 days from 2026-12-13 to 12-19; on 2026-12-13 the first such run began only at 22:55 UTC. Runs came up to 17 hours late in the first days and within six hours from 2026-12-17. By the rule of the spec, a small package builds the timer outside GitHub. Q approved the spec `specs/008-schedule.md`, its decisions and the plan on 2026-12-12 with one "yes". The check for names passed T11: it held back 30 of 30 invented sentences that name a person, and none of the 68 stored quotes. The rehearsal, a daily run in a cloud session on 2026-12-12, collected and answered 2026-12-07 to 12-11: 1,071 filings, 1,070 answered, 1 too long for the model, 16 new rows for the page, 1.01 dollars. The page now covers 9 filing days and shows 35 rows. `python -m daily.check` ends no line in "FAILED". After a review of the pull request, a run no longer asks again for an answer that failed for good, and it reads the batches that are paid for also at the budget. The first run on GitHub, started by Q on 2026-12-12 at 22:23 UTC, ended without a failure: it found nothing new, its commit carries a no-reply address and holds three log files, and the page on the web is the committed file byte for byte (criterion 15). It did not use the key for the model. On 2026-12-13, the first of the seven days, it started neither the run of 07:23 nor that of 13:23 UTC on time. It started two runs late, at 22:55 UTC on 2026-12-13 and at 04:28 UTC on 2026-12-14; both found nothing new. Results in `docs/schedule.md` |
| 2 | 009 Fields and their quality | Done, on `main` since 2026-12-13 (pull request 6 of `ai-money-wire`). After the merge was published, the page on the web was the committed file byte for byte. Q approved the spec on 2026-12-12. Claude recorded the fields of 85 filings by hand as the reference. On the 71 of the test set, Claude Haiku 5.5 failed T13 with the status (55 of 71), Claude Sonnet 5.5 and Claude Opus 5.5 passed with all five fields; Sonnet is the cheaper and answers the fields. Claude Opus 5.5 gives the reference's value in 63 to 68 of 71 (the cross-check). The second reading of 317 answers "no" by Claude Sonnet 5.5 found no missed deal (T15). The check of the other party's name passed T16. The package cost about 11.96 of its 13 dollars. Claude Sonnet 5.5 recorded the fields of the 35 rows of the page, for 1.37 dollars of the daily run's budget, and the page shows them with their quotes. The filing of 2026-12-08 that was too long was read in part: the answer is "no". Results in `docs/fields-and-quality.md` |
| 2 | 010 Earlier deals from public lists | Done, on `main` since 2026-12-13 (pull request 7 of `ai-money-wire`). After the merge was published, the page on the web and the page "Earlier deals" were the committed files byte for byte. Two public lists under CC BY 4.0 joined: the AI Compute Deal Ledger and the AI data center buildout and funding tracker, with 78 deals announced before 2026-12-01 and none in both. Claude checked a sample of 20 against the filings at the SEC, with 38 requests: 11 of the 15 deals with a filing agreed (T17: 73 %, band "70 % to 89 %"), 4 differed, 5 had no filing. A new page "Earlier deals" shows the 78 deals with their list and the sample with its result, and the main page links to it. The model was not asked. `python -m earlier.check` and `python -m page.check` end every line in "ok". Results in `docs/earlier.md` |
| 2 | 011 More sources | Done, on `main` since 2026-12-13 (pull request 8 of `ai-money-wire`). After the merge was published, the page on the web was the committed file byte for byte. Q approved the spec on 2026-12-13. The run reads every 6-K and 10-Q, with their amendments, besides the 8-K. A filter keeps the paragraphs of a 10-Q that may report a deal: it kept 6 of the 7 quotes of package 001 from a 10-Q (T18). The back-fill read 2026-12-01 to 12-11: 998 6-Ks and 183 10-Qs, 1 new "yes" and 22 new "borderline". The package cost 4.58 dollars, above its limit of 4, mostly for the fields of two very long 6-Ks. T19 found the new forms would add about 20 dollars in a month like November 2026, not 5 to 8. Q decided on 2026-12-13 that a 6-K longer than 60,000 characters goes through the filter too; then the estimate is about 12. Claude read the 23 new rows and 20 answers "no": it gives the model's label to 5 of the 23 and to 19 of the 20. The notice "NT 10-Q" is no longer read as a 10-Q. The newsrooms are left out. Results in `docs/sources.md` |
| 4 | 012 Deals and company names | Done, on `main` since 2026-12-13 (pull request 9 of `ai-money-wire`). After the merge was published, the page on the web, the page "Earlier deals" and the privacy notice were the committed files byte for byte. Q approved the spec on 2026-12-13. The 54 rows of the page make 52 deals: Applied Digital's offering and Planet Labs' contract with a European defence customer each stand in two filings. Claude read both merges and every two rows that share a company: no merge is wrong and none is missing. 170 names of companies stand under 162 keys, 98 of them the SEC's number; Claude put 29 names under their group, such as Amazon Web Services under Amazon. The page shows one row per deal with its filings under it, and the page "Earlier deals" the same names. The daily run puts new rows into deals without the model. No dollars for the model, 1 request to the SEC. `python -m deals.check` and `python -m page.check` end every line in "ok". Results in `docs/deals.md` |
| 4 | 013 Map and design | Done, on `main` since 2026-12-13 (pull request 10 of `ai-money-wire`). After the merge was published, the page, the page "Earlier deals" and the privacy notice on the web were the committed files byte for byte. Fetched without compression, the address of the page answered with an empty file for some minutes after the publishing; asked with compression, as a browser asks, it was the committed file. Open: Q's look at the published page on his computer and his phone (criterion 6). Q approved the spec on 2026-12-13. The page looks like Q's mock-up: a header with the sections, the question "Who pays whom in the AI boom?", four tiles (52 deals in filings, $67B stated in dollars, 3,038 filings read, 162 companies), the map beside the newest deals, the largest deals as bars, the table, and the four steps of an entry. The map shows the 12 companies with the most stated dollars and 20 deals between them in 13 arrows. All 20 come from the public lists: none of the deals in filings is between two of the 12 so far, and the line under the map says so. The sentence about a loop, the fonts from Google and the parts on news sources were left out. `python -m page.check` recomputes every tile, arrow and bar and ends every line in "ok". No dollars for the model, no request to the SEC. Results and screenshots in `docs/design.md` |
| 4 | 014 Database | Done, on `main` since 2026-12-13 (pull request 11 of `ai-money-wire`). Q approved the spec on 2026-12-13. The data the daily run reads and writes, 19 CSV files with 13,227 rows, moved into 18 tables of a PostgreSQL database at Supabase (free plan, Frankfurt). The programs read and write them over Supabase's REST interface, because a cloud session reaches the internet only over HTTPS, and no program names one of the 19 files (a test). The three pages and the numbers files built from the database are the committed files byte for byte, which shows that the move lost nothing, and the five check programs print no "FAILED". After each run the daily run writes a copy of every table into `data/`, so every number can still be recomputed from files. The database holds no personal data. A rehearsal in a cloud session and the second run on GitHub read and wrote the database and ended as "nothing new"; the first run on GitHub failed at the database, because the secret held the name of the key, and sent nothing to the SEC or the model. After the merge was published, the page, the page "Earlier deals" and the privacy notice on the web were the committed files byte for byte. Checked in the database and not with a request: that the publishable key gets no row (criterion 2). Results in `docs/database.md` |
| 4 | 015 Design, second round | Done, on `main` since 2026-12-14 (pull request 12 of `ai-money-wire`). The floors of the AI stack (`docs/floors.md`, table `company_floors`) and the seats of the companies (`docs/seats.md`, table `company_seats`, 145 of 162 on the map) are in the data. Q set the spec aside for the design on 2026-12-14. The start page is the report of five pages that filter each other (`page/dashboard.py`, `page/site/dashboard.js`); the page of all filings moved to `filings.html`; the explorer of the spec was built, shown and removed. Criteria 1 (floors), 7 (script and policy) and 13 (seats) are checked by `python -m page.check`, the others no longer bind the design. No dollars for the model, 98 requests to the SEC. Results in `docs/design.md`, "The report of 2026-12-14" |
| 4 | 016 Detailed map | Done, on `main` since 2026-12-15 (pull request 13 of `ai-money-wire`). Q approved the spec `specs/016-detailed-map.md` with its eight decisions on 2026-12-15. The start page opens on the map, drawn by MapLibre GL JS 5.24.2 from `page/site/map/world.pmtiles`, the Protomaps basemap of OpenStreetMap cut to zoom 6 (45.2 MB; the rule allowed at most 90 MB, zoom 7 would be 191 MB). 152 companies stand at their seats. In Chromium the page sends no request to another address and shows no violation of its policy, which adds only `worker-src` and `connect-src 'self'`. `python -m page.check` ends every line in "ok", with new lines for the files of `page/vendor.csv`, the size of the map file, its sources and its texts. No dollars for the model, no request to the SEC. After the merge, the published map file answers a range request as a browser sends it with 206 and uncompressed, and the map loads on the published page in Chromium; asked with `gzip`, GitHub compresses the file. Q looked at the map in Opera and not on his phone, whose view he said does not interest him (criterion 12). Results in `docs/map.md` |
| 4 | 017 Presentation of the data | Discarded by Q on 2026-12-16; its branch `claude/017-design` was deleted without a merge, and package 018 uses nothing of it |
| 4 | 018 The story page | Done, on `main` since 2026-12-17 (pull request 14 of `ai-money-wire`). Q approved the spec `specs/018-story.md` with its decisions and the plan on 2026-12-16. The start page is the story page of Q's approved prototype, its code taken over and connected to the data of the store; the report is `report.html`, linked as "All deals". `python -m page.check` counts every number of the story page again (lines "018-8"); tests in Node check the drawing. Next to the prototype, the canvas showed the same picture at every one of 83 stops, at 1440x900, 1200x800 and 390x844 and with reduced motion. Results and open questions in `docs/design.md`. After the merge, the run by hand ended as "nothing new", and the published start page was the story page (criterion 10) |
| 4 | 019 Intro, proof and the review | Done, on `main` since 2026-12-17 (pull request 16 of `ai-money-wire`). Q approved the spec `specs/019-intro-and-proof.md` with its five decisions on 2026-12-17. The total counts investments and orders only, a backlog is not ranked, a correction file fixes one payer, the top names the deals of the whole day, quick clicks no longer leave towers too low, Explore is calm and the towers plain. An intro and chapter 7 say what the project does and how its numbers were made. `python -m page.check` counts the new numbers again (line 019-9). Results in `docs/design.md` |
| 4 | 020 Explore, its maps and the intro | Done, on `main` since 2026-12-17 (pull request 17 of `ai-money-wire`). Q approved the spec `specs/020-explore-and-intro.md` on 2026-12-17, as Claude's answer to his six points. Explore's towers look as in chapter 1, with a switch to what a company pays; its lines stand still; it begins in the city and ends on the world map; its maps zoom and move. The intro shows the filings by filing day and explains filings, deals and colours, and the top says that the page is updated every filing day. `python -m page.check` counts the filings of each day again (line 019-9). No dollars for the model, no request to the SEC. Results in `docs/design.md` |
| 4 | 021 Budget | Done, on `main` since 2026-12-17 (pull request 18 of `ai-money-wire`). Q raised the monthly budget of the model from 15 to 20 dollars on 2026-12-17 (`specs/021-budget.md`), so that the daily run keeps reading to the end of December. Open: the limit in Anthropic's console, which Q sets |

The pull requests named above are those of the private repository `AI-Money-Map`, which stays unchanged as the archive. Since the copy, the work happens in `ai-money-wire`.

What package 001 changed in the plan (details in `docs/source-check.md`):

- An 8-K with item 1.01 reports only 11 of the 65 deals of the ledger (T2). Any 8-K reports 33. So Phase 1 does not start from item 1.01 alone. Q decided in spec 002 that it reads every 8-K (see "Why every 8-K comes first").
- Q and Claude gave the same label to only 11 of 15 filings (T3). The rule is not clear enough. Package 002 makes it clear and repeats the labelling.
- With item 1.01 and the keyword, only 5 of 19 filing days had a real AI deal (T1, not reliable). A daily page needs a wider source.
- GitHub's schedule started none of the 6 runs of the probe that were due, while the SEC answered all 3 test runs from GitHub with 200 (T4 not measured). The daily run stays on GitHub Actions, but a timer outside GitHub starts it through GitHub's API. Q chose on 2026-12-06 the timer built into Supabase, if no fix within GitHub is found. The package "Schedule" builds it.

What package 002 found (details in `docs/labelled-set.md`):

- The source of Phase 1, every 8-K and 8-K/A, held 6,256 filings in November 2026, 329 per filing day.
- About 1.6 of them per filing day report a real AI deal, with a wide interval from 0.3 to 9.1. The spec of "Schedule" uses this to decide how often the page updates.
- Reading one month of the source costs about 9 dollars with Claude Haiku 5.5, before instructions to the model. The spec of "Extraction of one field" uses this for the model and the budget.

What package 003 found (data in `collector/data/`):

- The first four filing days of December held 164 to 219 filings, 802 in all, like the last days of November (180 to 260). The 329 per filing day of November came from its first half, with the quarterly results.
- The cut held 17,498 characters per filing on average, the median 8,979. 399 of the 802 filings have a press release (exhibit 99).
- Two runs started one right after the other sent their requests 0.434 and 0.375 seconds apart. Since then a run waits a second after the last request in its request log.

What package 004 found (details in `docs/extraction.md`):

- Claude Haiku 5.5 gives the same label as the reference to 320 of the 332 filings of the measurement set, and never "yes" where the reference says "no". In 8 of the 12 others, a business described with AI is bought, merged or invested in: Haiku says "borderline", the reference "no".
- One month of the source costs about 5 dollars with the Batch API: 4.76 from December's answers, 6.65 from the longer filings of the measurement set.
- In the 802 filings of 2026-12-01 to 12-04, Haiku found 4 "yes" and 15 "borderline". Nobody labelled them. Claude read the 4 "yes": one, a licence to use an AI care platform, is likely wrong under the rule.

What package 005 found:

- 18 of the 128 commits on `main` on 2026-12-06 carry the e-mail address of Q's account, all made in the browser. A rehearsal of the copy in a cloud session replaced it in these 18 commits and nowhere else, and `python -m page.history` found every line ok: each copied commit holds the same files, message and dates as its original.
- The copy gave every commit a new number. Pull request 1 of `ai-money-wire` updated the seven that the files name: two in `docs/source-check.md` and five in `source_check/data/probe_schedule.csv`.
- `ai-money-wire` was created public, so the copy was public from its first push. Before that push, `python -m page.history` had found every line ok: 146 commits, the address replaced in 19.
- The first run of "Page", started by that push, stopped before it published, because the secret `LEGAL_NOTICE` was still empty. The run after pull request 1 published the page. Its log shows the secret only as `***`.
- The cloud session can open neither `qmalikgh.github.io` nor the storage from which GitHub hands out the files of a run. The network refuses both.

What package 007 found (details in `docs/fresh-sample.md`):

- On his first reading Q gave the model's label to 24 of the 40 filings, and to 4 of the 19 rows of the page. He labelled 12 rows "no". In 15 of the 16 differences his label is lower than the model's.
- After the second look, with the model's quote in front of him, Q and the model agree on 37 of the 40 filings and on 17 of the 19 rows. 13 of his 16 labels became the model's. Whether the second look found what he had overlooked or drew him towards the model cannot be told from the data.
- Q labels none of the 21 answers "no" as "yes", and 1 as "borderline". So the sample shows no missed deal. With 15 and 6 filings the groups are small.
- By T9 and T10 the rows hold, and "Schedule" is the next package. The open question the sample leaves is where "borderline" begins: the model draws that line lower than Q did when he read alone.

What package 006 changed:

- The documents no longer say that Q checked the labelled set. Of the filings the measurement counts, a person labelled 10, each of them "no" (`docs/labelled-set.md`, "Not measured").
- A quote of more than 30 words no longer fails the answer: the label is kept and the quote is not stored. Snowflake's filing of 2026-12-02 stays failed until the next run for that day asks again.
- A client of the SEC reads every request log of the project when it starts. It keeps the one-second gap after any earlier run, and for 24 hours after a refusal it runs at half speed and ends at its first refusal. No refusal has happened so far.
- `python -m extraction.check` ends the line "quotes against the cut" in "not checked" while the cache is gone, and no longer in "ok".
- The repository has a README and the MIT licence.
- Q allowed the address `qmalikgh.github.io` in the cloud environment. A cloud session can now compare the published page with the committed file.

What package 008 found (details in `docs/schedule.md`):

- Since 2026-12-07 the SEC puts out the daily index only sorted by company name. The first rehearsal run therefore found no filing. Q decided on 2026-12-12 that the Collector reads that file. On the four days stored before, it lists the same 802 filings.
- A weekday without a daily index looks like a holiday to the run: it ends as "nothing new", and nothing warns. The next spec asks whether a run should fail when the last filing day it knows is several working days old.
- One filing of 1,071 is too long for the model: 2.9 million tokens, where the model reads 1 million. It stands as failed, and no run asks for it again. The next spec asks whether such a filing is read in part.
- A filing day cost 0.09 to 0.47 dollars, 0.20 on average. A few very long filings make most of the difference.
- Two independent readings of the daily run found weak points before it ran once on GitHub: a batch paid twice after a failed check, a run that worked on an old commit, a refusal of the SEC that stopped later runs for a day. They are corrected, each with a test. A review of the pull request found two more: every run asked again for each failed answer, also for one that would fail the same way, and at the budget a run did not read the batches already paid for. They are corrected too, each with a test.

What package 010 found (details in `docs/earlier.md`):

- Of the public lists found, two allow copying and record deals: the ledger and the tracker of Carbon Neutral Data Center. Epoch AI's list records data centers, not deals, and another list is paid.
- Where a filing reports a deal of the lists, it mostly agrees. The four differences are amounts and a date: a list's amount for one agreement where the filing gives a sum for several, an amount of a later announcement, and a party whose share no filing states.
- 5 of 20 deals have no filing, because a party does not file with the SEC or its filings do not name the deal.

What package 013 found (details in `docs/design.md`):

- Of the 52 deals in filings, 31 name two companies and who pays. None of them is between two of the 12 companies with the most stated dollars, so the map shows only deals of the public lists so far.
- Q looked at the first design on 2026-12-13 and named four things that bother him: (1) the page is plain, not striking; (2) it looks like a weak copy of existing money maps; (3) the small companies of the filings are not on the map; (4) the data are still stored in CSV files. Q wants a real database and had expected one all along. Spec 003 had offered files in the repository (recommended) or a database in Supabase, and with Q's "yes" the files were chosen; Claude did not point out that this went against Q's plan. Since then, a decision of a spec names any earlier plan of Q's that its recommended choice goes against (`CLAUDE.md`, "Who does what"). Point (4) is package 014, points (1) to (3) the package "Design, second round".

What package 014 found (details in `docs/database.md`):

- The move lost nothing: the pages and the numbers files built from the database are the files built from the 19 files, byte for byte. A value comes back from the database as text, as the files held it; only a whole decimal loses its point ("0.0" reads back as "0").
- A wrong key stops a run before it sends anything: the first run on GitHub got "Invalid API key" at its first request, the lock, and ended without a request to the SEC or the model. The secret held the name of the key in Supabase's dashboard, "github", not the key. Supabase's log of a refused request shows the first characters of the key it got, which is how the cause was found without reading the secret.
- In a cloud session the network puts its own key into every request to the database, so a program cannot try another key there. That the publishable key gets no row was checked in the database, as the role that key uses.

What package 012 found (details in `docs/deals.md`):

- Few filings report a deal that another filing reports too: 2 of 52 deals in the filings from 2026-12-01 to 12-11. A third, Paranovus' purchase of EvoNexus, is not on the page, because the quotes of its two filings were not found word for word.
- A filing that reports two deals stands under one of them, since its fields describe one agreement (spec 009). Stratum's 8-K of 2026-12-01 is such a case.

What package 011 found (details in `docs/sources.md`):

- November 2026 held 2,776 6-Ks and 4,140 10-Qs, besides the 6,256 8-Ks.
- The cost of a form depends on a few very long filings. 106 of the 990 6-Ks the back-fill fetched held more than 60,000 characters and cost 3.34 of the 4.14 dollars of the 6-K. With the filter for long 6-Ks, a quiet month is estimated at about 13 dollars with the 8-K, a month after the end of a quarter at about 20, above the budget of 15.
- On the new forms the model labels many purchases of companies "borderline" that the rule labels "no". It missed NVIDIA's quarterly report, which holds deals the rule labels "yes". Its accuracy was measured on 8-Ks only.
- The estimate of the package left out the fields of the new rows at their real size, so the package went above its limit.

What package 009 found (details in `docs/fields-and-quality.md`):

- Five fields of a deal can be read by a model with a quote each: the cheapest model that passes all five is Claude Sonnet 5.5, with 59 to 63 of 71 rows right per field. Claude Haiku 5.5 is right as often on four fields and not on the status.
- The status is the hardest field. All three models differ from the reference there most often, and two of them mostly read "definitive" where the reference reads more cautiously. No person checked which side is right.
- A second reading of the 317 answers "no" with an AI word found no missed deal. A deal in a filing without an AI word is not looked for.
- A filing too long for the model can be read in part. The one of 2026-12-08 was, in its first 800,000 characters, and the answer is "no". The page counts it.
- The account ran out of credit while the package measured. Q added credit on 2026-12-13. The daily run fails at the model without credit, so the credit needs watching.

Next steps:

1. The package "Design, second round" starts from Q's points (1) to (3) on package 013 ("What package 013 found") and from his wish of 2026-12-13 for several layers, from a general view down to a detailed one. It reads from the database of package 014. Q did not approve the first draft, a stack of seven floors and four levels as pages of their own (screenshots of Claude's example in `docs/design/`): he liked the content, not the look. From his brief, `docs/design/015-brief.md`, the spec is rewritten as an explorer on one screen: the stack in the centre, a panel on the right that shows what is selected down to the filing, the newest deals as tiles below. After Q's "yes", Claude shows him three variants of the look as screenshots, and he picks one before the start screen is built. He looks at the start screen before the other pages follow. The accuracy on the new forms is checked at the end, after some weeks of running ("Accuracy after some weeks" in Phase 5).
2. Q looks at the published page of package 013 on his computer and his phone (criterion 6 of spec 013). Then its status becomes "done".
3. A small package builds the timer outside GitHub, in the Supabase project of package 014, as spec 008 says for a T12 below 7 of 7 (6 of 7, measured on 2026-12-20). It starts "Daily run" through GitHub's API at the two start times. Until then GitHub's schedule keeps starting the runs, late at times, and no filing day is lost. The run of 2026-12-15 showed that the key for the model works on GitHub and that the run starts "Page".
4. Q revokes the key of package 004 in Anthropic's console, if not done yet. The credit of the account needs watching: the daily run fails at the model without it.
5. In January 2027, after the first month with the new forms, Claude reads the cost of each form in `data/daily_runs.csv` and tells Q.
6. Cloud sessions start with the repository `ai-money-wire`, in the cloud environment "ai-money-map", which can reach the SEC and the page. A session that needs the model finds its key in the variable `MONEY_MAP_API_KEY` of that environment. Since package 014 it also reaches the host of the Supabase project, with its key as a network secret, and has the variable `SUPABASE_URL`.

## Principles

1. **Thin slice first, then widen.** Before more kinds of filings are added, one kind travels the whole way: from the SEC, through a collector and the language model, into storage, onto a public page. This proves that all parts connect while each part is still small.
2. **Riskiest question first.** If something could make the idea fail, we find out before code depends on it. Here there are two such questions: do the filings we plan to read contain the deals at all, and may a scheduled run on GitHub fetch them. Package 001 measures both.
3. **One package, one small change.** Each pull request says in which order to read its files.
4. **Measure before publishing.** A number goes on the page only after it was checked against reference values: the labelled set, labelled under the rule in `docs/ai-deal-rule.md`. What a number has to reach is written down before it is measured, so a result can fail.
5. **A filing is not a deal.** One deal can show up in several filings, and one filing can report several deals. The data keeps the two apart from the first table on, so merging them later needs no rebuild.

## What already exists, and what this project adds

A careful list of the large AI deals already exists: the AI Compute Deal Ledger by Regards of Wallstreet (see "What we know so far"). Q decided on 2026-12-05 to use it as a yardstick and not as a starting stock.

What this project adds:

- a run on every filing day, directly on the filings
- deals below the ledger's minimum size
- measured quality: how much of what the page shows is right, and how much is missing
- open code, and numbers anyone can recompute

Found on 2026-12-06 by a web search: "EDGAR Radar", a series of posts on aiweekly.co about what public companies tell the SEC about AI, with a link to the original document for every quote. Its post of 2026-12-04 reports a deal that the run of package 004 answered "borderline" (Zeta Global's purchase of Tealium). The search did not show whether the series reads every filing, by which rule, or how often it is right.

Found on 2026-12-06 by a web search, after Q pointed to it: "The AI money map: every deal in the circular AI trade" by The Research Note (`https://www.theresearchnote.com/ai-money-map`). From search results, because the cloud session cannot open the page: a map of 111 financial relationships among 23 companies at the centre of the AI trade, each with its size, its status and its source, 78 of them from an SEC filing. The search found no schedule of updates, no download and no measured accuracy. It shows much of what the map of Phase 4 would show, and it carries the working title this project had until spec 005.

## Packages

Only packages with a spec have a number. Later packages get a number when their spec is written, so nothing has to be renumbered when the plan changes.

### How the packages are cut

Decided by Q on 2026-12-12, because the work moved too slowly: the twelve packages that were left became seven. Parts that belong together share a package: "Schedule", "Fields and their quality", "History and the ledger", "More sources", "Deals and company names", "Map and design", "Portfolio".

What stays apart, because joining it would cost quality:

- A measurement and the work that builds on its result. The history runs after the fields are measured, or it is paid for twice.
- A threshold and its measurement. The threshold is decided first.

The price of larger packages: a pull request holds more, and Q can look at less of it himself. The tests, the check programs and the measurements stay as they are.

Decided on the same day: Claude enters the recommended choice for every decision into the draft of a spec and shows them in one list. Q approves the spec, its decisions and the plan with one "yes".

### Phase 0: Foundation

| Package | Result |
|---|---|
| 000 Setup | Commands for setup, test and lint. Every push is checked automatically. The branch `main` exists. Spec: `specs/000-setup.md` |
| 001 Source check | Measured answers to five questions about the source. Results: `docs/source-check.md`. Supplies the facts for most of the open decisions below. Spec: `specs/001-source-check.md` |
| 002 Rule, source and labelled set | The rule made clear where Q and Claude differed in 001 (`docs/ai-deal-rule.md`), the source of Phase 1 decided, and the labelled set of Phase 1 built. Claude labelled its 337 filings, and Q labelled none of them in this package. The rule was compared with the 15 labels Q gave in package 001 (`docs/labelled-set.md`, "Not measured"). Phase 1 has no package "Labelled set" of its own. Spec: `specs/002-rule-source-labelled-set.md`, approved on 2026-12-06 |

### Phase 1: Thin slice (one kind of filing, from the SEC to a public table)

| Package | Result |
|---|---|
| 003 Collector | Spec: `specs/003-collector.md`. On every filing day, every 8-K and 8-K/A of that day is listed from the SEC's daily index, and its main document and press releases (exhibits 99) are fetched. Sets the pattern for all collectors: fetch, validate, write so that running twice is safe (the accession number is the key), one log entry per run |
| 004 Extraction of one field | Spec: `specs/004-extraction.md`, approved on 2026-12-06. A language model answers one question per filing: is this an AI deal under the rule in `docs/ai-deal-rule.md`? It gives a quote, and a program checks the quote word for word. The answer is stored, so running again does not change a published row. Accuracy is measured against the labelled set of package 002 |
| 005 Page v0 | Spec: `specs/005-page-v0.md`, approved on 2026-12-06. A public page, "AI Money Wire", on GitHub Pages: the answers "yes" and "borderline" with their quotes and links to the filings, the counts per filing day, the measured accuracy and the time of the last run. A program builds it from the files in this repository |
| 006 Corrections from the review | Spec: `specs/006-corrections-from-the-review.md`, approved on 2026-12-07, built and merged on the same day (pull request 3). Sentences that say more than was checked, a label that the answer program throws away, a check that says "ok" without checking, the SEC client's memory of a refusal, and a README. No new measurement |
| 007 Fresh sample and walkthrough | Spec: `specs/007-fresh-sample-and-walkthrough.md`, approved on 2026-12-07. Proposed by the review of 2026-12-06. Filings of December that Q labels in the browser, without seeing the model's answers: the rows of the page and filings drawn from the answers "no". The page then shows a number that a person checked. Decided by Q on 2026-12-07: the package also holds a walkthrough of the code and the whole project for Q. It must be short and in plain words, and it follows the main path from the SEC to the page, not every file |
| 008 Schedule | Spec: `specs/008-schedule.md`, approved on 2026-12-12. GitHub Actions runs the chain every day, at 07:23 and 13:23 UTC. GitHub's own schedule is tried first, in the public repository, and measured over seven days (T12). If it fails, a small package builds a timer outside GitHub, with Supabase, as Q chose on 2026-12-06. The log shows every run, also the ones that failed or found nothing. Each run looks back seven days, so a failed run leaves no gap. Before a quote is stored, the model is asked whether it names a person |

### Phase 2: Fields and quality

| Package | Result |
|---|---|
| 009 Fields and their quality | Spec: `specs/009-fields-and-their-quality.md`, approved on 2026-12-12, measured on 2026-12-13 (`docs/fields-and-quality.md`). Who pays, who receives, kind of deal, amount, binding or not. Each field with its own quote. In the same package: the accuracy for each field, and the share of deals the run misses. Both are on the page, and both can be recomputed. Until 2026-12-12 two packages, "More fields" and "Quality per field" |
| 010 Earlier deals from public lists | Done, on `main` since 2026-12-13 (see "Where we stand"). Spec: `specs/010-earlier-deals-from-public-lists.md`, approved by Q on 2026-12-13. The deals before December 2026 from public lists such as the ledger, on a page of their own, with a sample that Claude checks against the filings. No cost for the model. Decided by Q on 2026-12-13 in place of reading the filings of earlier months, which would cost about 100 dollars |
| History and the ledger | Not planned for now. The same chain over the filings since January 2025. Then: how many of the ledger's deals the run found, and where the ledger gives the date, how many days earlier. It comes after the fields, so the history is paid for once. Until 2026-12-12 two packages, "History" and "Comparison with the ledger" |

### Phase 3: Widen the source

The order follows the numbers from package 001 and from the comparison with the ledger. Items 7.01 and 8.01 of the 8-K are no longer a package of their own here, because Phase 1 reads every 8-K.

| Package | Result |
|---|---|
| More sources | The forms 6-K and 10-Q: foreign companies, and deals that first appear in a quarterly report. And the newsrooms of large companies that file nothing for a deal: stored are title, date, link and the extracted fields, not the full text. Until 2026-12-12 two packages, "Forms 6-K and 10-Q" and "Company newsrooms". Package 011 (`specs/011-more-sources.md`) built the 6-K and the 10-Q. The newsrooms are not planned for now, as Q decided in spec 011: they are hundreds of websites, each with its own terms, and none has an index |

### Phase 4: Deals and map

| Package | Result |
|---|---|
| Deals and company names | Filings that report the same deal are merged into one deal. The deal lists all its filings. For that, one name per company across all filings: the SEC's company number is the key where one exists. Until 2026-12-12 two packages, "Deals" and "Company names". Package 012, spec `specs/012-deals-and-company-names.md`, approved by Q on 2026-12-13, done, on `main` since 2026-12-13. Results in `docs/deals.md` |
| Map and design | The map of money flows and the look of the page, both from Q's mock-up. Until then the page is plain, as Q decided in spec 005. Package 013, spec `specs/013-map-and-design.md`, approved by Q on 2026-12-13, done, on `main` since 2026-12-13. Results in `docs/design.md`. Until 2026-12-12 two packages, "Map" and "Design" |
| Database | The data of the daily run in a PostgreSQL database at Supabase, with a copy of every table in `data/`. From Q's point (4) on package 013. Package 014, spec `specs/014-database.md`, approved by Q on 2026-12-13, done, on `main` since 2026-12-13. Results in `docs/database.md` |
| Design, second round | From Q's points (1) to (3) on package 013: a page that is striking, not a copy of existing money maps, with the small companies of the filings on the map. Package 015, spec `specs/015-design-second-round.md`, approved by Q on 2026-12-13 and set aside by him for the design on 2026-12-14. It placed the companies on floors (`docs/floors.md`) and gave them seats on a map (`docs/seats.md`), and made the report of five pages the start page (`docs/design.md`) |
| Detailed map | Asked for by Q on 2026-12-14: a more detailed map than the dots of Natural Earth, without a service such as Mapbox that the visitor's browser would contact. Package 016, spec `specs/016-detailed-map.md`, approved by Q on 2026-12-15: MapLibre with a map file of OpenStreetMap served by the site, on the first page. Results in `docs/map.md` |
| Presentation of the data | Asked for by Q on 2026-12-14, after the report became the start page: the report shows too much at once, its charts are not good enough, and its first page, three figures and two charts, is dull next to the map of the earlier previews. Package 017 reworked the report; Q discarded that work on 2026-12-16. Package 018, spec `specs/018-story.md`, approved by Q on 2026-12-16: the story page of the prototype he approved becomes the start page, and the report stays as "All deals". Results in `docs/design.md` |
| Sites of data centres | Decided by Q on 2026-12-15: where the money lands, such as the sites of data centres, is not in the data yet; a seat is a head office (`docs/seats.md`, "What a seat is not"), and neither public list has a column for a place. A package with its own spec, after package 018 |

### Phase 5: Finish

| Package | Result |
|---|---|
| Accuracy after some weeks | Decided by Q on 2026-12-13, after package 011: once the run has read the 6-K and the 10-Q for some weeks, the accuracy of the labels is checked on what the page shows. Only if it is really poor is the extraction reworked. Claude's reading of package 011 is the starting point (`docs/sources.md`, "Claude reads the new rows") |
| Start page without the story page | Asked for by Q on 2026-12-31. The published start page takes its data and its 3D explorer from the story page, the start page until 2026-12-19. This package builds both straight from the data and moves the explorer into `portfolio/`; then the story page and its programs go. It gets its own spec, after package 024, whose tests show whether the start page stays the same |
| Portfolio | README and architecture document |

## Why every 8-K comes first

Phase 1 reads every 8-K and 8-K/A of a filing day, whatever its items, without a keyword. Of each filing it reads the main document and the press releases (exhibits 99). Q decided this on 2026-12-06 in spec 002.

Until package 001, the plan was to start from 8-K filings with item 1.01. Package 001 found that they report only 11 of the 65 deals of the ledger (T2: 16.9 %, under 40 %). Spec 001 said what follows: Phase 1 starts from the form and item that cover the most. The reasons for every 8-K:

1. **It reports the most deals.** Any 8-K reports 33 of the 65 deals of the ledger. An 8-K with item 1.01, 7.01 or 8.01 reports 24, one with item 1.01 alone 11. Results of the quarter (item 2.02) carry 10 of the 33, mostly as totals such as a backlog.
2. **No keyword.** A keyword would miss deals: in the idea paper, two of five known deals were found only by the company's name.
3. **It can be counted from an official list.** The SEC's daily index lists every filing of a day, but carries no items. Every 8-K can be counted from it. A source limited to some items could only be counted through the full-text search, which is not a documented interface.
4. **The cost stays small.** About 5,000 filings a month, an estimate from one day (266 on 2026-11-06, times 19 filing days). Package 002 counts them and measures the cost.
5. **The press releases are read, the other exhibits are not.** In package 001 the deals of an 8-K without item 1.01 often stood in a press release. All exhibits would cost about twelve times as much: 2.38 against 28.68 dollars a month for the filings with item 1.01 at the price of the smallest model.

The chain stays the same for every later source: collect, read, check, publish. What is built for the 8-K carries over to the forms of Phase 3.

## Open decisions

None at the moment. The spec of the next package lists its own under "Decisions needed".

## Decisions made

| Decision | Decided |
|---|---|
| What counts as an "AI deal", and whether there is a minimum size | On 2026-12-05 in spec 001: the rule as written there, no minimum size. On 2026-12-06 in spec 002: three parts of the rule made clear. The rule as it stands: `docs/ai-deal-rule.md` |
| Which filings the run reads | On 2026-12-06 in spec 002: every 8-K and 8-K/A, every item. Of each filing the main document and the press releases (exhibits 99). See "Why every 8-K comes first" |
| Keyword filter, or read every filing of the source | On 2026-12-06 in spec 002: no keyword |
| Storage: files in this repository, or a database such as Supabase | On 2026-12-06 in spec 003: files in this repository, one file of filings per month in `collector/data/`. The text of a filing is kept only in the ignored cache, and not beyond the package. On 2026-12-13 in spec 014: the data the daily run reads and writes move into PostgreSQL at Supabase, free plan, in Frankfurt, read and written over its REST interface with Python's standard library. The closed measurements of packages 001 to 013 stay files. After each run a copy of every table goes to `data/`. The page stays byte for byte in package 014, and the design follows in the package "Design, second round". Until package 014 is merged, the files hold the data |
| A data processing agreement with Supabase | On 2026-12-13 in spec 014: none, as long as the database holds no personal data. A package that brings personal data into it signs one first |
| Whether Q labels 30 filings to check Claude's labels (threshold T5) | On 2026-12-06 in spec 002, after Claude's labels: no. Claude's labels are the reference of the labelled set. The rule was checked on Q's 15 labels of package 001 |
| How often the page updates | On 2026-12-12 in spec 008: once per filing day. The workflow starts at 07:23 and 13:23 UTC, the second start is the reserve, and each run looks back seven days |
| Which daily index the Collector reads | On 2026-12-12, in package 008: the one sorted by company name, `company.YYYYMMDD.idx`, for every day. Since 2026-12-07 the SEC puts out no other one |
| What happens to a filing that is too long for the model | On 2026-12-12, in package 008: it stands as failed, with the reason, and the page counts it. On 2026-12-12, in spec 009: it is read in part, the main document first, then the press releases, 800,000 characters in all. The answer says "read in part", and the page counts such filings |
| Which failed answers are asked again | On 2026-12-12, in package 008: only those that failed for a reason that can go away by itself, such as a busy service or a batch that was not sent. A refusal, an answer cut off or not in the fixed form, or a request that is not valid, as for a filing that is too long, stays failed. The list is in `docs/schedule.md`, "How a run can end" |
| What a run does at the budget | On 2026-12-12, in package 008: it still reads the batches that are paid for, with the check for names. It collects no day and sends no new batch |
| Merging while the daily run works | On 2026-12-12: Q merges a pull request only while no daily run is queued or in progress. Before Claude says a pull request can be merged, it checks that with `gh api`. See "Git" in `CLAUDE.md` |
| Where the scheduled run lives | On 2026-12-06, after package 001: the run stays on GitHub Actions, and a timer outside GitHub starts it through GitHub's API, the one built into Supabase, if no fix within GitHub is found. The spec of "Schedule" says how |
| Language model and monthly budget | On 2026-12-06 in spec 004: only Claude models, through Anthropic's Batch API. Claude Haiku 5.5 is measured first. The cheapest model that passes T6 to T8 is chosen, if one month of it costs at most 25 dollars. The package may cost 60 dollars. Each place has a key of its own; in the cloud session it is an environment variable of the cloud environment. Package 004 measured it: Claude Haiku 5.5 passed and is the chosen model, at about 5 dollars a month |
| Which answers the page shows | On 2026-12-06 in spec 005: "yes" and "borderline", each with its label, and only with a quote found word for word |
| Name of the project and the page | On 2026-12-06 in spec 005: AI Money Wire. The page's address is `https://qmalikgh.github.io/ai-money-wire/` |
| When and how the repository becomes public | On 2026-12-06 in spec 005: when the page goes out, as a new repository, `ai-money-wire`, with a copy of the history of `main`. In the copy, the address of Q's account is replaced with his GitHub no-reply address in every commit that carries it. `AI-Money-Map` stays private, as the archive, with its pull requests |
| Web hosting | On 2026-12-06 in spec 005: GitHub Pages, published by a workflow on every push to `main` and by hand, never from a pull request. The page is written with Python's own functions, committed, and in English |
| Legal notice and privacy notice | On 2026-12-06 in spec 005: the legal notice is Q's text, kept as a secret of the public repository and written into a page of its own when the page is published. It is never committed. The privacy notice is drafted by Claude, committed, and checked by Q |
| The look of the page | On 2026-12-06 in spec 005: plain for v0. The design gets a package of its own, "Design" in Phase 4 |
| How a package reaches `main` | In 000 Setup: through a pull request |
| A copy of the ledger in this repository, or only the numbers | On 2026-12-05 in spec 001: a copy, because the ledger states CC BY 4.0 |
| The licence of the repository | On 2026-12-06 in spec 006: the MIT licence for everything of ours, with the GitHub account as the holder of the rights. The copy of the ledger stays under CC BY 4.0 |
| An answer whose quote has more than 30 words | On 2026-12-06 in spec 006: the label and the document are stored, the quote is not, and the answer is not asked again. In T8 it counts as a quote not found |
| How long a refusal by the SEC is remembered | On 2026-12-06 in spec 006: 24 hours, through every request log of the project |
| How the packages are cut, and how a spec is decided | On 2026-12-12: seven packages instead of twelve, and one "yes" for a spec, its decisions and its plan. See "How the packages are cut" |
| When the accuracy on the 6-K and the 10-Q is improved | On 2026-12-13, after package 011: not now. Claude's reading found that the model labels many filings of the new forms "borderline" that the rule labels "no", and missed one quarterly report with deals. Q decided that the accuracy is checked at the end, once the run has read the new forms for some weeks, and reworked only if it is really poor. Until then the page shows the rows of the new forms as the model labels them |
| The status of a spec merged with an open criterion | On 2026-12-06 in spec 006: "done", followed by the criteria not checked or not met |

## What we know so far

Package 001 measured the source in November 2026. Its answers, with the method behind each, are in `docs/source-check.md`. Every number is in `docs/source-check-numbers.md`, written by a program from the data files. T1 to T4 are the thresholds of spec 001, fixed before the first measurement.

### Measured in package 001, next to the reported values

| What | Reported on 2026-12-05 | Measured in package 001 |
|---|---|---|
| Search for "artificial intelligence" in 8-K filings of November 2026 | 754 documents in 637 filings | 754 in 637, with or without quotes around the phrase. Without changed filings (8-K/A): 742 in 628 |
| Filing days with a hit | 19 | 19 |
| Filings with item 1.01 among them (group A) | 71 | 71 |
| The other groups B, C and D | 153, 395, 18 | 153, 395, 18 |
| All 8-K filings with item 1.01 in the month, without a keyword | not reported | 779. On 2026-11-06 the search was checked against the filings' own index pages: it missed none of 41 |
| Filings that report a real AI deal | not known | Group A: 5 "yes" and 12 "borderline" of 71 (7.0 % "yes"). Sample of group B: 1 and 2 of 40. Not reliable, because Q and Claude gave the same label to only 11 of 15 filings (T3) |
| Filing days with a "yes" in group A | not known | 5 of 19 (T1: "5 or fewer"), not reliable for the same reason |
| The ledger | 64 deals as of 2026-11-27, CC BY 4.0 | 65 deals, updated 2026-12-04, read 2026-12-05. The file states CC BY 4.0 |
| Deals of the ledger that an 8-K with item 1.01 reports | "often not under item 1.01" | 11 of 65, 16.9 % (T2: "under 40 %"). In 8 of the 11 the deal stands under item 1.01 itself. Any 8-K: 33 of 65. Any form searched: 52 of 65 |
| Requests with a contact string from a cloud session | not tested | 887 requests, 883 answered 200. One search request got 500, one full filing got 504 three times before it answered |
| Scheduled requests from GitHub | not tested | All three hosts answered 200 in 3 of 3 test runs from GitHub. GitHub's schedule started none of the 6 runs that were due, also after the cron line was rewritten and the workflow switched off and on. T4 not measured. The run gets its start from outside GitHub |
| Length of a filing | 8,000 tokens assumed | Group A, main document alone: median 13,760 characters, about 3,440 to 4,914 tokens. With all exhibits: median 354,627 characters |
| Cost of one month with Claude Haiku 5.5, 300 tokens out per filing | 71 filings: 0.07 dollars. 637 filings: 0.61 dollars | 71 filings of group A, main document: 0.07 dollars. All 779 filings with item 1.01: 0.43 dollars for the main document, 2.38 with the press releases, 28.68 with all exhibits |

### Reported by the two reviews of 2026-12-05

The values as reported, before package 001. The table above gives the measured ones.

From the idea paper (Claude in chat, with its own requests to the SEC's full-text search):

- Search for "artificial intelligence" in 8-K filings filed from 1 to 30 November 2026: 754 documents in 637 filings, on 19 filing days.
- 71 of the 637 filings carry item 1.01, between 2 and 8 on each of the 19 days.
- The keyword misses deals. Of five known 8-K filings with a deal from that month, the search found three by the keyword and two only by the company name.
- A request for the full text of a filing was refused with status 403 when it carried no contact string.
- The SEC allows up to ten requests per second and asks for a contact string with a name and an e-mail address in every request (read on the SEC's page "Accessing EDGAR Data").

From the second review (Claude in chat, own requests):

- The 637 filings split into: 71 with item 1.01, 153 without 1.01 and without 2.02 but with 7.01 or 8.01, 395 with 2.02 (quarterly results) and without 1.01, 18 others.
- Large deals outside item 1.01: Oracle's 8-K of 2025-06-30 carries only item 7.01 and does not name the customer (accession number 0001193125-25-152035). No 8-K from Amazon or from Broadcom names OpenAI. Nvidia filed no 8-K for its letter of intent with OpenAI of September 2025.
- A large deal under item 1.01: AMD and OpenAI, 8-K of 2025-10-06 with items 1.01, 3.02, 7.01 and 9.01 (accession number 0001193125-25-230895).
- The review by Claude Code found the Oracle and the AMD filing on its own, through web search, with the same accession numbers.

About the ledger (second review, read on its website `https://www.regardsofwallstreet.com/data/ai-deals`):

- 64 deals as of 2026-11-27, 46 of them binding. Free to use with attribution (CC BY 4.0), as CSV and JSON.
- A deal is included when one party is listed or very large, the subject is computing capacity or a data centre, the size is at least 100 million dollars or 50 megawatts, and two independent sources exist.
- The site names no fixed rhythm, no method for finding new deals, and no open code. Some deals were added weeks after they happened.

Other lists of AI deals that the reviews found: FourWeekMBA's tracker of compute contracts (29 contracts), and the open project bubble-map (about 120 core money flows, without a date for each flow).

### From memory, not checked against the SEC's own pages

- Item 1.01 covers material agreements that are not part of a company's ordinary business. This would explain why a large cloud company files nothing when it signs a customer.
- The address behind the full-text search is not a documented interface. A daily run that depends on it can break without notice. The SEC documents its daily index files and the service at `data.sec.gov`.

### Checked in the first session of this repository

- November 2026 has 21 weekdays. Without Veterans Day (11th) and Thanksgiving (26th), 19 remain. This fits the 19 days the search found. The stock exchange is open on Veterans Day, so the 19 are filing days of the SEC and not trading days. A daily run has to follow the calendar of federal holidays.
- The arithmetic of the cost estimate in the idea paper is right: at 0.10 dollars per million tokens of input and 0.50 dollars of output, 71 filings with 8,000 tokens in and 300 out cost about 0.07 dollars, and 637 filings about 0.61 dollars. The prices match the list for the smallest current Claude model in Claude Code's reference of 2026-11-03. The 8,000 tokens are an assumption.

### Not measured in package 001

- Whether a request without a contact string is refused. Every request of this project carries one, so this was not repeated.
- How many AI deals the keyword misses among the 779 filings with item 1.01. Only the 71 with the keyword were labelled.
- Any month other than November 2026.

The full list is in the section "Not measured" of `docs/source-check.md`.

Cloud sessions of this project run in the cloud environment "ai-money-map". Since 2026-12-05 it can reach the three SEC hosts and the ledger's website. Q approved the change to its network settings for package 001. Since 2026-12-07 it can also reach `qmalikgh.github.io`, the project's own page, approved by Q for package 006.
