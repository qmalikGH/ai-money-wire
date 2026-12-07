# 006 Corrections from the review

Status: approved

## Goal

The mistakes and weak spots that the review of 2026-12-06 found in packages 001 to 005 are corrected, as far as they need no new measurement and no service: sentences that say more than was checked, a label that the answer program throws away, a check that says "ok" without checking, the SEC client's memory of a refusal, and a public repository without a README. The measured numbers and the page stay as they are.

## Context

On 2026-12-06, after package 005, Q asked Claude to read every file and to say what is wrong. A cloud session read the files of all packages and ran every check again.

What held:

- The 317 tests, the lint and the check programs of packages 001 to 005 pass. Every number in the three numbers files follows from the data files.
- The stored lists of 2026-12-01 to 12-04 still equal the SEC's daily index: 216, 164, 219 and 203 filings.
- All 19 rows of the page: the link of each quote opens at the SEC with status 200, and the quote stands word for word in the document the link opens. The session sent 26 requests to the SEC for this.
- `python -m page.history` finds every line ok on `main` of `ai-money-wire`.

What the review found, and where each finding goes:

| Finding | Goes to |
|---|---|
| `docs/roadmap.md` says the labelled set was "built and checked by Q". Q labelled none of its 337 filings. Of his 15 labels of package 001, 10 are "no" on both sides, and the 5 others are the examples written into the rule. So no "yes" and no "borderline" of the reference was ever confirmed by a person who did not know Claude's label | This package: the sentences. A fresh sample that Q labels: the next package |
| The same purchase has two labels in the reference: Dropbox's purchase of Tigris Data is "borderline" in one filing of part R and "no" in another. `docs/extraction.md` says so, `docs/labelled-set.md` does not | This package: the sentence. The labels stay (see "Out of scope") |
| Snowflake's filing of 2026-12-02 is stored as failed, because the model's quote had more than 30 words. The label the model gave is not stored. The program asked three times and got the same answer three times | This package |
| `python -m extraction.check` prints "0 checked against the cut, 70 not ... ok". The cache is deleted, so the line checks nothing and still ends in "ok" | This package |
| After a refusal by the SEC (status 403 or 429), the pause of ten minutes and the half speed last only as long as the program runs. A run started right after it sends its first request a second later, at full speed. No refusal has happened so far | This package |
| The one-second gap between two runs counts only within one request log. A run of the Collector and a run of the answer program, started one right after the other, do not keep it | This package |
| A contact string with a line break in it makes the program stop with an error message that can show the string | This package |
| Spec 005 has the status "done", and its criteria 12 and 13 were not checked. Spec 002 has the status "done", and its criterion 7 was not met, because Q decided not to label his 30 filings. `specs/README.md` says "done" means every criterion was checked | This package |
| The numbers files of packages 002 and 004 have no test that compares the committed file with what the report writes. Package 001 and the page have one | This package |
| `git check-ignore source_check/cache` prints nothing in a fresh clone, because the line in `.gitignore` ends in a slash and the folder does not exist | This package |
| The public repository has no README and no licence. The page links to it as "The code" | This package |
| Every package was merged between 2 and 9 minutes after its last commit | No package. Q and Claude slow down: one package at a time, with time for Q's questions before the merge |
| The accuracy on the page (22 of 25, 0 of 288) was measured against Claude's own labels, on filings the readings were made on. Of the 4 "yes" of December, one is likely wrong, and several "borderline" quotes show neither AI nor an agreement | The next package: a fresh sample of December, labelled by Q in the browser |
| The privacy notice says a quote is read before it is published. In a run without a person, nobody reads it | The spec of "Schedule" |
| A push that a workflow makes with GitHub's own token starts no other workflow. So a scheduled run that commits new answers would not start "Page" by itself | The spec of "Schedule" |
| GitHub's own schedule was tested at 6 due times within about 5 hours of one day, in a private repository one day old | The spec of "Schedule": test it again in `ai-money-wire` before the timer outside GitHub is built |
| `extraction/report.py` names the four days of December in its code. The request logs grow by one row per filing and day | The spec of "Schedule" |
| 4 of the 802 December filings are longer than 100,000 tokens and cause 35 % of December's cost. The cost of a month is given as one number, without a range | The spec of "Schedule", which sets the budget of the daily run |
| Suspected, not confirmed: a press release filed as a PDF would be counted as text. Text that a filing hides from readers would be counted too | A later package, if a filing shows it |

