# 003 Collector

Status: approved

## Goal

The first package of Phase 1. On any filing day, one command lists every filing of type 8-K and 8-K/A of that day from the SEC's daily index, fetches the part of each filing that the extraction will read, checks what it received, and writes the result so that running it twice changes nothing.

## Context

Package 002 decided the source of Phase 1: every 8-K and 8-K/A, every item, no keyword. Of each filing the cut is read: the main document and the press releases (exhibits 99). In November 2026 the source held 6,256 filings on 19 filing days, 329 per filing day on average, 756 on the busiest day (`docs/labelled-set-numbers.md`).

What package 002 showed about fetching:

- One request per filing: the complete submission file holds every document. 337 filings took 357 requests, all answered with 200.
- The complete submission files are large: 1.1 GB for 337 filings, because they hold every exhibit and the images. The cut as plain text is small: 24,647 characters per filing on average, about 8 MB per filing day.
- `labelled_set/source.py` lists a day from the daily index, and `labelled_set/fetch.py` takes the cut. `source_check/sec_client.py` keeps the SEC's rules: at most one request per second, at most 1,500 per run, a pause after a refusal.

The roadmap describes the Collector as the pattern for all later collectors: fetch, validate, write so that running twice is safe, with the accession number as the key, and one log entry per run.

Until the package "Schedule", every run is started by hand.

## In scope

1. A program in a new folder `collector/` that collects one filing day: `python -m collector.collect 2026-12-01`.
2. For each filing of the day: the accession number, the CIK, the company name and the form from the daily index, and from the fetched filing the documents of the cut and the length of its text.
3. Validation of what the SEC sends (see "Acceptance criteria").
4. A filing that could not be fetched is written as failed, with the reason, and fetched again by the next run for that day.
5. One log entry per run.
6. A check program, `python -m collector.check`, and tests.
7. Runs for the test days decided below.

Q's part:

- Decide the parts of this spec under "Decisions needed". About 15 minutes

## Out of scope

- The language model and the extraction (package "Extraction of one field")
- The page (package "Page v0")
- Runs without a person starting them (package "Schedule")
- Forms other than 8-K and 8-K/A, exhibits other than 99, and the items of an 8-K
- Days before 2026-12-01. November 2026 was counted in package 002
- Names or contact details of people in any stored field or log (see "Personal data" in `CLAUDE.md`)

## Acceptance criteria

1. For each test day, the stored list holds exactly the filings of type 8-K and 8-K/A of the daily index of that day, each once.
2. Every listed filing is fetched, or marked as failed with a reason. A fetched filing has a main document of type 8-K or 8-K/A, the accession number in the file is the one asked for, and its cut holds text.
3. Running the program again for a day that is complete changes no stored file except the run log, which gets one new entry. A run for a day with failed filings fetches only those.
4. The run log has one entry per run: the day, how many filings were listed, newly fetched and failed, and how many requests were sent.
5. The request log shows at most one request per second within each run, at most 1,500 per run, and no address fetched twice in one run.
6. No full text of a filing is in the repository. Git ignores `collector/cache`, and it is deleted at the end of the package, as the decision on the full text below says.
7. No stored file contains an e-mail address or a telephone number.
8. The test command and the lint command from `CLAUDE.md` pass.

Decided by Q on 2026-12-06, after the runs: criterion 5 counts the seconds between requests within each run, as "Talking to the SEC" in `CLAUDE.md` sets the limit for each program. Before, it counted them over the whole request log. There it failed, because Claude started the runs for 2026-12-02, 12-03 and 12-04 one right after the other: 0.434 and 0.375 seconds lay between the last request of one run and the first of the next. The check names such gaps. Since then a run waits a second after the last request in its request log.

## How to check

| Criterion | What to do | Expected |
|---|---|---|
| 1, 2, 4, 5, 7 | Run `.venv/bin/python -m collector.check` | Every line ends in `ok` |
| 1 | Pick one test day, open `https://www.sec.gov/Archives/edgar/daily-index/2026/QTR4/` and count the rows of type 8-K and 8-K/A in `form.<day>.idx` | The same count as the check program prints for that day |
| 3 | Run `python -m collector.collect <a test day>` again, then `git status --short` | Only the run log has changed |
| 6 | Run `git ls-files collector` and `git check-ignore collector/cache` | Programs and data files only. The second command prints the folder name |
| 8 | Run `.venv/bin/pytest -v` and the lint command | No failed test, no findings |

## Decisions needed

Q decides every part of this section when he approves the spec.

### Where the list of filings is stored

| Option | For | Against |
|---|---|---|
| **A, recommended:** files in this repository. One CSV file per month in `collector/data/`, one row per filing, about 50 KB per filing day | No new service, no new key, no new dependency. Every number on the page can be recomputed from files in this repository, as "Data rules" in `CLAUDE.md` asks. Every change shows in a pull request | The daily run has to commit its rows. How, is decided in "Schedule". A page that queries the data needs a step that builds it from the files |
| B: a database in Supabase. One table, the accession number as the key | Q's plan for the timer is Supabase already. A page could read from it directly. A run commits nothing | A new service, a key in three places (`.env`, GitHub Secrets, the cloud environment) and a new dependency. The numbers on the page are no longer in this repository, unless a program exports them |

Decided by Q on 2026-12-06: option A, files in this repository.

### What happens to the full text of the filings

The text of a filing can contain names of people. `CLAUDE.md` says that a package that keeps such data says which data, why, where and for how long.

| Option | Which data, where, how long |
|---|---|
| **Recommended:** keep nothing beyond the run | The cut is kept as plain text in `collector/cache`, outside git, as in packages 001 and 002, and deleted at the end of this package. Stored are only the facts in "In scope", item 2. In the daily run of "Schedule", collecting and extraction run in one job, so the text exists only while the job runs |
| Alternative: keep the text for 30 days | The cut as plain text in a private store (for example Supabase Storage), deleted after 30 days. The extraction can then run later than the collector, and a filing can be read again without asking the SEC |

Decided by Q on 2026-12-06: the recommended choice, keep nothing beyond the run.

### The test days

**Recommended:** every filing day from 2026-12-01 until the package is done, about one week, about 2,000 filings. New days, so the runs test the program and not data that package 002 already has. **Alternative:** one filing day only. Fewer requests, but no test of a run that continues a stored month.

Decided by Q on 2026-12-06: the recommended choice, every filing day from 2026-12-01 until the package is done.

### Where the runs of this package happen

**Recommended:** by hand, in a cloud session on the branch of the package, as in packages 001 and 002. The cloud environment has the SEC contact string already. **Alternative:** a GitHub Actions workflow started by hand (`workflow_dispatch`). That tests a piece of "Schedule" early, but the run then has to commit its files to a branch.

Decided by Q on 2026-12-06: the recommended choice, by hand in a cloud session.

## Open questions

None.

## New concepts

- **Collector:** a program that fetches data from a source, checks it, and stores it. Later packages add collectors for other forms.
- **Safe to run twice:** a second run with the same input changes nothing that the first run stored. Here the accession number decides whether a filing is stored already.
- **Run log:** one line per run, with what the run did. It shows also the runs that failed or found nothing.
