# Handover: package 014 "Database"

State on 2026-12-13. This file holds the plan Q approved together with `specs/014-database.md`, and the state of each step, so that a new session can go on where the last one stopped. It is deleted when the package is done.

The work happens on the branch `claude/keen-davinci-xttcay`, unless Q names another one. Every commit message starts with `014:`.

## The plan

Approved by Q on 2026-12-13, with the spec and its decisions, in one "yes". The plan may change when a better way shows up; the spec does not change without Q.

### New files

| File | What it does |
|---|---|
| `database/migrations/001_tables.sql` | The 18 tables of the spec: columns as in the files, a type for each, primary keys, foreign keys, Row Level Security without a policy |
| `database/tables.py` | The same tables for Python: names, columns, keys, types. A test checks it against the migration |
| `database/store.py` | The one place through which programs read and write tables. Two kinds: Supabase's REST interface over HTTPS with `urllib`, and a folder of CSV files for the tests and the copy |
| `database/load.py` | Writes the rows of the 19 files and the notes of waiting batches into the tables, once |
| `database/export.py` | Writes every table into `data/`, one CSV file per table |
| `database/check.py` | One line per rule: the tables against the migrations, Row Level Security, the load, the copy against the database, no key in the repository, no contact string or e-mail address in a table |
| `tests/test_database.py` | The store, paging, the lock, putting tables back, no key in the repository, the page from `data/` |
| `docs/database.md` | The results: what moved, the load, the checks |
| `data/*.csv` | The copy, 18 files, written by the export |

### Changed files

Each reads and writes through the store instead of a file.

- `collector/files.py`, `collector/collect.py`
- `extraction/files.py`, `extraction/answer.py`, `extraction/report.py`, `extraction/check.py`
- `fields/files.py`, `fields/answer.py`, `fields/check.py`, `fields/report.py`
- `deals/files.py`, `deals/group.py`, `deals/companies.py`, `deals/check.py`
- `earlier/files.py`, `earlier/check.py`, `earlier/report.py`
- `sources/check.py`, `sources/report.py`, `fresh_sample/check.py`, where they read one of the 19 files
- `source_check/sec_client.py`: the request log goes into the table `sec_requests`, and the gap and the memory of a refusal come from it
- `daily/files.py`, `daily/run.py` (the lock, putting the tables back after a failed check, the copy), `daily/commit.py` (it commits only `data/`, `page/site/` and `docs/extraction-numbers.md`), `daily/check.py`
- `page/build.py`, `page/check.py`, `page/check_design.py`, `page/map.py`, `page/overview.py`, `page/earlier.py`
- `.github/workflows/daily.yml`: the secrets `SUPABASE_URL` and `SUPABASE_SECRET_KEY` for the step "Run the chain" only
- `.env.example`
- The tests that build folders of CSV files today, about 15: `test_collector`, `test_extraction`, `test_fields*`, `test_deals`, `test_daily`, `test_page`, `test_design`, `test_sec_client`, `test_fresh_sample`, `test_earlier`, `test_sources`, `test_names`
- `CLAUDE.md` (Stack, Layout, Data rules, Personal data, Git, Commands), `README.md`, `docs/roadmap.md`, `docs/walkthrough.md`, `docs/schedule.md`, and the links to the 19 files in nine documents

### Deleted files

The 19 files of the spec's table "The tables, and the files they replace", in the last step.

### Steps

