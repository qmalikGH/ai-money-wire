# 005 Page v0

Status: done, criterion 12 and 13 not checked

## Goal

A public web page lists the filings that the chosen model labelled "yes" or "borderline" under the rule, each with its quote and a link to the filing at the SEC, next to the measured accuracy and the time of the last run. A program builds the page from the files in this repository alone, so every row and every number on it can be recomputed.

## Context

Packages 003 and 004 made the data the page shows:

- `collector/data/filings-2026-12.csv`: the 802 filings of 2026-12-01 to 12-04, every 8-K and 8-K/A of those days.
- `extraction/data/answers-2026-12.csv`: the answers of Claude Haiku 5.5, the chosen model: 4 "yes", 15 "borderline", 782 "no" and 1 failed. All 19 quotes stand word for word in their documents.
- `docs/extraction-numbers.md`: the measurement on 332 filings, where the model passed T6, T7 and T8.

The roadmap asks this spec five questions: how often the page updates, web hosting, the name, when the repository becomes public, and which legal notices the page needs. This spec leaves the first to the spec of "Schedule": until then every run is started by hand, and the page changes when new answers reach `main`.

What the page has to say about its data, from `docs/extraction.md`:

- Nobody labelled the December answers. Claude read the 4 "yes": one, DataMeds AI's licence to use an AI care platform, is likely wrong under the rule.
- The reference labels of the measurement are Claude's. Q's 15 labels of package 001 are the only check against a person.
- 22 of the 25 reference "yes" are large deals that were in the news. The measurement says little about small deals.

What already exists, found by web searches on 2026-12-06:

- "EDGAR Radar", a series of posts on aiweekly.co about what public companies tell the SEC about AI, with a link to the original document for every quote. Its post of 2026-12-04 reports Zeta Global's purchase of Tealium, which the model answered "borderline" in the filing of 2026-12-02. The search did not show whether the series reads every filing, by which rule, or how often it is right.
- "The AI money map: every deal in the circular AI trade" by The Research Note (`https://www.theresearchnote.com/ai-money-map`). The cloud session cannot open the page, so this comes from search results: a map of 111 financial relationships among 23 companies at the centre of the AI trade, among them Nvidia, OpenAI, Microsoft and Oracle, each with its size, its status and its source. 78 of them come from an SEC filing. The search found no schedule of updates, no download and no measured accuracy. It shows much of what the map of Phase 4 would show.

This project adds what the roadmap says: every 8-K of every company on every filing day under a written rule, measured accuracy, open code, and numbers anyone can recompute.

## In scope

1. A program in a new folder `page/`: `python -m page.build` writes `page/site/index.html` from the data files in `collector/data/` and `extraction/data/`. It sends no request and needs no key.
2. The page, in English, from top to bottom:
   - The name "AI Money Wire", and a short text: every 8-K and 8-K/A of the filing days below was read by Claude Haiku 5.5, which labelled each one under the rule (linked). What "yes" and "borderline" mean, in the words of the rule. That the page shows what the filings say and does not judge the deals. That nobody checked the answers by hand, and that the accuracy below was measured on other filings. That nothing on the page is investment advice.
   - The time of the last run in UTC, the filing days read, and that runs are started by hand until the package "Schedule".
   - The table of the answers "yes" and "borderline", each with its label. Columns: filing day, company, answer, quote, filing. The quote links to the document it comes from on sec.gov, and the form (8-K or 8-K/A) to the filing's index page. Newest day first, within a day "yes" before "borderline", then by company. A row is shown only when its quote was found word for word.
   - The counts per filing day: filings, "yes", "borderline", "no", failed.
   - The accuracy: the table of reference label against answer for the 332 filings of the measurement set, the share of quotes found, and in one sentence what was not measured, with links to `docs/extraction.md` and `docs/extraction-numbers.md`.
   - At the end: links to the rule, the numbers, the code, the legal notice and the privacy notice.
3. The page holds no script and no form, sets no cookie, and makes the visitor's browser load nothing from another address. Links that the visitor clicks are the only way out.
4. The privacy notice, drafted by Claude and committed. The legal notice, written by Q and kept as a secret of the repository: the workflow writes it into a page of its own and stops when the secret is empty. The exception in `CLAUDE.md`, as decided below.
5. A workflow `.github/workflows/page.yml` that publishes the page on GitHub Pages on every push to `main` and when started by hand, only from a public repository and never from a pull request.
6. The public repository `ai-money-wire`, as the last step of the package: a copy of every commit of `main`, made with git's own `filter-branch`, so no new tool is needed. In the copy, the address of Q's account is replaced with his GitHub no-reply address. Before it becomes public, `python -m page.history` checks its whole history for contact details and compares it with this repository.
7. A check program, `python -m page.check`, and tests for everything new.

