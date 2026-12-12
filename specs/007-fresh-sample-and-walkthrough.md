# 007 Fresh sample and walkthrough

Status: approved

## Goal

The page shows, for the first time, a number that a person checked: Q labels 40 filings of December without seeing the model's answers, and the page says how often the two agree. In the same package Claude walks Q through the main path of the project, from the SEC to the page, so that Q knows what he merges.

## Context

The review of 2026-12-06 found two things that this package answers.

**Nobody but Claude labelled what the measurement counts.** Claude gave the reference labels of the labelled set, and Claude Haiku 5.5 was measured against them. Of the 332 filings of that measurement, a person labelled 10, each of them "no" (`docs/labelled-set.md`, "Not measured"). So the accuracy on the page says how well the smaller model follows Claude's reading of the rule. It does not say whether a person would agree.

**The filings of December were labelled by nobody.** The model answered 802 filings of 2026-12-01 to 12-04: 4 "yes", 15 "borderline", 782 "no" and 1 failed. The 19 "yes" and "borderline" are the rows of the page. Claude read the 4 "yes" and found one likely wrong. Several quotes of the "borderline" rows show neither AI nor an agreement.

**Every package was merged within minutes.** Packages 001 to 005 were merged between 2 and 9 minutes after their last commit. On 2026-12-07 Q asked for one more pass through the code and the whole project: short, in plain words, and not everything.

What is known about where a mistake can hide: in the random part of the labelled set (part R, 200 filings of November), 52 filings hold an AI word in their text and 148 do not. All 3 "yes" and "borderline" of part R are among the 52. None is among the 148. So a "yes" that the model missed is most likely a "no" whose text holds an AI word.

## In scope

1. **The draw.** A program draws the sample from December's answers, with a fixed seed, as decided below: the 19 rows of the page and 21 of the model's "no". It fetches the text of the drawn filings from the SEC, to tell which "no" hold an AI word and to name the documents Q reads.
2. **The list for Q**, `docs/fresh-sample-list.md`: 40 numbered filings in drawn order, mixed. Each with the company, the filing day, and links to the documents the model read: the main document and the press releases (exhibits 99). The list does not say what the model answered.
3. **Q's labels.** Q reads the rule, then labels each filing "yes", "borderline" or "no", as decided below. Claude stores them in `fresh_sample/data/labels_q.csv`, exactly as Q gave them, before any comparison is made.
4. **The second look.** Where Q and the model differ, Q looks again, with the model's quote in front of him. His first label stays stored. A second column holds his label after the second look.
5. **The numbers and the results.** A program writes `docs/fresh-sample-numbers.md` from the data files. `docs/fresh-sample.md` says in words what was found, what follows under the thresholds below, and what was not measured.
6. **The page**, as decided below: it says what the person's check found, and each checked row shows both labels.
7. **The walkthrough**, `docs/walkthrough.md`, as decided below: seven stops along the main path, following one filing of the page from the SEC to its row. Claude goes through it with Q in the chat, in German, one stop at a time.
8. A check program, `python -m fresh_sample.check`, and tests for everything new.
9. `CLAUDE.md` and "Where we stand" in `docs/roadmap.md`, brought up to date.

Q's part:

- Decide the parts of this spec under "Decisions needed". About 15 minutes
- Read the rule, `docs/ai-deal-rule.md`. About 10 minutes
- Label the 40 filings in the browser. About 2 to 2.5 hours, in blocks of ten, with breaks whenever he wants
- The second look at the filings where he and the model differ. About 20 minutes
- The walkthrough. About 60 to 90 minutes, in one or two sittings

## Out of scope

- Any request to the model. The instructions, the rule and the stored answers stay as they are. Snowflake's filing of 2026-12-02 stays failed
- Changing the instructions because of what the sample shows. A sample that was used to improve the instructions can no longer test them. What the sample shows goes to a later package
- Changing a label of the labelled set, or the measurement of package 004
- New filing days, and every run of the Collector
- Everything that spec 006 sent to the spec of "Schedule"
- The look of the page beyond the new sentence and the second label
- A walkthrough of every file. Packages 001 and 002, the check programs and the tests are named in one sentence each, not explained
- The architecture document of the package "Portfolio"

## Acceptance criteria