| Step | What | State |
|---|---|---|
| 0 | The approval committed. "Where we stand" brought up to date (013 on `main`), the status lines of specs 009 to 011 and 013, this file | done on 2026-12-13 |
| 1 | Claude creates the project "ai-money-wire" (free plan, eu-central-1) through the Supabase connector. Q creates three secret keys in the dashboard (local, GitHub, cloud) and stores them: the GitHub secrets `SUPABASE_SECRET_KEY` and `SUPABASE_URL`, the form for the cloud environment, his `.env`. Claude asks for the host and the key of the cloud environment with its tools, and first sends one request from the cloud session. If it does not get through, Claude stops and asks Q | done on 2026-12-13: the project exists, Q stored the keys, and a request from the cloud session got status 200 |
| 2 | The migration, `database/tables.py`, the store, and their tests | done on 2026-12-13: the migration is applied (18 tables, Row Level Security on each, the security advisor reports only "RLS enabled, no policy" as information), 33 tests in `tests/test_database.py`, and a trial of the store against the real database passed every line (below). The tables are empty again |
| 3 | The programs, one link of the chain after the other: Collector, answers, fields, deals, the request log, the daily run, the page, the numbers files and the check programs. After each link every test passes | done on 2026-12-13: every program reads and writes through the store, 773 tests and the linter pass, a test finds no program that names one of the 19 files (below) |
| 4 | `database/check.py`, a trial load, the page built from the database and compared byte for byte, a rehearsal `daily.run hand` in the cloud session | done on 2026-12-13 (below). The database still holds the trial load and the rows of the rehearsal; the copy in `data/` was put back to the commit, so `database.check` reports rule 6 until step 6 |
| 5 | The documents | done on 2026-12-13: `CLAUDE.md`, `README.md`, `docs/walkthrough.md` (1,498 of its 1,500 words), `docs/schedule.md`, `docs/roadmap.md`, `docs/deals.md`, `docs/sources.md`, `docs/extraction.md`, `.env.example`, and `docs/database.md` with the trial. No document links to one of the 19 files: they were only named, and the names in the present tense now name the table. Two sentences about the past in `docs/schedule.md` keep the old names. In step 6, `docs/database.md` gets the numbers of the final load and the roadmap its row |
| 6 | Right before the pull request: merge `main`, empty the tables, load afresh from the files on `main`, compare, write the copy and commit it (the commit of the load: it holds the files and the copy, criterion 3), run every check, delete the 19 files in the next commit. Then the rehearsal of criterion 7, `daily.run hand`, and its row in `data/` committed. Check with `gh api` that no daily run is queued or in progress before telling Q the pull request can be merged | done on 2026-12-13: the tables emptied and loaded from the files of `main` (13,227 rows, no new commit on `main`), the copy unchanged, so `99a3535` is the commit of the load; `9fbae2c` deleted the 19 files; every check as in step 4, `earlier.check` now without "FAILED"; the rehearsal `daily-20261213T195739Z` ended as "nothing new", its row committed in `6ebd151`. If a daily run commits to `main` before the merge, this step is done again |
| 7 | After the merge: the first run on GitHub. Claude reads its row in `data/daily_runs.csv` and compares the page on the web with the committed file | open |

### How it is checked

`.venv/bin/pytest`, `.venv/bin/ruff check . && .venv/bin/ruff format --check .`, `python -m database.check`, `python -m page.check`, `deals.check`, `extraction.check`, `fresh_sample.check`, `daily.check`, the comparison byte for byte, and the row of the rehearsal.

## Facts for the work

- **The network of a cloud session.** It reaches the internet only through a proxy for HTTPS. A direct PostgreSQL connection does not pass. Supabase's REST interface does, once the project's host is allowed. A key saved as a network secret is put into each request to that host by the proxy. A program then sends a stand-in value in the header, which the proxy replaces.
- **The keys.** Supabase's new secret keys start with `sb_secret_` and go in the header `apikey` only. Sent in `Authorization: Bearer` too, they are refused as "Invalid JWT". The old keys `anon` and `service_role` stop working at the end of 2026; do not use them. A project can have several secret keys, so each place gets its own.
- **The free plan.** 500 MB, then the database can only be read. A project with little activity over seven days is paused; Supabase warns Q by e-mail about a week before, and it is resumed in the dashboard. Backups cannot be downloaded: the copy in `data/` is the backup.
- **The REST interface** returns a limited number of rows per request. The store pages through every table. Check the limit of the project in its API settings.
- **The connector** reaches Q's whole Supabase account. Touch only the project "ai-money-wire".
- **No personal data.** The database gets the data the public repository holds today. The contact string, an e-mail address and the legal notice never go into a table (criterion 16).
- **The daily run on `main`** keeps writing to the files while the package is built, if it starts. That is why the load happens right before the merge (step 6).
- **T12.** On 2026-12-13 GitHub's schedule started no run. If T12 fails after 2026-12-19, the timer is built in this Supabase project, in a package of its own.

- **Access, as set up in step 1.** Q created three secret keys in the dashboard: `github`, `cloud` and `local`. He stored `github` as the GitHub secret `SUPABASE_SECRET_KEY` and the address as the GitHub secret `SUPABASE_URL`. A cloud session cannot list GitHub's secrets (GitHub answers 403), so the first run after the merge shows whether they work. The cloud environment "ai-money-map" holds `cloud` as a network secret for the project's host, in the header `apikey`, and the address as the variable `SUPABASE_URL`, which a session receives from its next start on. A program in a cloud session sends `apikey: proxy-injected`, and the proxy puts the key in its place: `curl -H "apikey: proxy-injected" "$SUPABASE_URL/rest/v1/"` answered 200 on 2026-12-13.

## What step 2 settled