## In scope

1. **The sentences.**
   - `docs/roadmap.md`, row "002" under "Packages": the labelled set was built by Claude, and the rule was compared with Q's 15 labels of package 001.
   - `CLAUDE.md`, "Who does what": what Q's 15 labels show and what they do not.
   - `docs/labelled-set.md`, "Not measured": two new entries. First, that no "yes" and no "borderline" of the reference was confirmed by a person independently, with the counts above. Second, the two labels of the Tigris Data purchase.
2. **A quote of more than 30 words**, as decided below.
3. **A check that checked nothing says so.** A line of a check program ends in "not checked" when it could check nothing, for example because the cache is gone. Such a line does not fail the program. `extraction.check` uses it for "quotes against the cut".
4. **The SEC client remembers across runs**, as decided below: the pause and the half speed after a refusal, and the one-second gap across every request log of the project. A contact string with a line break is refused before any request, with a message that does not show it.
5. **Tests for the numbers files.** The tests fail while `docs/labelled-set-numbers.md` or `docs/extraction-numbers.md` differs from what its report program writes.
6. **`.gitignore`:** the line for `source_check/cache` without the slash at its end, like the three other caches.
7. **A README**, `README.md`, in English, short: what the project is, the link to the page, the four steps of the chain (collect, read, check, publish), what was measured and what was not, with links to the rule and the result documents, how to run the tests, and the attribution of the ledger with its licence. It holds no result number, so it cannot go out of date against the numbers files. It names no person. The licence, as decided below.
8. **The status of specs 002 and 005** says which criteria were not checked, as decided below. `specs/README.md` says how such a status is written.
9. **Criterion 12 of spec 005**, if Q allows the address (see "Decisions needed"): Claude compares the page on the web with the committed file.
10. `CLAUDE.md` and "Where we stand" in `docs/roadmap.md`, brought up to date.

Q's part:

- Decide the parts of this spec under "Decisions needed". About 15 minutes
- Read the README before the merge. It is the first thing a visitor of the repository sees. About 10 minutes

## Out of scope

- Changing a reference label, the rule, the readings or the instructions to the model. The measurement of package 004 stays as it is
- Any request to the model, unless Q decides below that Snowflake's filing is asked again in this package
- New filing days, and every run of the Collector
- The fresh sample of December that Q labels (the next package)
- Everything the table in "Context" sends to the spec of "Schedule"
- The text and the look of the page. Its counts change only if Snowflake's filing is asked again
- The full README and the architecture document of the package "Portfolio"
- Criterion 13 of spec 005, Q's search for his street in both histories. Claude cannot run it, because Claude must not know the text of the legal notice

## Acceptance criteria