1. The parts "The sample", "How Q hands in his labels" and "Thresholds" of this spec have not changed since the commit that set the status to approved. That commit is older than the commit with the list for Q.
2. `fresh_sample/data/sample.csv` holds 40 filings of December: the 19 answers "yes" and "borderline" whose quote was found, and 21 answers "no" in the two groups decided below. Running the draw again changes no file.
3. The list for Q holds the 40 filings in drawn order. It holds no label, no quote and no word that tells a row of the page from a "no". Every link goes to `www.sec.gov`.
4. `fresh_sample/data/labels_q.csv` holds one first label for each of the 40 filings. The commit that completes them is older than the first commit of the numbers file. No commit before it holds a comparison of Q's labels with the model's.
5. Every filing where Q's first label differs from the model's has a label after the second look. No first label changed after its commit.
6. `docs/fresh-sample-numbers.md` holds, written by a program from the data files: for the 19 rows, Q's labels next to the model's, before and after the second look. For each group of "no", how many Q labels "yes" and how many "borderline". The intervals. T9 and T10 with their bands. Running the report again changes nothing, and a test fails while the committed file differs from what the report writes.
7. `docs/fresh-sample.md` says what was found, what follows under T9 and T10, and has a section "Not measured".
8. The page says how many filings a person labelled and how often the person and the model agree, with a link to the numbers file. Each of the 19 rows shows the model's label and the person's label after the second look. `python -m page.check` compares both with the data files. The page names no person.
9. `docs/walkthrough.md` has seven stops and at most 1,500 words. Each stop names one file and one function or section, and a test checks that each exists. Every value the walkthrough gives for the filing it follows equals the data files, and a test checks that.
10. Q went through the seven stops with Claude and answered the question of each stop. The roadmap names the day. What Q asked, and the answers, are in the section "Questions" of the walkthrough, without any personal data.
11. The draw sent at most 150 requests to the SEC, at most one per second, each in the request log `fresh_sample/data/requests.csv`. The cache is deleted at the end of the package, and no text of a filing is committed.
12. `python -m fresh_sample.check`, `python -m extraction.check`, `python -m page.check` and `python -m collector.check` pass. `docs/extraction-numbers.md` is unchanged.
13. The test command and the lint command from `CLAUDE.md` pass.

## How to check

Claude runs every command and shows its output in the summary of the change. GitHub runs the tests on every push. Nothing here needs Q's own machine.

| Criterion | What to do | Expected |
|---|---|---|
| 1, 4, 5 | Claude runs `python -m fresh_sample.check` | The lines on the order of the commits end in "ok" |
| 2, 11 | Claude runs `python -m fresh_sample.draw` a second time, then `git status --short` | No request sent, no output |
| 3 | Q opens `docs/fresh-sample-list.md` on the branch | 40 numbered filings with links, and nothing about the model |
| 6, 9, 13 | Claude runs the test command and the lint command | Every test passes |
| 7 | Q reads `docs/fresh-sample.md` | It says what was found and what was not measured |
| 8 | Q opens the page after the merge | The new sentence, and two labels in each row |
| 10 | Q and Claude, in the chat | Seven stops done, seven questions answered |
| 12 | Claude runs the four check programs, then `python -m extraction.report` and `git status --short` | Every line ends in "ok" or "not checked", and no output from git |

## Decisions needed

Q decides every part of this section when he approves the spec. Afterwards the parts "The sample", "How Q hands in his labels" and "Thresholds" stay fixed.

### The sample

The 19 rows of the page are in every option: they are what a visitor sees. The question is how many of the model's 782 "no" Q reads, and which.

A "no" drawn at random is almost always a clear "no", so it teaches little. A "no" whose text holds an AI word is where a missed deal would be (see "Context"). The AI words are those of package 002: AI, artificial intelligence, GPU, data center, machine learning, compute.

| Option | Q reads | For | Against |
|---|---|---|---|
| **A, recommended:** 40 filings | The 19 rows, 15 "no" with an AI word, 6 "no" without | Most of Q's time goes where a mistake can hide. The 6 others test the belief that a filing without an AI word is never a deal | About 2 to 2.5 hours. With 15 filings, "none missed" still allows that up to one in five is missed |
| B: 30 filings | The 19 rows, 8 "no" with an AI word, 3 without | About half an hour less | The "no" groups are too small to say much |
| C: 19 filings | Only the rows | About one hour. Checks everything the page shows | Says nothing about what the model missed |

How the "no" are drawn: the program puts the 782 "no" in a random order with the seed 20261207 and fetches them one by one, until it has the first 15 with an AI word and the first 6 without. That takes about 60 requests, far fewer than fetching all 782. The 40 filings are then mixed with the same seed.

Decided by Q on 2026-12-07: option A, 40 filings: the 19 rows, 15 "no" with an AI word and 6 "no" without.

### How Q hands in his labels

| Option | How | For | Against |
|---|---|---|---|
| **A, recommended:** in the chat | Q opens the list in the browser, reads each filing at the SEC, and writes to Claude in blocks of ten: "1 no, 2 borderline, 3 no ...". Claude stores the block word for word and commits it | Nothing to learn. Q can stop after any block. Claude makes no comparison before the last block is in | Q has to trust that Claude stores what he wrote. The commit of each block shows it |
| B: in a file on GitHub | Q fills a column of a file in GitHub's web editor and commits it himself | The labels are in Q's own commits | The web editor is slower for 40 entries, and a typing mistake in the file breaks the check |

In both options:

- Q labels under `docs/ai-deal-rule.md` and reads only the documents the list links to: the main document and the press releases. The model saw nothing else.
- Until his last label is stored, Q does not open the page, the answers file or the sample file. Q has seen the page before, so he may remember a row. The results say so.
- Only labels are stored. No note, so no name of a person can get into the data.

