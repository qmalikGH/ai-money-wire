# 014 Database

Status: done, criterion 2 checked in the database and not with a request: the role `anon` of the publishable key sees no row of any table, but no request with the publishable key was sent, because the network of a cloud session puts its secret key into every request to the database

## Goal

The data the daily run reads and writes live in a PostgreSQL database at Supabase, and every program of the run reads and writes them there, not in CSV files. Everything built from the data is byte for byte what it is today, and a copy of every table in the repository keeps every number recomputable from files.

## Context

On 2026-12-13, after a first look at package 013, Q named four things that bother him: the page is plain, it looks like a weak copy of an existing money map, the small companies of the filings are not on the map, and "we still store everything in a CSV". He said he had expected a real database all along. Spec 003 had offered two ways to store the data: files in the repository (recommended) or a database in Supabase, which was Q's plan at the time, since he had chosen Supabase for the timer on 2026-12-06. With Q's "yes" the files were chosen, and Claude did not point out that this went against Q's plan. This package moves the data into a database. Q's three points on the design follow in the package "Design, second round" ("What this package holds" under "Decisions needed").

What Claude found, without a request to the SEC and without the model:

| Finding | From |
|---|---|
| The daily run reads and writes 19 CSV files in six folders: 13,227 rows, 1.9 MB. The largest are the request logs (6,267 rows), the filings (3,054) and the answers (3,038) | the files on `main` at commit 6c9dc8d |
| The 1.9 MB hold the first twelve days of December and the logs since 2026-12-06. At this pace a year adds about 50 MB. The free plan allows 500 MB, and a new project uses 40 to 60 MB for itself | the same files, Supabase's documentation |
| The other data files, about 50, are the measurements of packages 001 to 013. They are closed: no program changes them, and each belongs to a results document. The page reads some of them, for example Q's labels of the fresh sample | `*/data/` |
| A cloud session reaches the internet only through a proxy for HTTPS. A direct connection to PostgreSQL is not HTTPS, so it does not pass. Supabase answers over HTTPS too, through its REST interface. That works from a cloud session, from GitHub and from Q's computer, with Python's standard library | the description of the proxy in the cloud session, Supabase's documentation |
| On the free plan Supabase pauses a project that shows little activity over seven days. It sends a warning by e-mail about a week before, and a paused project can be resumed in the dashboard within 90 days. A database above 500 MB can only be read. Backups cannot be downloaded on the free plan | Supabase's documentation, read through the Supabase connector on 2026-12-13 |
| Supabase's old keys (`anon`, `service_role`) work until the end of 2026. The new keys are publishable keys and secret keys (`sb_secret_…`), sent in the header `apikey`, and a project can have several of each. A table without Row Level Security can be read and changed with the publishable key | the same |
| Q's Supabase account has no project for AI Money Wire yet | the Supabase connector |
| The 19 files hold no e-mail address, and the request logs have no column for the contact string. Quotes and the other party's name pass the check for names before they are stored. So the database gets the same data the public repository holds today: facts about companies, no personal data | the files, `CLAUDE.md` ("Personal data") |
| A project in a specific EU region, such as Frankfurt, keeps its database in that region. The general choice "Europe" also includes London and Zurich. Supabase offers a data processing agreement (DPA) for personal data | Supabase's documentation ("GDPR compliance and Supabase") |
| No page and no link of the page names one of the 19 files. Nine documents name them, 25 times in all | `page/site/`, `docs/` |
| On 2026-12-13, the first day of T12, GitHub's schedule started neither the run of 07:23 nor that of 13:23 UTC. If T12 fails, the timer Q chose on 2026-12-06 would live in this same Supabase project, in a package of its own | GitHub's list of runs of the workflow "Daily run" |

What a database changes, besides where the data lie:

- **The history of a row.** Git keeps every version of every row. A database keeps only the newest. The copy in `data/` keeps the history in git ("A copy in the repository").
- **Two writers.** Today two machines cannot overwrite each other's data: git refuses the second push. A database takes both. So only one program writes at a time (criterion 9).
- **The request logs.** Today the logs of a cloud session and of GitHub meet only in git. In the database they meet at once, so the gap of a second and the memory of a refusal hold across machines.