Q's part:

- Decide the parts of this spec under "Decisions needed". About 20 minutes
- Check which legal notices the page needs in the country you publish from, write the legal notice, and check Claude's draft of the privacy notice. About 30 to 60 minutes
- In GitHub, when Claude asks: switch on "Keep my email addresses private", create the private repository `ai-money-wire` and give Claude access to it, make it public after the history check, set its Pages source to "GitHub Actions", and save the legal notice as a secret. About 15 minutes

## Out of scope

- New filing days, and every run of the Collector or the answer program. The page shows the data of packages 003 and 004
- Runs without a person starting them, and how often the page updates (package "Schedule")
- Search, filters, sorting by the visitor, charts, the map, feeds and alerts
- Fields other than the label, and merging filings into deals (Phase 2 and Phase 4)
- Correcting an answer by hand. The page shows the stored answers. `docs/extraction.md` names the "yes" that is likely wrong
- A domain of our own, and counting visitors
- The design of the page beyond the plain look of v0 (a package of its own, see "The look")
- A German version of the page
- A name or a contact detail of a person anywhere on the page, except in the legal notice as decided below

## Acceptance criteria

1. Running `python -m page.build` again changes no file. The checks that GitHub runs on every push fail when `page/site/index.html` differs from what the build writes.
2. The table holds exactly the answers of the chosen model labelled "yes" or "borderline" with a quote found word for word, each once. Filing day, company and form come from `collector/data`, answer, quote and document from `extraction/data`.
3. Every quote links to `https://www.sec.gov/Archives/edgar/data/`, then the CIK, the accession number without dashes and the document's file name. Every form links to the filing's index page in the same folder.
4. The counts per filing day equal those computed from the data files. For 2026-12-01 to 12-04 they equal the table "The filings of 2026-12-01 to 12-04" in `docs/extraction-numbers.md`.
5. The accuracy on the page equals the table "Claude Haiku 5.5 on the measurement set" and the line T8 in `docs/extraction-numbers.md`.
6. The time of the last run is that of the newest run for a filing day in `extraction/data/runs.csv`. The filing days read are those of the answers.
7. The page contains no `<script>`, no `<form>`, no `<iframe>`, and no address that a browser fetches by itself, such as a stylesheet, a picture or a font.
8. The page holds every part of the text in item 2 of "In scope".
9. No file in the repository contains an e-mail address, a telephone number or a key for the API.
10. Before the repository is public: every commit of its history carries a no-reply address as author and as committer, no commit message carries another e-mail address, and no version of any file holds an e-mail address or a telephone number. The one exception is the made-up number in an earlier version of `tests/test_extraction.py`, which the test of the detector used.
11. Every commit that the public repository copied from this one holds the same files, the same message and the same dates as the original. Only the addresses of Q's 18 commits differ.
12. The page is reachable at `https://qmalikgh.github.io/ai-money-wire/` and is `page/site/index.html`, byte for byte. Its legal notice and its privacy notice are one click away.
13. The legal notice stands in no file and no commit of either repository. The privacy notice is committed. `CLAUDE.md` holds the exception decided below. The workflow stops before it publishes when the secret is empty.
14. The workflow starts only on a push to `main` and by hand, and its newest run published the page.
15. The test command and the lint command from `CLAUDE.md` pass.

## How to check

| Criterion | What to do | Expected |
|---|---|---|
| 1 | Run `.venv/bin/python -m page.build`, then `git status --short` | No output |
| 2 to 9 | Run `.venv/bin/python -m page.check` | Every line ends in `ok` |
| 2, 3 | Open the page, pick three rows, and click the quote and the form of each | sec.gov shows the document with the quote, and the filing's index page |
| 4, 5 | Put the page next to `docs/extraction-numbers.md` | The same numbers |
| 8 | Read the page | Every part of item 2 of "In scope" is there |
| 10, 11 | In the repository that becomes public, run `.venv/bin/python -m page.history` | Every line ends in `ok` |
| 12 | Open `https://qmalikgh.github.io/ai-money-wire/`. Then run `curl -s https://qmalikgh.github.io/ai-money-wire/ \| cmp - page/site/index.html` | The page, with working links to the legal notice and the privacy notice. No output from the command |
| 13 | Open the legal notice and the privacy notice, and read "Personal data" in `CLAUDE.md`. In both repositories run `git log --all -p \| grep -ci "<your street>"`. Then run `.venv/bin/pytest -v -k legal` | Your text, and the exception as decided. The command prints 0. The test of an empty secret passes |
| 14 | Open `.github/workflows/page.yml`, then the tab "Actions" of the repository | Under `on:` only `push` to `main` and `workflow_dispatch`. The newest run of "Page" is green |
| 15 | Run `.venv/bin/pytest -v` and the lint command | No failed test, no findings |