Decided by Q on 2026-12-07: option A, in the chat, in blocks of ten.

### Thresholds

Decided before the first label, so the result cannot bend them. Both count Q's label after the second look.

| Threshold | Measured | Band | What follows |
|---|---|---|---|
| **T9, the rows of the page** | Of the 19 rows, how many Q labels "no" | 0 to 4 | The rows hold. "Schedule" is the next package |
| | | 5 or more | More than a quarter of the page is wrong for a person. A package "Instructions, version 2" comes before "Schedule" |
| **T10, the missed deals** | Of the 21 "no", how many Q labels "yes" | 0 | Nothing missed in the sample. "Schedule" is the next package |
| | | 1 or more | The model misses deals. The same package "Instructions, version 2" comes before "Schedule", and it looks at each missed filing |

A "no" that Q labels "borderline" is counted and listed, and changes no band. In every band the page shows the numbers as they are.

Decided by Q on 2026-12-07: T9 and T10 as in the table.

### What the page shows

| Option | The page | For | Against |
|---|---|---|---|
| **A, recommended:** both labels and a sentence | Each of the 19 rows shows the model's label and the person's. A sentence under the accuracy says how many filings a person labelled, how often both agree, and how many "no" the person read | The page shows its own mistakes. A visitor sees at once which rows a person confirmed | The table gets one more column |
| B: only the sentence | The rows stay as they are | The smallest change | A row that Q calls "no" still stands there without a mark |
| C: take out what Q calls "no" | Rows that Q labels "no" leave the table | The table gets cleaner | The page would hide what the model got wrong, and the rows of later days are unchecked anyway |

The page says "a person", and names nobody.

Decided by Q on 2026-12-07: option A, both labels in each row and a sentence under the accuracy.

### The walkthrough

Q asked for it to be short, plain and not complete.

| Option | Form | For | Against |
|---|---|---|---|
| **A, recommended:** a short document and the chat | `docs/walkthrough.md`, in English like every document, at most 1,500 words, seven stops. Claude goes through it with Q in the chat, in German, one stop per message. Each stop ends with one question that Q answers in his own words | The document stays, also for a visitor of the repository. The chat is where Q asks. The questions show both of us what is clear | 60 to 90 minutes |
| B: only the chat | No document | Nothing to write | Nothing stays. The next time Q wants to look something up, it is gone |
| C: the document in German | As A, in German | Easier for Q to read alone | Every other document is in English, and `CLAUDE.md` says so |

The seven stops follow one filing of the page that Q labelled, from the SEC to its row:

1. **The rule.** What counts as an AI deal. `docs/ai-deal-rule.md`. Before the labels.
2. **Collect.** How the filing got into the list of its day. `collector/collect.py`.
3. **Talking to the SEC.** The one place that sends requests, and the rules it keeps. `source_check/sec_client.py`.
4. **Read.** What the model is told, what it answers, and how the quote is checked. `extraction/instructions.md` and `extraction/answer.py`.
5. **Measure.** Where the accuracy on the page comes from, and what it does not show. `extraction/report.py`.
6. **Publish.** How the answer becomes a row, and how the page gets on the web. `page/build.py` and `.github/workflows/page.yml`.
7. **A change.** From a spec to `main`, and five things to look at before a merge.

Each stop says what happens in a few sentences, names one file and one function, shows the filing's own line in the data, and asks one question.

Decided by Q on 2026-12-07: option A, a short document in English and the chat in German, with the seven stops above.

### Other decisions

| Decision | Recommended | Reason | Alternative |
|---|---|---|---|
| The order of Q's part | The rule, then the labels, then the second look, then the other six stops | The walkthrough can then follow a filing that Q read himself, and show where he and the model differed | The whole walkthrough first |
| Which label counts when Q changes his mind | Both are stored and both are shown in the numbers file. The thresholds and the page use the label after the second look | In package 001 Q overlooked a data centre in one filing. A second look finds such slips. The first labels show what a blind reading gives | Only the first label counts |
| Where the new files live | A folder `fresh_sample/` with its programs and `fresh_sample/data/`, like every package | The same layout as before | Inside `extraction/` |
| What the second look shows Q | The model's label, its quote and the link to the document | Q needs the passage to judge it | Only the fact that the two differ |

Decided by Q on 2026-12-07: the recommended choice in every row.

## Open questions

None.

## New concepts

- **Fresh sample:** filings that played no part in writing the rule or the instructions, labelled by someone who does not know the model's answers.
- **Blind:** Q labels without seeing what the model answered. Otherwise his label would lean towards the model's.
- **Seed:** a number that fixes a random draw. With the same seed the program draws the same filings again, so anyone can check the draw.
- **Second look:** Q reads a filing again where he and the model differ. It catches slips, and it can also pull his label towards the model's. That is why both labels are kept.
