# AI Money Wire

A pipeline that reads companies' mandatory SEC filings on every filing day, uses a language model to extract who commits how much money to whom in the AI boom, measures its own accuracy, and publishes every entry with a link to its source.

The name was decided in spec 005. Until then the project was called AI Money Map, which stays the name of its private repository.

The owner, Q, is building this as a portfolio project. Claude writes the specs, the code and the tests. Q's part is the review: he approves every spec, reads every change and makes every decision. Work in a way that makes that review easy.

## How we work

1. Every change starts from a spec in `specs/`. If there is no spec, or the spec is unclear, ask before doing anything.
   The one exception, decided by Q on 2026-12-14: the design of the page needs no spec. Q set spec 015 aside for it and decides the design from previews. The rules in `docs/design.md`, "Rules that stay", still hold, and a change that touches security, privacy or the data needs a spec as before.
2. Plan first. Name the files you will touch, the approach, and how the result will be checked. The plan comes in the same message as the spec, and Q's one "yes" approves both. Wait for it before editing.
3. One work package = one branch. Since 2026-12-12 a package may hold several parts that belong together, for example reading a field and measuring it ("How the packages are cut" in `docs/roadmap.md`). What stays apart: a measurement and the work that builds on its result, and a threshold is always decided before its measurement.
4. Build only what the spec asks for. Put other ideas in the summary of the change, not in the code.
5. Prefer the simplest solution that meets the acceptance criteria. Readability beats cleverness: Q must be able to follow every line when he reviews it.
6. Ask before adding a dependency, a service or a tool. Give the reason and one alternative.
7. Every package ends with a check that anyone can run again (a test or a command). You run it and show its output, and GitHub runs the tests on every push. Q looks at the results in the browser. Ask him to run something on his own machine only when nothing else works, and then name the folder and the exact command.
8. Never commit secrets or contact details. Keys, the SEC contact string and the legal notice live in `.env` locally and in GitHub Secrets, keys and the contact string also in the settings of the cloud environment. Keep `.env.example` up to date.

## Who does what

- Claude drafts specs, writes code and tests, runs the checks, and reports the results, including the ones that failed.
- Q approves specs, reviews changes, and makes every choice listed under "Decisions needed" in a spec. Nothing listed there gets decided by writing code. Since 2026-12-12 Claude enters the recommended choice for each decision into the draft and shows Q all of them in one short list. Q says "yes" once, or names the one he wants otherwise. Since 2026-12-13, a decision whose recommended choice goes against a plan or wish Q stated earlier says so in its own row: spec 003 recommended files while Q had planned a database, and with one "yes" for all decisions nobody noticed until package 013.
- Claude labels the filings of the labelled set under the rule in `docs/ai-deal-rule.md`, which Q decides. Q labelled 15 of them, in package 001 and without seeing Claude's labels. The numbers file of the labelled set compares the two. These 15 showed where the rule was unclear. They do not show that Claude's labels are right: apart from the five examples written into the rule, each of them is "no" on both sides (`docs/labelled-set.md`, "Not measured").
- Q labelled the fresh sample of package 007: 40 filings of December, without seeing the model's answers, and a second time where he and the model differed. Both labels are in `fresh_sample/data/labels_q.csv`, and a label that is committed is never changed. The page shows his label next to the model's and calls him "a person".
- Every change comes with a short summary: what was built, how it was checked, open questions, and the order in which to read the files.
- Claude writes to Q in German, with "du", in a few short sentences: about results and what he has to decide, not about the rules in this file. One question per message, as a plain question with the options. The decisions of a spec come together in one list, with the recommended choice in each row. Where a decision refers to a document, quote the passage and name the file and its section heading, never a line number. Say plainly when nothing is needed from him.
- At the end of every package, Claude updates the section "Where we stand" in `docs/roadmap.md`, so Q can see at any time where the project is and what comes next. Claude also brings this file up to date wherever it no longer matches the project.
- At the start of every session, Claude reads the log of the daily run on `main`, `data/daily_runs.csv` (the copy of the table `daily_runs`), and tells Q if a run failed or the schedule rests. Nothing else reports a failed run.

## Git