## Decisions needed

Q decides every part of this section when he approves the spec.

### Which answers the table shows

| Option | Rows for 2026-12-01 to 12-04 | For | Against |
|---|---|---|---|
| **A, recommended:** "yes" and "borderline", each with its label | 19 | "Borderline" holds what the rule leaves open, for example a lease of GPU pods by Space Exploration Technologies. 3 of the 25 reference "yes" got "borderline" from the model. The label says which is which, and the rule is linked | More rows that are no AI deal under the rule: the model answered "borderline" for 8 of the 288 reference "no" |
| B: "yes" only | 4 | Only what the rule counts as an AI deal | About one row per filing day. It misses the deals that the model answered "borderline": 3 of 25 in the measurement |
| C: every filing with its answer | 802 | Shows everything that was read | 782 rows "no" without a quote. The counts per filing day show already how many were read |

Decided by Q on 2026-12-06: option A, "yes" and "borderline", each with its label.

### The name

The working title "AI Money Map" is close to the names of personal-finance products, and it promises a map that comes only in Phase 4. The Research Note already publishes a page titled "The AI money map" (see "Context"). The page carries the name, and so does its address: on GitHub Pages it is `https://qmalikgh.github.io/<repository>/`. When a repository is renamed, GitHub forwards its old addresses, but not that of its page. So the name is decided before the page goes out.

| Option | Repository | For | Against |
|---|---|---|---|
| **A, recommended:** "AI Deal Filings" | `ai-deal-filings` | Says what the page shows. A web search on 2026-12-06 found no page of this name | A new name for what you know as AI Money Map |
| B: keep "AI Money Map" | `AI-Money-Map` | Nothing changes | The title of The Research Note's page. Close to personal-finance products, and the map comes only in Phase 4 |

Or a name of Q's own.

Decided by Q on 2026-12-06: a name of his own, "AI Money Wire". The public repository is `ai-money-wire`, and the page's address `https://qmalikgh.github.io/ai-money-wire/`. A web search on 2026-12-06 found no page of this name. The closest is "AI Money Weekly", a newsletter about earning money with AI.

### How the repository becomes public

The page links to the rule, the numbers and the code, so the repository becomes public when the page goes out. GitHub Pages publishes from a private repository only with a paid plan, and the page is public in every plan.

Checked on 2026-12-06, without printing an address:

- 128 commits are on `main`. Claude's 110 carry Anthropic's no-reply address. Q's 18 carry the e-mail address of his GitHub account: the merges of pull requests 1 to 12, four edits of the probe's workflow and two commits of a README, all made in the browser. "Keep my email addresses private" in GitHub's settings changes only commits made after it is switched on.
- In all 295 versions of files in the history, the only contact detail found is the made-up telephone number in an earlier version of a test of package 004. No commit message carries an e-mail address other than a no-reply one.
- Every branch is merged into `main`.

| Option | What happens | For | Against |
|---|---|---|---|
| A: this repository as it is | Q switches on "Keep my email addresses private" and makes this repository public | The least work. Links, pull requests and settings stay | The e-mail address of Q's account is readable in 18 commits, for anyone and for good |
| **B, recommended:** a copy with the history, without the address | Q creates a new private repository. Claude copies every commit of `main` into it and replaces the address of Q's account with his GitHub no-reply address. A command shows that every commit holds the same files as before. After the history check, Q makes it public. This repository stays private, as the archive | The address is in no public commit. The history of how the project was built stays readable | The commits get new numbers, so the six that the docs name are updated. Claude's access and the cloud environment are set up for the new repository. Pull requests 1 to 12 stay in this repository |
| C: a new repository without the history | The files of `main` as the first commit of a new repository, which Q makes public after the history check | The address is in no public commit. The simplest copy | The history of how the project was built is not public |

Not offered: rewriting the history of this repository itself. Its 12 pull requests would keep the old commits readable until GitHub's support removes them.

Decided by Q on 2026-12-06: option B, a copy with the history, without the address. It is the last step of the package: the page is built and reviewed in this repository first, and the copy is made when the page goes out.

### The legal notice and the privacy notice

From a web search on 2026-12-06. This is not legal advice, and the cloud session could not open the texts of the laws. Q checks.