What it makes possible next: the package "Design, second round" reads from the database. Later the page could ask the database directly. That is not planned.

## In scope

1. **The project.** A Supabase project "ai-money-wire" on the free plan, in Frankfurt (eu-central-1).
2. **The tables.** 18 tables (below), with the columns of the files, a type for each column, a primary key, foreign keys where a row names a filing or a deal, and Row Level Security without a policy. The SQL lives in `database/migrations/`, one file per change, applied in its order.
3. **The store** `database/store.py`: the one place through which programs read and write tables. It talks to Supabase's REST interface over HTTPS with Python's standard library. The same interface can work on a folder of CSV files, for the tests and for the copy.
4. **The load.** A program writes every row of the 19 files and of the notes of waiting batches into the tables, once, right before the merge, from the files on `main`.
5. **The programs.** The Collector, the answer program, the check for names, the fields, the deals, the request log of the SEC client, the daily run, the numbers file, the page and the check programs read and write the tables. The 19 files leave the repository. Programs of closed packages that read one of them read its table.
6. **The daily run** takes a lock in the database before it writes, and frees it at its end. After a failed check it puts the tables back as they were before the run, as it does with the files today. The logs stay. After each run it writes the copy and commits it with the page.
7. **The copy** `data/`: one CSV file per table with every row, written by the daily run after each run.
8. **The check** `python -m database.check`: the tables against the migrations, Row Level Security, the load, the copy against the database, no key in the repository, and no contact string or e-mail address in a table.
9. **The documents.** `docs/database.md`: what moved, the load and the checks. `CLAUDE.md`, `README.md`, `docs/roadmap.md`, `docs/walkthrough.md`, `docs/schedule.md` and `.env.example` say where the data lie. A link to one of the 19 files points to it at its last commit.

The tables, and the files they replace:

| Table | Replaces |
|---|---|
| `filings` | `collector/data/filings-2026-12.csv` |
| `listed_days` | `collector/data/listed-days.csv` |
| `collector_runs` | `collector/data/runs.csv` |
| `answers` | `extraction/data/answers-2026-12.csv` |
| `answer_runs` | `extraction/data/runs.csv` |
| `name_checks` | `extraction/data/name-checks.csv` |
| `pending_batches` | `extraction/data/pending-*.json`, while a batch waits |
| `fields` | `fields/data/fields-2026-12.csv` |
| `field_runs` | `fields/data/runs.csv` |
| `field_name_checks` | `fields/data/name-checks.csv` |
| `companies` | `deals/data/companies.csv` |
| `deals` | `deals/data/deals.csv` |
| `deal_filings` | `deals/data/deal-filings.csv` |
| `earlier_names` | `deals/data/earlier-names.csv` |
| `earlier_deals` | `earlier/data/deals.csv` |
| `daily_runs` | `daily/data/runs.csv` |
| `sec_requests` | `collector/data/requests-2026-12.csv`, `extraction/data/requests-2026-12.csv`, `fields/data/requests.csv`, `deals/data/requests.csv` |
| `writer` | new: the lock of In scope 6 |

## Out of scope

- Any change to the page. Q's points on the design (plain, a copy of existing maps, the small companies) are the package "Design, second round"
- Any change to the data, the labels, the fields, the deals or the rules
- The closed measurements of packages 001 to 013 and their request logs. They stay files next to their documents. Their request logs are older than the 24 hours the SEC client remembers
- A visitor or the page asking the database, an interface for visitors, a search or a filter. The page keeps fetching nothing, so no visitor's address reaches Supabase, and the privacy notice stays as it is
- Any personal data in the database. A later package that wants some says in its spec which data, why, where and until when, as `CLAUDE.md` asks
- The full text of a filing in the database. The caches stay as they are
- The timer in Supabase. It comes only if T12 fails, in a package of its own
- A paid plan, and backups beyond the copy
- A direct PostgreSQL connection, and Supabase's own Python library

## Acceptance criteria