- Never commit to `main`. This holds for Q and for Claude. The one exception is the daily run (spec 008): its workflow commits the copy of the tables in `data/`, the numbers file and the page to `main`, never code, with a message that starts with `run:`.
- One branch per package. A cloud session is given its branch name. If Q names another branch, that one is used. The package number goes at the start of each commit message, for example `001: count November filings`.
- Small commits with messages that say what changed and why.
- At the start of a session, run `git fetch` and `git branch -r`. Another session may have pushed work that `main` lacks, as the review of spec 002 did on 2026-12-06. Ask Q before building on it or leaving it out.
- A package reaches `main` through a pull request. Claude pushes the branch. Q reads the files or the changes, then opens and merges the pull request, or tells Claude to open it.
- The daily run adds data to `main` every day. Before a pull request, Claude merges `main` into the branch, rebuilds the numbers file and the page, and runs the checks again.
- Q merges a pull request only while no daily run is active: in the tab "Actions", the workflow "Daily run" shows no run that is queued or in progress (decided on 2026-12-12). A merge during a run makes the run push nothing, and the next run does its work again and pays the model again. Before Claude tells Q that a pull request can be merged, it checks with `gh api` that no run of "Daily run" is queued or in progress.
- The project lives in the public repository `ai-money-wire`. Its history up to package 005 is a copy of the private repository `AI-Money-Map`, which stays unchanged as the archive, with the pull requests up to package 005.
- GitHub runs the tests and the linter on every push (the workflow "Checks"). On every push to `main` it also builds the start page and publishes it with the committed pages (the workflow "Page"). A pull request shows the result of the checks for its newest commit. A push of the daily run starts no workflow: the run tests its own files before it commits, and it starts "Page" itself when the page changed.
- Commits made in GitHub's web editor carry the e-mail address of Q's account, unless "Keep my email addresses private" is on in GitHub's settings. It has been on since 2026-12-06. Before Claude pushes, it checks the author and committer of every new commit, and tells Q if one carries a personal address.
- A schedule in a workflow file runs only from `main`, and its times are in UTC. Times in this project are given in UTC.
- In the repository `AI-Money-Map`, GitHub's own schedule started no run: 0 of 6 in package 001, on 2026-12-06, also after Q rewrote the cron line and switched the workflow off and on. A run that has to start on time gets its start from outside GitHub, through GitHub's API (`workflow_dispatch`). Before relying on a schedule, check with `gh api` that its runs started. The access of a cloud session to GitHub reads runs and starts none: on 2026-12-12 GitHub answered its `workflow_dispatch` with 403, and Q clicked "Run workflow". Package 008 tests GitHub's schedule again, in the public repository (T12 in `docs/schedule.md`).

## Data rules

- Every published row links to the filing it came from. One exception, decided by Q in spec 010: the page "Earlier deals" (`page/site/earlier.html`) shows deals from before 2026-12-01 as two public lists record them, each linked to its list. Its text says so, and that only a sample of 20 of them was checked against a filing.
- Every extracted value comes with a quote. A program checks that the quote appears word for word in the filing text.
- Every number shown on the page can be recomputed from files in this repository. The data of the daily run lives in the database (spec 014); `data/` holds a copy of every table, written after each run and committed with the page, and the page can be built from it without a key.
- A filing is not a deal. One deal can appear in several filings. The data keeps the two apart. The table `deal_filings` says which filing belongs to which deal, under the rule of spec 012.
- Every company has one key and one name on the page, from the SEC's number where there is one (spec 012). The table `companies` says which name stands for which key. A name it does not know stands as a company of its own until Claude puts it under its group.
- The page shows what the filings say. It does not judge whether the AI boom is a money circle. The rules that decide what counts as an AI deal are written down and public.

## Talking to the SEC

The SEC's rules for automated access, as Q listed them on 2026-12-05, and how this project keeps each of them.

- **Say who is asking.** Every request carries the contact string from the environment variable `SEC_USER_AGENT` in its `User-Agent` header: a name and an e-mail address. A program that finds the variable empty, or with a line break in it, sends nothing. The string is never written to a file or a log.
- **Stay far below the limit.** The SEC allows ten requests per second in total, across all machines of one user. Each of our programs sends at most one request per second, counted across all SEC hosts. A run waits a second after the last request in the table `sec_requests` and in any request log file of the project, so two runs started one right after the other keep the gap too, whichever programs they are. At most two of our programs fetch at the same time, for example a scheduled run and a cloud session.
- **Fetch only what is needed.** A program fetches the filings a spec names and nothing else. It works through a list and does not follow links. What was fetched is cached, and nothing is fetched twice in one run.
- **Structured sources first.** Where the SEC's index files or the JSON service at `data.sec.gov` hold the answer, use them and do not read pages. The full-text search is not a documented interface. Use it only where a spec names it. The Collector lists a day from the daily index sorted by company name, `company.YYYYMMDD.idx`. Since 2026-12-07 it is the only daily index the SEC puts out for a day, decided by Q on 2026-12-12.
- **On a refusal, back off.** On a 403 or 429 from the SEC: stop, wait ten minutes, continue at half speed. On a second one, end the run. A refusal is remembered for 24 hours, through the table `sec_requests` and the request logs: a run that starts in that time waits until ten minutes after the refusal, runs at half speed, and ends at its first refusal. Decided in spec 006.