- **The order of the rows.** A program gets the rows in the order the files had. Where a file was sorted by its own columns, `database/tables.py` names them (`order`), and the store sorts by them as text, as the programs did. Where a file kept the order of writing (the run logs, the name checks, the request logs, and the companies, whose first row of a key gives the name the page shows), the table has a column `id` that numbers the rows, and the copy in `data/` leaves it out. Checked on the files: each is sorted as `tables.py` says.
- **Values as text.** `tables.text_of` turns every value into the text of the files. Whole numbers, days and texts come back unchanged. A time comes back in UTC to the millisecond, as the SEC client writes it. A decimal that is whole loses its point: four costs in the files are "0.0" and become "0", the same value. "8.6e-05" stays "8.6e-05". A reader that compares the copy with the files compares decimals as numbers.
- **No deleting through foreign keys.** A filing or a deal that another row names cannot be deleted. A run that tries fails, instead of losing answers. `replace` takes several tables at once: it deletes children first and writes parents first.
- **`replace` sends only what changed.** A table in writing order is emptied and written anew when its rows would come out in another order.
- **The trial against the real database** (a script in the scratchpad, not committed): every table empty; companies with commas, quotes, brackets, a backslash and umlauts in their names written, deleted by name and written anew in another order; filings and answers with a key of three columns; a filing that an answer names refused; decimals; a note as JSON; 2,500 request rows read in three pages, in order, to the millisecond; the lock taken, refused, taken when older than six hours, and released only by its holder. Then the tables were emptied with `truncate ... restart identity`.
- **Not yet tried:** that a publishable key gets no row (criterion 2). In a cloud session the proxy may put the secret key into every request to the host, so `database.check` may have to leave this line "not checked" there; on GitHub it can be checked.
- **`SUPABASE_URL`** is set in a cloud session since the restart of 2026-12-13. Programs import from the repository root: run them as `python -m ...`, or with `PYTHONPATH=.` for a script outside it.

## What step 3 settled

- **How a program reaches the tables.** A function of a package takes `store` as its argument and never opens the database itself. A `main` gets it with `open_store()` from `database/store.py`, which raises `StoreError` without `SUPABASE_URL`; a `main` that writes holds the lock with `holding_lock(store, program)`. A check program prints `database: <problem> ... FAILED` when it cannot reach the database.
- **The tests never reach the database.** They use `FolderStore` on a folder of the test, through `database(world)` in `tests/test_extraction.py`, or `COPY`, the copy in `data/`. The fixture `no_database` in `tests/conftest.py` deletes `SUPABASE_URL` and `SUPABASE_SECRET_KEY` for every test: before it, a test that called a check's `main` read the real database in a cloud session. A test that calls a check's `main` replaces its `open_store` with `lambda: COPY`.
- **The copy in `data/`** is written by `database.export.export(store, folder)`. The daily run writes it before its checks, so they read what the run wrote, and again at its end. To write it afresh from the files: `rm -r data && .venv/bin/python -m database.load data`.
- **The request log.** `requests_of(store, programs)` in `source_check/sec_client.py` gives the rows of `sec_requests` whose run starts with one of the programs and a hyphen. The closed measurements keep their `requests.csv`, which the SEC client still reads for the gap and a refusal; the monthly logs are no longer read.
- **The daily run** takes the lock first and ends as "busy" when another program holds it. A failed check puts back the tables and the notes of waiting batches as they were, and the built files, `page/site/earlier.html` included. `daily/commit.py` commits only `data/`, `page/site/` and `docs/extraction-numbers.md`; `daily.check` accepts the folders of the files in runs before spec 014.
- **The numbers files** come out byte for byte, apart from the sentences that named a moved file: `docs/earlier-numbers.md`, `docs/fresh-sample-numbers.md`, `docs/sources-numbers.md` and `docs/fields-numbers.md` now name the table. No number changed. Criterion 5 asks for byte for byte; Q hears of it in the summary.
- **Found on the way:** `sources/backfill.py` did not give the daily run's chain its client for the deals, which it needs; fixed.
- **Until step 6** the check of package 010 reports `earlier/data/deals.csv` as a file it does not know: the file leaves with the others.

## What step 4 found

- **The trial load** wrote the 13,227 rows of the 19 files in 27 seconds. `database.check` then printed "ok" on every line but one: the line of the publishable key is "not checked" in a cloud session, because the network sends the secret key in place of any key (a wrong key got status 200).
- **Criterion 2, through the connector instead:** every one of the 18 tables has Row Level Security on and no policy, the role `anon` sees 0 of the 13,227 rows, and the security advisor reports only "RLS enabled, no policy" (18 times, level INFO).
- **Criterion 5:** `page.build` and the five programs of the numbers files, run against the database, changed no file. `page.check`, `deals.check`, `extraction.check`, `fresh_sample.check` and `daily.check` printed no "FAILED" (`extraction.check` one "not checked": the cuts are not in the cache of a new session). Of the other checks, `earlier.check` reports `earlier/data/deals.csv` until step 6, and `sources.check` the 4.58 of 4 dollars that the status of spec 011 already names.
- **The rehearsal** `daily-20261213T194324Z` ended as "nothing new": 1 request to the SEC, 0 dollars, every check of the run "ok", and afterwards the copy matched the database (13,231 rows). Its row is gone with the load of step 6; the rehearsal of criterion 7 follows that load.

## Supabase project

Created by Claude through the Supabase connector on 2026-12-13: "ai-money-wire", in Q's only organization ("qmalikGH's Org", free plan), region eu-central-1 (Frankfurt), PostgreSQL 17. Its address is not written into the repository: it stands in `SUPABASE_URL` (GitHub secret, variable of the cloud environment, Q's `.env`), and the connector finds the project by its name.