- In Germany, a page that serves not only personal or family purposes names who is responsible for it, with name and postal address (§ 18 para. 1 MStV). A service offered commercially needs more, among it an e-mail address (§ 5 DDG). Whether a free portfolio page is commercial is disputed. A page with journalistic-editorial content also names a person responsible for the content (§ 18 para. 2 MStV).
- A privacy notice says who processes which data of the visitors, why and how long, and what rights the visitors have (Art. 13 GDPR). The page itself collects nothing. GitHub logs the IP address of every visitor, for security.
- `CLAUDE.md` says: "No name and no contact detail of a person goes into a stored field, a quote, a log or the page", and "Never commit secrets or contact details". A legal notice needs an exception.

In every option, Claude drafts the privacy notice: what the page processes and what it does not, what GitHub logs, and where GitHub's privacy statement is. It names no person. For who is responsible, it points to the legal notice. It is committed, and Q checks it.

| Option | The legal notice | For | Against |
|---|---|---|---|
| **A, recommended:** a secret of the repository | Q writes it and saves it as a secret of the repository. The workflow writes it into a page of its own, next to the privacy notice. It is in no commit. `CLAUDE.md` gets the exception: the legal notice names the person who publishes the page, and its text is never committed | Name and address are in no commit, so they can be changed or taken down for good, for example after a move. The page is never published without them: the workflow stops when the secret is empty | The legal notice can be read only on the published page, not in the repository |
| B: a link to another website | The page links to the legal notice of another website of Q's that covers this page too | Nothing about Q in this project | Only if Q has such a website |
| C: a file in the repository | The legal notice as a committed file. `CLAUDE.md` gets the exception: the legal notice names the person who publishes the page | The simplest | Name and address stay in the history for good, also after a move |

Decided by Q on 2026-12-06: option A, a secret of the repository.

### The look

Fixed in every option: the page loads nothing from another address, so the privacy notice names only GitHub, and it is readable on a phone.

| Option | What it means | For | Against |
|---|---|---|---|
| **A, recommended:** plain for v0, the design later | One page with a short style block, the visitor's own fonts and no picture. Claude sends a screenshot with the pull request. The design of the page gets a package of its own later | v0 shows that the chain works from the SEC to the page. The page changes with the fields of Phase 2 and the map of Phase 4, so a design made now would be made again | The page goes out plain |
| B: the design now, from Q's mock-up | v0 takes the colours, fonts and layout of the mock-up, as far as the fixed limits allow. Q gives Claude the mock-up | The page looks finished from its first day | More work in this package, and parts of it are made again in Phase 2 and Phase 4 |

Decided by Q on 2026-12-06: option A, plain for v0. The design package may change the whole look.

### Other decisions

| Decision | Recommended | Reason | Alternative |
|---|---|---|---|
| Web hosting | GitHub Pages, published by the workflow with GitHub's own actions for Pages. A new service, within GitHub | Free for a public repository. No new account and no new key | Cloudflare Pages: free also for a private repository, but a new account with its own access to the repository |
| Where the code lives | A new folder `page/`. It reads the data files and uses the report program of package 004 for the accuracy | The packages before stay as reviewed. The accuracy is computed in one place | In `extraction/`: one folder fewer, but two packages mix in it |
| How the HTML is written | With Python's own functions, and `html.escape` for every value from the data | No new dependency, and the page is short | Jinja2, a template library: the HTML in a file of its own, but a new dependency |
| The built page | Committed, `page/site/index.html` | Q sees in every pull request how the page changes, and the page on the web is the file in the repository | Built only by the workflow: no generated file in the repository |
| Language | English | The filings, the rule and the docs are in English | English and German: twice the text to keep in step |
| When the page is published | On every push to `main`, and by hand. Never from a pull request | Once the repository is public, anyone can open a pull request. It must never reach the secret or the publishing | Only by hand: the page can lag behind `main` |

Decided by Q on 2026-12-06: the recommended choice in every row.

## Open questions

None.

## New concepts

- **GitHub Pages:** GitHub's service that publishes files of a repository as a website, here at `https://qmalikgh.github.io/<repository>/`.
- **Static page:** a page that is a finished file. The server sends it as it is, and nothing runs when someone visits it.
- **Publishing workflow:** a workflow that hands the files of the page to GitHub Pages, here after every push to `main`.
- **Legal notice ("Impressum"):** the part of a website that says who publishes it.
- **Privacy notice ("Datenschutzerklärung"):** the part of a website that says which data of the visitors is processed, by whom and why.
- **No-reply address:** an address that GitHub gives every account for its commits. It names the account and reaches nobody.
- **Secret of a repository:** a value kept in the repository's settings. A workflow can use it, and nobody can read it back, also when the repository is public.
- **History of a repository:** every commit with its author, its date and its files as they were. It stays readable when the files change later.