## Personal data

Filings are public, but they contain names of people, and some contain contact details. On 2026-12-05 Q asked that storing and keeping data follows privacy law such as the GDPR. This project does that by keeping personal data out:

- The project stores and publishes facts about companies, not about people.
- No name and no contact detail of a person goes into a stored field, a quote, a log or the page, except in the legal notice (below). If a party to a deal is a private person, the data says "an individual".
- The one exception, decided by Q in spec 005: the legal notice of the page names the person who publishes it. Its text is the secret `LEGAL_NOTICE` of the repository that publishes the page. The workflow `.github/workflows/page.yml` writes it into `page/site/legal.html` when it publishes, and git ignores that file. The text is never committed, never printed and never written to a log.
- Before a quote of a filing day is stored, a program asks the model whether it names a person (`extraction/names.py`, spec 008). A quote that does, or for which no clear answer came, is not stored. No person reads a quote before it is published, and the privacy notice of the page says so.
- The database at Supabase (spec 014) holds the same data as the repository: facts about companies, no personal data. `database.check` searches every value of every table for the SEC contact string and for e-mail addresses. No program that writes to the database receives `LEGAL_NOTICE`. While the database holds no personal data, no data processing agreement with Supabase is needed; a package that brings personal data into it signs one first (spec 014).
- The full text of a filing is never committed and never published. Fetched files live in a cache outside git and are deleted when the package that needed them is done. On GitHub the cache is gone with the machine of the run.
- If a later package needs personal data after all, its spec says which data, why, where it is stored and when it is deleted. Q decides.

## Stack

- Python for collecting, extracting and measuring
- Checks and the daily run: GitHub Actions. The workflow `.github/workflows/daily.yml` starts the chain at 07:23 and 13:23 UTC (spec 008, results in `docs/schedule.md`). If GitHub's own schedule fails T12, a timer outside GitHub starts it
- Storage: the data the daily run reads and writes lives in PostgreSQL at Supabase, decided in spec 014: the project "ai-money-wire", free plan, in Frankfurt (eu-central-1), 20 tables with Row Level Security and no policy (18 of spec 014, and `company_floors` and `company_seats` of spec 015). Programs reach it through its REST interface with Python's standard library, only through `database/store.py`, with the address in `SUPABASE_URL` and a secret key in `SUPABASE_SECRET_KEY`. Its address is in no file of the repository. `data/` holds a copy of every table, which is also the backup the free plan does not offer. The closed measurements of packages 001 to 013 stay files next to their documents, as decided in package 003
- Language model: Claude Haiku 5.5 through Anthropic's Batch API for the label, decided in `specs/004-extraction.md` and chosen by the measurement of package 004 (`docs/extraction.md`). Claude Sonnet 5.5 for the fields of a row, one request per filing, chosen by the measurement of package 009 (`docs/fields-and-quality.md`)
- The page: a static site in `page/site/`, written with Python's standard library and committed. GitHub Pages publishes it at `https://qmalikgh.github.io/ai-money-wire/` through `.github/workflows/page.yml`, decided in spec 005
- The published start page (spec 024): `portfolio/build.py` builds it when the workflow "Page" publishes, and writes it over `page/site/index.html` in what is published, never in the repository. So the committed `page/site/index.html` is **not** what a visitor sees. To see the page, run `python -m portfolio.build <file>` and open that file, or open the published address. One HTML file with its data, scripts and font inside, written with the standard library, with a Content Security Policy that names each script by its checksum
- The story page (spec 018), the start page until 2026-12-19 and since then a source of the published one: its data and its 3D explorer come from it, so `page/site/index.html`, `page/site/story.js` and `page/site/fonts/` must stay. One script of the site, `page/site/story.js`, that draws on a canvas without a library, and the font Inter as one file in `page/site/fonts/`, pinned in `page/vendor.csv`. How it looks and moves is in `DESIGN.md`
- The map of the report (spec 016): MapLibre GL JS 5.24.2 and pmtiles 4.5.0 as files in `page/site/vendor/`, no npm and no build step; the basemap of Protomaps from OpenStreetMap, cut to zoom 6, as one file `page/site/map/world.pmtiles`, and Noto Sans as glyph files in `page/site/map/fonts/`. `page/vendor.csv` pins every one of these files by its checksum. The map file is replaced rarely, by hand, never by the daily run (`docs/map.md`)

