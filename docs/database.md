# The database

Results of package 014, `specs/014-database.md`. State on 2026-12-13: the package is on `main` (pull request 11 of `ai-money-wire`). The data was loaded from the files of `main`, the 19 files are deleted, and a rehearsal in a cloud session and a run on GitHub read and wrote the database.

## What moved

The data the daily run reads and writes lives in a PostgreSQL database at Supabase: the project "ai-money-wire", free plan, in Frankfurt (eu-central-1). Its 18 tables replace 19 CSV files and the notes of waiting batches. At the load they held 13,227 rows.

| Table | Rows at the load | Until spec 014 |
|---|---|---|
| `filings` | 3,054 | `collector/data/filings-2026-12.csv` |
| `listed_days` | 9 | `collector/data/listed-days.csv` |
| `collector_runs` | 47 | `collector/data/runs.csv` |
| `answers` | 3,038 | `extraction/data/answers-2026-12.csv` |
| `answer_runs` | 26 | `extraction/data/runs.csv` |
| `name_checks` | 40 | `extraction/data/name-checks.csv` |
| `pending_batches` | 0 | `extraction/data/pending-<model>-<day>.json`, one file per batch |
| `fields` | 58 | `fields/data/fields-2026-12.csv` |
| `field_runs` | 8 | `fields/data/runs.csv` |
| `field_name_checks` | 248 | `fields/data/name-checks.csv` |
| `companies` | 170 | `deals/data/companies.csv` |
| `deals` | 52 | `deals/data/deals.csv` |
| `deal_filings` | 54 | `deals/data/deal-filings.csv` |
| `earlier_names` | 72 | `deals/data/earlier-names.csv` |
| `earlier_deals` | 78 | `earlier/data/deals.csv` |
| `daily_runs` | 6 | `daily/data/runs.csv` |
| `sec_requests` | 6,267 | four request logs: `collector/data/requests-2026-12.csv`, `extraction/data/requests-2026-12.csv`, `fields/data/requests.csv`, `deals/data/requests.csv` |
| `writer` | 0 | none: the lock, one row while a program writes |

The closed measurements of packages 001 to 013 stay files next to their documents, with their own request logs.

Each table has the columns of its file, a type for each column, a primary key, and foreign keys where a row names a filing or a deal. The SQL is `database/migrations/001_tables.sql`; `database/tables.py` holds the same tables for Python, and a test compares the two. Every table has Row Level Security on and no policy, so only a secret key reaches it.

Spec 015 added a 19th table, `company_floors`: the floor of each company in the AI stack, under the rule in `docs/floors.md`. Its SQL is `database/migrations/002_company_floors.sql`. It replaces no file; Claude wrote it with `python -m deals.floors place`. The same spec added `company_seats` (`003_company_seats.sql`), and spec 025 the 21st table, `exchange_rates` (`004_exchange_rates.sql`), under the rule in `docs/rates.md`.

## How the programs reach it

- Every program reads and writes through `database/store.py`, over Supabase's REST interface, with Python's standard library. A direct connection to PostgreSQL would not pass the network of a cloud session, which lets only HTTPS out.
- The address comes from `SUPABASE_URL`, the key from `SUPABASE_SECRET_KEY`. Each place has a key of its own: GitHub, the cloud environment, Q's computer. In a cloud session the network puts the key into every request to the database, and a program sends a stand-in. No file of the repository holds the address or a key.
- A program gets every value as text, as the files held it. A whole decimal loses its point: four costs of "0.0" read back as "0", the same value.
- Only one program writes at a time. The daily run takes a lock in the table `writer`, ends as "busy" when another program holds it, and takes a lock older than six hours as left over.
- After a failed check the daily run puts every table it changed back as it was, except the logs, as it did with the files.
- The SEC client writes each request into `sec_requests` and takes the gap of a second and the memory of a refusal from it, over the last 24 hours. So the rule holds across machines at once, not only after git brought the logs together.
- The tests never reach the database: they use a folder of CSV files with the same functions.

## The copy

After each run the daily run writes every table into `data/`, one CSV file per table, as the programs wrote their files, and commits it with the page. It is the backup the free plan does not offer, it keeps the history of every row in git, and it keeps the rule that every number on the page can be recomputed from the repository. A test builds the page from `data/` alone, without a key, and gets the committed page.

## The trial

On 2026-12-13, before the final load:

- `python -m database.load` wrote the 13,227 rows of the 19 files in 27 seconds.
- `python -m page.build` and the five programs that write numbers files, run against the database, changed no file: the three pages and the numbers files are byte for byte the committed ones (criterion 5).
- `page.check`, `deals.check`, `extraction.check`, `fresh_sample.check` and `daily.check` printed no "FAILED". `extraction.check` printed one "not checked": the cut texts are not in the cache of a new session.
- `python -m database.check` printed "ok" on every line but one: in a cloud session it cannot try the publishable key, because the network sends the secret key instead of any key a program sends (a key that does not exist got status 200). Checked through Supabase's connector instead: each of the 18 tables has Row Level Security on and no policy, the role `anon`, which a publishable key uses, sees 0 of the 13,227 rows, and Supabase's security advisor reports only "RLS enabled, no policy", as information, for each table (criterion 2).
- A rehearsal, `python -m daily.run hand` in the cloud session, read and wrote the database and ended as "nothing new": one request to the SEC, no dollars, every check of the run "ok". Afterwards the copy matched the database, 13,231 rows. Its rows are not kept: the final load starts from empty tables.

## The load

On 2026-12-13, right before the pull request, with no new commit on `main` since the branch had merged it:

- The tables were emptied and `python -m database.load` wrote the rows of the 19 files of `main` into them, 13,227 rows, the same as at the trial. No batch was waiting, so no note was loaded. The load sent no request to the SEC and asked no model (criterion 13).
- `python -m database.export` then wrote the copy from the database: byte for byte the copy already committed, so commit `99a3535` holds the 19 files and the copy of their rows. It is the commit of the load: the last that holds the files. `database.check` compares the two from git at any time (criterion 3).
- The next commit, `9fbae2c`, deleted the 19 files. After it every test passed, the pages and numbers files built from the database were the committed files, `page.check`, `deals.check`, `extraction.check`, `fresh_sample.check` and `daily.check` printed no "FAILED", and `database.check` printed "ok" on every line but that of the publishable key (criteria 3 to 6, 12, 16).
- The rehearsal of criterion 7, `daily-20261213T195739Z`, started by hand in the cloud session, ended as "nothing new": one request to the SEC, no dollars, every check of the run "ok". Its row stands in the table `daily_runs` and in `data/daily_runs.csv`, committed in `6ebd151`.

## The first runs on GitHub

On 2026-12-13, after Q merged pull request 11, he started the workflow "Daily run" by hand:

- **The first run failed at the database.** Its first request, the lock, got status 401 and "Invalid API key" from Supabase. Supabase's log of that request shows the first characters of the key it got: "github", the name of the key in Supabase's dashboard, where the key itself begins with `sb_secret_`. So the GitHub secret `SUPABASE_SECRET_KEY` held the name and not the key. The run ended there and showed as failed on GitHub. It sent no request to the SEC, asked no model and committed nothing: `sec_requests` has no row from it. This is criterion 10 outside a test.
- **Q stored the key in the secret, and the second run**, `daily-20261213T201630Z`, read and wrote the database and ended as "nothing new": 1 request to the SEC, 0 dollars, every check of the run "ok". Its commit `88359e5` on `main` holds its rows in `data/collector_runs.csv`, `data/daily_runs.csv` and `data/sec_requests.csv`, and carries GitHub's no-reply address. The page did not change, so the run did not start "Page" (criterion 7).
- **In GitHub's log of both runs**, the four secrets of the step show only as `***`. Neither log holds `sb_secret_`, `sb_publishable_`, the address of the database or an e-mail address (criterion 12).
- **Afterwards** `database.check` printed "ok" on every line but that of the publishable key: the copy in `data/` matched the database, 13,235 rows (criterion 6). The page, the page "Earlier deals" and the privacy notice on the web were the committed files byte for byte.

## What changed on the way

- **Four numbers files changed in sentences, not in numbers.** `docs/earlier-numbers.md`, `docs/fresh-sample-numbers.md`, `docs/sources-numbers.md` and `docs/fields-numbers.md` named a moved file in a sentence; they name its table now. Criterion 5 asks for these files byte for byte: they are, from the files on the branch, but not against `main` before the package.
- **A bug in the back-fill of package 011.** `sources/backfill.py` did not give the chain its client for the deals, which it needs. Fixed.
- **Tests that reached the real database.** Before the package's tests guarded against it, a test that ran a check program's `main` read the real database in a cloud session, where the address is set. Every test now runs without the address and the key.
- **The monthly request logs** are no longer read by the SEC client: their rows are in `sec_requests`.

## Not measured yet

- Whether a publishable key gets no row, tried with the key itself over the REST interface (criterion 2). The check does that where `SUPABASE_PUBLISHABLE_KEY` is set outside a cloud session.
- A run on GitHub that writes new rows: the run of 2026-12-13 found no new filing day.
- The free plan pauses a project with little activity over seven days. The daily run writes twice a day, which should count as activity. Not seen yet.

## Personal data

The database gets the data the public repository held: facts about companies, no personal data. `python -m database.check` searches every value of every table for the SEC contact string and for anything that looks like an e-mail address, and names only where it found one. At the trial it searched 114,906 values and found none. The program that runs the chain does not receive the secret `LEGAL_NOTICE`. While the database holds no personal data, no data processing agreement with Supabase is needed; a package that brings personal data into it signs one first (spec 014, "Other decisions"). Frankfurt keeps the data in the EU.