1. The row "002" of `docs/roadmap.md` and the entry in `CLAUDE.md` no longer say that Q checked the labelled set. `docs/labelled-set.md` holds the two new entries under "Not measured", with numbers that the test of criterion 2 recomputes.
2. A test computes from the data files: of Q's 15 labels, how many are "no" on both sides, and how many of the others are examples of the rule. The numbers in `docs/labelled-set.md` equal them.
3. An answer "yes" or "borderline" whose quote has more than 30 words is stored as decided below, and no later run asks for it again.
4. `docs/extraction-numbers.md` and `page/site/index.html` are unchanged, unless Snowflake's filing is asked again in this package. Then the only changes are the row of 2026-12-02, the tokens, the cost and the time of the last run.
5. In a clone without a cache, `python -m extraction.check` ends the line "quotes against the cut" in "not checked" and exits with 0. With a cut in the cache the line ends in "ok" or "FAILED", as before.
6. A client that starts less than ten minutes after a refusal in a request log of the project sends its first request no earlier than ten minutes after that refusal. A client that starts within the time decided below after a refusal keeps two seconds between its requests and ends its run at its first refusal.
7. A client sends its first request no earlier than one second after the last request in any request log of the project.
8. A contact string with a line break is refused before any request. The message does not contain the string.
9. The tests fail when a committed numbers file of package 002 or 004 differs from what its report writes.
10. `git check-ignore source_check/cache` prints the folder name in a fresh clone.
11. `README.md` exists and holds every part named in item 7 of "In scope". It holds no e-mail address, no telephone number, no name of a person and no number of a result. Every file and page it links to exists.
12. The licence is in the repository as decided below, or the README says that the repository has none.
13. The status lines of specs 002 and 005 name the criteria that were not checked or not met. `specs/README.md` says how.
14. If Q allows the address: `curl -s https://qmalikgh.github.io/ai-money-wire/ | cmp - page/site/index.html` prints nothing, run by Claude after the merge of this package was published. The legal notice and the privacy notice answer with status 200. Claude does not print the legal notice.
15. `python -m extraction.check`, `python -m page.check`, `python -m collector.check` and `python -m page.history` pass as before.
16. The test command and the lint command from `CLAUDE.md` pass.

## How to check

Claude runs every command and shows its output in the summary of the change. GitHub runs the tests on every push. Nothing here needs Q's own machine.

| Criterion | What to do | Expected |
|---|---|---|
| 1 | Q reads the three changed passages. The pull request shows them | They say what was checked and what was not |
| 2, 3, 5, 6, 7, 8, 9 | Claude runs `.venv/bin/pytest -v -k "review or too_long or not_checked or refusal or request_logs or line_break or numbers_file"` | Every test passes. The names of the tests say which criterion they cover |
| 4 | Claude runs `.venv/bin/python -m extraction.report` and `.venv/bin/python -m page.build`, then `git status --short` | No output, or only the changes that criterion 4 allows |
| 5, 15 | Claude runs the four check programs | Every line ends in "ok", and "quotes against the cut" in "not checked" |
| 10 | Claude runs `git check-ignore source_check/cache` in a fresh clone | The folder name |
| 11, 12 | Q opens `https://github.com/qmalikGH/ai-money-wire` on the branch of this package and reads the README below the list of files | Every part is there, and every link opens |
| 13 | Q opens `specs/005-page-v0.md` and `specs/002-rule-source-labelled-set.md` | The line under the title names the criteria |
| 14 | Claude runs the commands of criterion 14 | No output from `cmp`, and twice the status 200 |
| 16 | Q opens the pull request | The check "Checks" is green |

## Decisions needed

Q decides every part of this section when he approves the spec.

### A quote of more than 30 words

Spec 004 counts an answer as failed when its quote is too long. The label is lost with it. So far this happened once in 1,134 answers.

| Option | What is stored | For | Against |
|---|---|---|---|
| **A, recommended:** keep the label, drop the quote | The answer is stored as answered, with its label and its document, without the quote, marked "too long". It is not asked again. In T8 it counts as a quote not found | The label is not lost, and the counts per filing day are right. It works like a quote that names a person. No request is repeated in vain | The row is not in the table of the page, because a row needs a checked quote. The counts show it |
| B: ask once more, and say why | The program sends the filing again with one more sentence: the quote had so many words, at most 30 are allowed. If the quote is too long again, as in A | The row can reach the table | The second request is not the instructions that were measured. More code |
| C: leave it | Failed, and asked again by every run | Nothing changes | The label stays lost, and every run pays for the same answer |

Decided by Q on 2026-12-06: option A, keep the label and drop the quote.

### Snowflake's filing

To store its label, the model has to be asked once more: one request to the SEC, one to the model, about a tenth of a cent. The cloud environment has no key any more.