## Layout

A folder appears with its first file.

- `DESIGN.md` how the story page looks and moves (spec 018), which is the source of the 3D explorer on the published start page. Where it and the code differ, the code is right, and the file is corrected
- `README.md` what a visitor of the repository reads first. It holds no result number, so it cannot go out of date against the numbers files
- `LICENSE` the MIT licence for everything of ours, decided in spec 006. The copies of the ledger in `source_check/data/` and `earlier/data/`, and of the tracker in `earlier/data/`, stay under CC BY 4.0. Of the map (spec 016), `page/site/map/world.pmtiles` is under the ODbL 1.0 of OpenStreetMap, `page/site/map/fonts/` under the SIL Open Font License, and `page/site/vendor/` under the BSD 3-clause licence and, for fflate, MIT, each with its licence beside it. The font of the start page in `page/site/fonts/` is under the SIL Open Font License, and `page/geo/countries.json` (world-atlas, from Natural Earth) under the ISC licence, each with its licence beside it (spec 018)
- `specs/` one file per work package
- `docs/` roadmap and results. The section "Where we stand" in `docs/roadmap.md` says where the project is. `docs/walkthrough.md` follows one filing from the SEC to the page, in seven stops. `docs/handover.md`, while it exists, holds the state of unfinished work for the next session
- `docs/design/` the screenshots of the page and of the examples and variants of its design, of the report of 2026-12-14, and the brief of spec 015. A screenshot of another company's page is never committed
- `source_check/` the programs of package 001, with their data files in `source_check/data/`
- `source_check/cache` the fetched files. Git ignores it, and a new cloud session starts without it
- `labelled_set/` the programs of package 002, with their data files in `labelled_set/data/`. Its cache `labelled_set/cache` is ignored by git, as every cache of a package is
- `collector/` the Collector of package 003. Its data are the tables `filings`, `listed_days`, `collector_runs` and `sec_requests`. Its cache `collector/cache` is ignored by git
- `extraction/` the extraction of package 004: the instructions to the model, the programs, and in `extraction/data/` the answers of the measurement. Since package 008 also the check for names in quotes, with its instructions and its test sets. The answers of the daily run, its runs, the checks for names and the notes of waiting batches are the tables `answers`, `answer_runs`, `name_checks` and `pending_batches`. Its cache `extraction/cache` is ignored by git
- `fresh_sample/` the fresh sample of package 007: the programs that draw it, store Q's labels and count them, and in `fresh_sample/data/` the sample, Q's labels and the request log. Its cache `fresh_sample/cache` is ignored by git
- `page/` the page of package 005: the programs that build and check it, and in `page/site/` the site as it is published. Package 013 added the map (`page/map.py`), the top of the page (`page/overview.py`), the look of Q's mock-up (`page/frame.py`) and their check (`page/check_design.py`). Package 015 adds the floors and seats as the page reads them (`page/stack.py`) and the program that puts a company's seat on the map (`page/places.py`), with the reduced public lists of places and land in `page/geo/`. The report that Q asked for on 2026-12-14 (`page/dashboard.py`), the start page until package 018, is written into `page/site/report.html`, with its own script `page/site/dashboard.js`, written by hand: five pages that filter each other, and the details of each floor, company and deal (`page/details.py`). Package 016 put the page "Map" first and draws it with MapLibre: the style of the map (`page/mapstyle.py`), the reader of the map file for the checks (`page/maptiles.py`), the library in `page/site/vendor/`, the map file and its letters in `page/site/map/`, and the list of these files with their checksums (`page/vendor.csv`). Without WebGL the script draws the flat map of dots of package 015. The page of all filings, which was the start page until then, is `page/site/filings.html`. The start screen of spec 015 (the explorer) was removed on 2026-12-14. Package 018 made the story page the start page, `page/site/index.html`; since 2026-12-19 it is only the source of the published one (`portfolio/`, below): its data (`page/story_data.py`), the page (`page/story.py`), its script `page/site/story.js`, its count by code of its own (`page/check_story.py`), its font in `page/site/fonts/` and the countries of its map in `page/geo/countries.json`. Package 019 added its intro and chapter 7, its preview picture and icon (`page/site/preview.png`, `page/site/icon.svg`), and the corrections of stored fields that were checked against their filing (`page/corrections.csv`, read through `page/corrections.py`). `page/site/legal.html`, the legal notice, is written when the page is published, and git ignores it
- `portfolio/` the published start page, which Q added on 2026-12-19: the program that builds it (`build.py`), what it changes in the 3D explorer of the story page (`explorer.py`, `glass.js`, `companies.js`, `explorer.css`), its page, look and script (`template.html`, `style.css`, `app.js`), and the test in a browser, which is run by hand (`smoke.py`). `tests/test_portfolio.py` builds the page and counts its numbers again (spec 024)
- `fields/` the fields of package 009: the instructions for the fields and for the check of the other party's name, the programs, the check of the package, and in `fields/data/` the reference, the test sets and the answers of the measurements. The fields of the rows of the page and their logs are the tables `fields`, `field_runs` and `field_name_checks`. Its cache `fields/cache` is ignored by git
- `earlier/` the earlier deals of package 010: the programs that copy the two public lists, merge them, draw the sample, record its check and write `docs/earlier-numbers.md`, the check of the package, and in `earlier/data/` the copies of the lists, the sample with its check and the request log. The merged deals are the table `earlier_deals`. Its cache `earlier/cache` is ignored by git
- `sources/` the two new forms of package 011: the filter of the 10-Q and of the long 6-K, the measurements T18 and T19, the back-fill, the reading list with Claude's labels, the re-cut of the long 6-Ks, the program that writes `docs/sources-numbers.md`, the check of the package, and in `sources/data/` their data files and the request log. Its cache `sources/cache` is ignored by git
- `deals/` the deals and company names of package 012: the programs that give each company its key and put the rows of the page into deals, and the check of the package. Its data are the tables `companies`, `earlier_names`, `deals` and `deal_filings`. Since package 015 also the program that writes Claude's placements of the companies on the floors of the AI stack, under the rule in `docs/floors.md`, into the table `company_floors`, and the program that fetches the seat of each company from the SEC or writes Claude's, under the rule in `docs/seats.md`, into the table `company_seats` (`deals/seats.py`). Its cache `deals/cache` is ignored by git
- `daily/` the daily run of package 008: the program that runs the chain, the program that commits for the workflow, and the check of the package. Its log is the table `daily_runs`
- `database/` the database of package 014: the tables in `database/migrations/`, the same tables for Python, the store through which every program reads and writes, the load of the files, the copy and the check
- `data/` the copy of every table of the database, one CSV file each, written by `database/export.py` after each run
- `tests/`, and in `tests/story/` the tests of the start page's script, which run in Node in the workflow "Checks" (spec 018)
- `.github/workflows/` the checks on every push, the publishing of the page, and the daily run