1. The Supabase project "ai-money-wire" runs on the free plan in eu-central-1. Its tables, columns and keys are those of the files in `database/migrations/`.
2. Every table has Row Level Security on and no policy. A request with the publishable key gets no row of any table. Supabase's security advisor reports no error for the tables.
3. The copy in `data/` at the commit of the load holds every row of the 19 files and of the notes of waiting batches at that commit, with the same values, and no other row. This can be checked from git at any time, also after the files are gone.
4. No program opens one of the 19 files any more. A test searches the code for their names.
5. Every file a program builds from the moved data is byte for byte the file committed before the load: the three pages and the numbers files. `page.check`, `deals.check`, `extraction.check`, `fresh_sample.check` and `daily.check` read the database and end no line in "FAILED".
6. `data/` holds one CSV file per table with every row, and matches the database after each run. A test builds the page from `data/` alone, without a key, and gets the committed page. GitHub's checks run without a key.
7. A rehearsal, `daily.run hand` in a cloud session, reads and writes the database and ends as "published", "nothing new" or "waiting". Its row stands in the table `daily_runs` and in `data/`. The first run on GitHub after the merge does the same.
8. A run that fails a check leaves every table it changed as it was before the run, except the logs. A test shows it.
9. A run that finds another one writing changes nothing and ends as "busy". A lock older than six hours counts as left over and is taken. A test shows both.
10. A run that cannot reach the database, or that the database refuses, sends no request to the SEC and none to the model, and shows as failed on GitHub. A test shows it.
11. The SEC client writes each request into `sec_requests` and keeps the gap of a second and the memory of a refusal from that table. The tests of the SEC client pass.
12. No key stands in a file or a log. A test searches the repository for `sb_secret_`. In GitHub's log of a run, a key shows only as `***`.
13. Supabase costs 0 dollars. The load sends no request to the SEC and asks no model. The rehearsal spends only from the daily run's budget.
14. The tests and the linter pass.
15. `CLAUDE.md`, `README.md` and `docs/walkthrough.md` name the database as the place of the data. No document links to one of the 19 files on `main`, only to the file at a commit.
16. No table holds the SEC contact string or anything that looks like an e-mail address. `database.check` searches every value of every table for both. No program that writes to the database receives the secret `LEGAL_NOTICE`.

## How to check

Claude runs these and shows the output. Q can look at the tables in Supabase's dashboard, under "Table Editor".

| Criterion | Command | What should appear |
|---|---|---|
| 1 to 3, 6, 12, 16 | `.venv/bin/python -m database.check` | Every line "ok" |
| 4, 6, 8 to 12, 14 | `.venv/bin/pytest` and `.venv/bin/ruff check . && .venv/bin/ruff format --check .` | All tests pass, no finding |
| 5 | `.venv/bin/python -m page.build` and the programs that write the numbers files, then `git status page/site docs`; the five check programs | No file changed; no line "FAILED" |
| 7 | The row of the rehearsal in `data/daily_runs.csv`; after the merge, the row of the first run on GitHub | "published", "nothing new" or "waiting" |
| 13 | `data/daily_runs.csv`, column `cost`; the line of `database.check` on the load | Only the rehearsal's cost; the copy at the load holds no request beyond those of the files |
| 15 | `git grep` for the names of the 19 files in `CLAUDE.md`, `README.md` and `docs/` | Only links to a commit, and sentences about the past |

## Decisions needed

Each decision holds the recommended choice already. One "yes" approves them all.

### Which database

**Recommended:** PostgreSQL at Supabase, free plan, a new project "ai-money-wire" in Frankfurt (eu-central-1). Q chose Supabase for the timer on 2026-12-06 and has an account. The database checks every row against its keys and types, and Q can read and query the tables in the dashboard. Frankfurt keeps the data in the EU; they hold no personal data, as before. 0 dollars.

**Alternative:** SQLite, a database in one file in the repository. No service and no key. But the file is binary: GitHub shows no difference between two versions, the daily run commits the whole file each time, and two machines do not share it.

### How the programs talk to the database

**Recommended:** through Supabase's REST interface over HTTPS, with Python's standard library. No new dependency, and it works from a cloud session, from GitHub and from Q's computer. Each request is a transaction of its own. Where several tables change together, the run puts them back after a failure (In scope 6).