| Option | For | Against |
|---|---|---|
| **A, recommended:** the next run for 2026-12-02 asks again, in the package that makes the next run | This package needs no key and no service | Until then the page shows 1 failed for 2026-12-02 |
| B: ask again in this package | The page is right at once | Q creates a key in the Claude Console and saves it in the settings of the cloud environment, for one request |

Decided by Q on 2026-12-06: option A, the next run for 2026-12-02 asks again. This package sends no request to the model.

### The licence

A public repository without a licence can be read by anyone, but nobody may reuse it. The roadmap promises "open code, and numbers anyone can recompute". This is not legal advice. Q checks.

A licence file names who holds the rights. `CLAUDE.md` allows no name of a person in a file. So the file would name the GitHub account, "qmalikGH".

The copy of the ledger in `source_check/data/` belongs to Regards of Wallstreet and stays under its own licence, CC BY 4.0, in every option. The README names it.

| Option | For | Against |
|---|---|---|
| **A, recommended:** the MIT licence for everything of ours | The best-known licence for open code, one short file. Anyone may reuse code and data, and has to keep the notice | Others may also use it commercially |
| B: MIT for the code, CC BY 4.0 for the data files and the documents | Each kind of file under the licence made for it | Two licences to explain |
| C: no licence for now | Nothing to decide today | "Open code" in the roadmap becomes "readable code", and the README says so |

Decided by Q on 2026-12-06: option A, the MIT licence for everything of ours, in a file `LICENSE` that names the GitHub account "qmalikGH" as the holder of the rights. The copy of the ledger stays under CC BY 4.0.

### How long a refusal is remembered

`CLAUDE.md` says: on a 403 or 429, stop, wait ten minutes, continue at half speed, and end the run on a second one. It does not say how long this holds after the program has ended.

**Recommended:** 24 hours. A run that starts within 24 hours after a refusal in a request log of the project waits until ten minutes after it, keeps two seconds between its requests, and ends at its first refusal. The scheduled run comes once a day, so the run after a refusal is the careful one. **Alternative:** one hour. Enough for runs started by hand one after the other, but the next daily run would start at full speed.

Decided by Q on 2026-12-06: the recommended choice, 24 hours.

### Whether Claude may open the page

The cloud environment "ai-money-map" cannot reach `qmalikgh.github.io`. So nobody has compared the page on the web with the committed file (criterion 12 of spec 005).

**Recommended:** Q allows the address `qmalikgh.github.io` in the network settings of the cloud environment. Claude asks for it with a form that Q approves with one click. The address is the project's own public page. **Alternative:** leave it. Criterion 12 stays "not checked" in the status of spec 005.

Decided by Q on 2026-12-06: the recommended choice. Q allows the address `qmalikgh.github.io` in the network settings of the cloud environment, and Claude compares the page.

### Other decisions

| Decision | Recommended | Reason | Alternative |
|---|---|---|---|
| The status of a spec with a criterion that was not checked | "Status: done, criterion 12 and 13 not checked", and for spec 002 "done, criterion 7 not met: Q decided not to label his 30 filings". `specs/README.md` gets one sentence on it | The status says at one glance what is open. The packages are merged, so "approved" would be wrong too | Set both specs back to "approved" until every criterion is checked |
| Which request logs a client reads | Every `requests.csv` in a folder `data` of the project | "Talking to the SEC" sets the limit for all our programs together | Only its own log, as now, and a pause between the programs in the workflow of "Schedule" |
| What the README says about how the project is built | One sentence: Claude Code writes the specs, the code and the tests, and the owner decides and reviews, as `CLAUDE.md` says | `CLAUDE.md` is public and says it already. A reader should not have to find it there | Nothing in the README |

Decided by Q on 2026-12-06: the recommended choice in every row.

## Open questions

None.

## New concepts

- **README:** the file a repository shows first, below its list of files. It says what the project is and where to start.
- **Licence:** the text that says what others may do with the files of a repository. Without one they may read, and nothing more.
- **MIT licence:** a short licence that allows any use, as long as the notice with the holder of the rights stays in the copy.
- **Refusal:** an answer of the SEC with status 403 or 429. It means that the SEC does not want this request, or not this fast.