## Conventions

- Code, comments, commits and docs are in English.
- Every collector validates what it receives, is safe to run twice, and writes one log entry per run.
- A check program prints one line per rule. A line ends in "ok" or "FAILED", and in "not checked" when it could check nothing, for example because a cache is gone. A line that was not checked does not fail the program.
- A spec that was merged with a criterion not checked or not met says so in its status line (`specs/README.md`, "Life of a spec").

## Commands

Run from the repository root. The code runs on Python 3.13 and newer.

- Setup: `python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt`
- Test: `.venv/bin/pytest`
- Lint: `.venv/bin/ruff check . && .venv/bin/ruff format --check .`
- Build the page, after a change to the data or to `page/`: `.venv/bin/python -m page.build`. It reads the database. The tests fail while a committed page differs from what the build writes from the copy in `data/`
- Build the published start page into a file, to look at it: `.venv/bin/python -m portfolio.build <file>`, with a file outside `page/site/`. It needs no database. Try it in a browser: `python -m portfolio.smoke`, where Playwright for Python is installed
- Check the database: `.venv/bin/python -m database.check`. Write the copy of its tables into `data/`: `.venv/bin/python -m database.export`. Both need `SUPABASE_URL` and a key
- The daily run, as the workflow starts it: `.venv/bin/python -m daily.run hand`. It needs the SEC contact string, the key for the model and the database's address and key, sends requests to the SEC and pays the model