**Alternative:** a direct PostgreSQL connection with the library `psycopg`. SQL in the code, and transactions across tables. A new dependency, and a cloud session could not reach the database: every run and every measurement with data would have to run on GitHub or on Q's computer.

### What moves

**Recommended:** everything the daily run reads and writes, logs included: the 18 tables above. The closed measurements of packages 001 to 013 stay files next to their documents.

**Alternative:** the closed measurements too, about 50 more files. They do not change, and only their check programs and the page read them.

### A copy in the repository

**Recommended:** after each run, the daily run writes every table into `data/`, one CSV file per table, and commits it with the page. No program reads it, except the test that builds the page from it. Three reasons: the data rule in `CLAUDE.md`, section "Data rules", "Every number shown on the page can be recomputed from files in this repository", keeps holding; the free plan has no backup to download, so the copy is the backup; and git keeps the history of every row, as now.

**Alternative:** no copy. The data rule changes to "can be recomputed from the database", which only someone with a key can read, and the history of a row is lost when it changes.

### What this package holds

**Recommended:** the database alone. The page stays byte for byte, so criterion 5 shows that the move lost nothing. Q's three points on the design come in the package "Design, second round", which builds on the database.

**Alternative:** the database and the new design in one package. Then the page changes too, and no comparison byte for byte shows that the move lost nothing.

### Other decisions

| Decision | Recommended | Why | Alternative |
|---|---|---|---|
| Who sets up the project | Claude creates it through the Supabase connector, a tool Q has connected already. Q creates the secret keys in the dashboard and stores them | The connector cannot read a secret key, so no key passes through Claude | Q creates the project too |
| The keys | One secret key per place, as with the key for the model: `.env`, the GitHub secret `SUPABASE_SECRET_KEY` (only for the step of the daily run that needs it), and a network secret of the cloud environment. The address of the project as `SUPABASE_URL` beside each | A key that leaks is revoked alone | One key for all three places |
| The types of the columns | Each column its type: text, whole number, decimal, day, time | The database refuses a value that does not fit, for example a day that is not a day | Every column text, exactly as in the files, and the database checks nothing |
| Foreign keys | Yes: an answer, the fields of a filing and a filing of a deal name a filing in `filings`, and a filing of a deal names a deal in `deals`. If the files break one, the load stops and Claude reports it. Nothing is changed to fit | The database refuses an answer to a filing it does not know | No foreign keys |
| The names | Tables named after the files, columns as in the files | The load and the comparison go row for row, and the code changes little | New names |
| Two writers | A lock: one row in the table `writer`. A lock older than six hours counts as left over | GitHub's runs wait for each other, but a cloud session does not wait for GitHub | Q's rule that nothing else writes while the daily run works |
| A data processing agreement with Supabase | None, as long as the database holds no personal data. A package that brings personal data into it signs one first. This is Claude's reading, not legal advice | The agreement covers personal data, and there is none | Sign it now, as a precaution |
| Claude's access through the connector | The connector reaches the whole Supabase account. Claude touches only the project "ai-money-wire". The secret keys open only that project | Q's other projects stay out of reach of the programs | A separate Supabase organisation for this project |

## Open questions

None.

## New concepts

- **PostgreSQL:** a database that keeps tables and answers questions in SQL. It checks each row against rules, for example that a column holds a day.
- **Supabase:** a service that runs a PostgreSQL database, with a dashboard in the browser. The free plan costs nothing.
- **Primary key, foreign key:** a primary key names each row once, like the accession number of a filing. A foreign key says that a value must stand in another table, so an answer cannot name a filing the database does not know.
- **Migration:** a file of SQL that changes the tables. The files stay in the repository and are applied in their order, so the repository says how the database is built.
- **REST interface:** the database answers requests over HTTPS, like a website: one address per table, and a request reads or writes rows.
- **Row Level Security:** a setting of each table that says who may read and write its rows. Without a policy, only the secret key reaches the table.
- **Publishable and secret key:** a publishable key may stand in a public page and opens only what a policy allows. A secret key opens everything and stays secret.
- **Lock:** a note in the database that one program is writing, so a second one does not write at the same time.
