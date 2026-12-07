# 002 Rule, source and labelled set

Status: done, criterion 7 not met: Q decided not to label his 30 filings

## Goal

Phase 1 can start on firm ground. The rule for a real AI deal is clear enough that Q and Claude apply it the same way, Phase 1 reads the filings that report the most deals, and a labelled set exists against which the extraction of Phase 1 will be measured.

## Context

Package 001 measured the source (`docs/source-check.md`). Three of its thresholds change the plan:

- **T3:** Q and Claude gave the same label to 11 of 15 filings. Spec 001 says what follows: the rule is revised and the labelling repeated before Phase 1. The four differences point to three unclear parts of the rule.
- **T2:** an 8-K with item 1.01 reports 11 of the ledger's 65 deals (16.9 %). The roadmap says what follows: Phase 1 starts from the form and item that cover the most, and the roadmap changes first. Any 8-K, whatever its items, reports 33 of the 65.
- **T1:** with item 1.01 and the keyword, only 5 of 19 filing days had a "yes". The page could not update every filing day from that source.

T4, the probe on GitHub, was not measured: GitHub's schedule started none of its runs. It concerns the package "Schedule" at the end of Phase 1, not this one.

This package also does the work of the package "Labelled set" of Phase 1, so Phase 1 has one package fewer. The roadmap is still a draft. At the end of this package it is the plan Q approved.

Known limits: the labelled set comes from one month again, November 2026, and it is small. Accuracy measured against it later will have wide intervals.

## In scope

1. The revised rule as a public document of its own, `docs/ai-deal-rule.md`, with the cases from package 001 as examples. The rule in spec 001 stays as it was.
2. The source of Phase 1, as Q decides it below, written into `docs/roadmap.md`: the list of packages, the reasons (the section "Why item 1.01 comes first" is replaced), the open decisions that remain, and the status line of the file.
3. The size of that source: every filing of November 2026 that belongs to it, counted from the SEC's daily index.
4. The labelled set, labelled by Claude under the new rule, each filing with the label, the three facts and a quote:
   - part R: 200 filings of the source, drawn at random from November 2026
   - part K: the 31 filings of type 8-K that report a deal of the ledger (outcomes 1 and 2 in package 001)
   - part P: the 111 filings labelled in package 001, labelled again under the new rule
5. Q's 30 blind labels, and the agreement with Claude's labels (threshold T5).
6. For part R: the share of "yes", the expected number of "yes" per filing day, and the length of each filing, for the cost of one month. For part P: the labels under the new rule next to those of package 001.
7. `docs/labelled-set.md`: the answers in words, the method and what was not measured. `docs/labelled-set-numbers.md`: every number, written by a program.
8. The programs in `labelled_set/`, with their data files in `labelled_set/data/`. They reuse the SEC client, the text functions and the quote check of `source_check/`. Tests for everything new.

Q's part:

- Decide the parts of this spec under "Decisions needed". About 20 minutes
- Label 30 filings without opening Claude's labels. About one hour

## Out of scope

- The collector, the storage (Supabase or files in the repository), the language model, any call of a model from a program, the page
- Fields other than the label and the three facts
- Forms other than 8-K and 8-K/A. 10-Q, 10-K and the prospectuses stay in Phase 3
- Months other than November 2026, except the filings of part K
- Changing the files of package 001. They are read, not changed. The labels of part P are new rows in a file of this package
- Measuring T1 again. The numbers of question 2 in package 001 stay as reported there, "not reliable"
- Names or contact details of people in any data file (see "Personal data" in `CLAUDE.md`)

## Acceptance criteria

1. The parts "The rule", "The source", "How things are measured" and "Thresholds" of this spec have not changed since the commit that set the status to approved. That commit is older than the first commit with a data file of this package.
2. `docs/ai-deal-rule.md` holds the rule as Q decided it. Its last change is older than the commit with Claude's labels.
3. `docs/roadmap.md` names the source of Phase 1 and the reason for it, lists the open decisions that remain, and its status line says that Q approved it.
4. The numbers file gives the number of filings of the source in November 2026, from the daily index, in total and per filing day.
5. Every filing of parts R, K and P has a label and the three facts. Every "yes" and "borderline" has a quote of at most 30 words, and the quote check found each quote word for word in its filing. No quote names a person, and no data file contains an e-mail address or a telephone number.
6. Drawing the samples again gives the same filings.
7. Q's 30 labels are in a commit that is newer than the commit with Claude's labels. None of Q's 30 filings was labelled in package 001. The numbers file gives the agreement for T5 as "x of 20", next to it the agreement on the other 10 and on all 30, and names the band of T5.
8. The numbers file gives, for part R, the share of "yes" and of "yes or borderline", each with a 95 % interval, and the expected number of "yes" per filing day of the source, with its interval. It gives how many filings of part K got "yes". For part P it gives the number of "yes", "borderline" and "no" under the new rule, and how many of the 111 labels differ from package 001.
9. The numbers file gives the median, the 90th percentile and the maximum length of part R in the cut decided below, and the estimated cost of one month of the source for each model in `source_check/data/prices.csv`.
10. Running the report program again changes no file.
11. The test command and the lint command from `CLAUDE.md` pass.
12. No fetched filing is in the repository. Git ignores the folder with the fetched files, and it is deleted at the end of the package.

## How to check

| Criterion | What to do | Expected |
|---|---|---|
| 1 | Run `git log --format="%h %ad %s" --date=short -- specs/002-rule-source-labelled-set.md` and the same with `labelled_set/data` at the end. Then `git diff <approval commit> HEAD -- specs/002-rule-source-labelled-set.md` | The approval commit is older than every commit with data. The diff shows changes only in the status line, in "Decided by Q" lines and in answers under "Open questions" |
| 2 | Run `git log --format="%h %ad %s" --date=iso -- docs/ai-deal-rule.md labelled_set/data/labels_claude.csv` | The last change of the rule is older than the commit with Claude's labels |
| 3 | Open `docs/roadmap.md` | Phase 1 names the decided source. The status line says approved, with the date |
| 4, 8, 9 | Open `docs/labelled-set-numbers.md` | Every number named in these criteria is there. A band of T5 is named |
| 5, 6 | Run `.venv/bin/python -m labelled_set.check` | The lines "labels complete", "samples can be drawn again" and "no contact details in the data files" end in `ok` |
| 5 | Read the output of the quote check that Claude shows. Then pick three rows yourself, open the link of each, and search the page for the quote | All quotes found. The three quotes are on their pages |
| 7 | Run `git log --format="%h %ad %an %s" --date=iso -- labelled_set/data/labels_claude.csv labelled_set/data/labels_q.csv` | The commit with Q's labels is newer |
| 10 | Run the report program, then `git status --short` | No output |
| 11 | Run `.venv/bin/pytest -v` and the lint command | No failed test, no findings |
| 12 | Run `git ls-files labelled_set` and `git check-ignore labelled_set/cache` | Programs and data files only. The second command prints the folder name |

## Decisions needed

Q decides every part of this section when he approves the spec. Afterwards the parts "The rule", "The source", "How things are measured" and "Thresholds" stay fixed.

### The rule

The rule of spec 001 stays, with three parts made clear. Each comes from a filing where Q and Claude differed in package 001.

| Part | The case in 001 | Recommended | Alternative |
|---|---|---|---|
| A purpose stated as a plan | Valor Energy buys an 18 MW site, a "step in the Company’s strategy to pursue development of AI data center infrastructure" (Q: no, Claude: yes). GridAI buys gas assets that "form the foundation of GridAI's strategy" to power AI data-centre campuses (Q: no, Claude: borderline) | What counts is what the agreement itself is for. "Yes" when the agreement is about AI capacity, or the text says what the money under it is to be used for and that is AI. This holds also when the building or the delivery still lies ahead: Nocera's investment "to fund construction of an artificial intelligence data center" was "yes" from Q and from Claude, and stays "yes". "Borderline" when the agreement is about something else (a site, land, a power source) and AI is only what the company plans to do with it afterwards. A strategy of the company in general is no stated purpose. Valor becomes borderline, GridAI no | A plan for this asset counts as a stated purpose: Valor becomes yes. Or a plan never counts: Valor and GridAI become no, as Q labelled them |
| A contribution in kind | Aether brings a factory site with 0.85 MW of power into an AI data centre joint venture. No money is committed (Q: yes, Claude: borderline) | Shares count as payment. A site counts as data centre space when the text says it is for a data centre. Power and computing capacity count, as the rule says already. Aether becomes yes | Only money and delivered computing capacity count. A contribution to a joint venture is borderline |
| AI in the name | Tempus AI takes a loan to buy a company. AI appears only in the company's name (Q: borderline, Claude: no) | AI in the name counts like the description of the company: it states no purpose. Tempus stays no | Financing of a company whose business is AI is borderline even without a stated purpose. Many loans and share offerings would then be borderline |

Decided by Q on 2026-12-06: the recommended reading of all three parts.

### The source

Which filings Phase 1 reads, from the numbers of package 001:

| Option | Ledger deals it reports | Filings per month | Note |
|---|---|---|---|
| A: every 8-K and 8-K/A, every item, no keyword | 33 of 65 | about 5,000. Estimate from one day (266 on 2026-11-06, times 19 filing days). Counted in this package | Results of the quarter (item 2.02) carry 10 of the 33, mostly as totals such as a backlog |
| B: 8-K with item 1.01, 7.01 or 8.01 | 24 of 65. In 21 the deal stands under one of these items. In 3 it stands under item 2.02 or 3.02 of a filing that also carries 7.01 or 8.01 | not known | Leaves out the filings that carry only the results of the quarter |
| C: 8-K with item 1.01, as planned so far | 11 of 65 | 779 | T2 says this is the wrong first net |

**Recommended:** A. It reports the most deals of the ledger. A keyword would miss deals: in the idea paper, two of five known deals were found only by the company's name. The cost stays small at the price of the smallest model; this package measures it. **Alternative:** B, with fewer filings to read, but 9 fewer deals of the ledger. The daily index carries no items, so the filings of B or C could not be counted from it. Their number would come from the full-text search, as in package 001.

**The cut, what of a filing is read:** recommended the main document and the press releases (exhibits 99). In package 001 the deals of outcome 2 often stand in a press release. All exhibits would cost about twelve times as much (2.38 against 28.68 dollars a month for the filings with item 1.01). Alternative: the main document alone, which misses the press releases.

Decided by Q on 2026-12-06: option A, and the main document with the press releases.

### How things are measured

**The source in November 2026.** The filings of the source filed from 2026-11-01 to 2026-11-30, from the SEC's daily index at `www.sec.gov/Archives/edgar/daily-index/`.

**The samples.** A program draws them with the seed 20261206:

- part R: 200 filings of the source. A filing of part K or part P that is drawn stays in part R and is labelled once
- Q's 30: 10 from part K, 10 from the filings of part R whose text holds one of the AI words below, and 10 from the other filings of part R. A filing labelled in package 001 is not drawn for Q, because Q has seen Claude's labels for those

The AI words: "artificial intelligence", "AI" as a word of its own in capitals, "GPU", "data center", "data centre", "machine learning", "compute". They only decide which filings Q gets. They filter nothing else. The list Q gets does not say from which part a filing comes.

**Part K.** The 31 filings of type 8-K that report a deal in package 001 (outcomes 1 and 2 in `source_check/data/coverage.csv`). They are known reports of large deals, so they show whether a label finds them. Only 3 of them were filed in November 2026, so they are kept apart from part R in every share.

**Part P.** The 111 filings Claude labelled in package 001: the 71 of group A and the 40 of the sample of group B. All hold the phrase "artificial intelligence", so they are not a random part of the source and stay apart from part R in every share. They are in the set for two reasons. Spec 001 asks that the labelling is repeated after the rule is revised. And they hold most of the hard cases known so far: 6 "yes" and 14 "borderline" under the old rule.

**Labels, facts and quotes.** As in package 001, under the rule of `docs/ai-deal-rule.md`, with one difference: Claude labels from the cut decided above, not from all exhibits. The reference then rests on the same text a model will read in Phase 1. Claude commits its labels first. Q labels his 30 without opening that file. That Q did not look rests on his word.

**Length and cost.** Characters of plain text in the cut decided above. Tokens as characters divided by 2.8, the highest estimate of package 001. The cost of one month is the mean cost of a filing of part R times the number of filings of the source in November 2026, with 300 tokens out per filing, at the prices in `source_check/data/prices.csv`.

**Expected "yes" per filing day.** The share of "yes" in part R times the mean number of filings of the source per filing day. The interval comes from the interval of the share.

**Requests.** About 21 files of the daily index, about 340 filings, and at most 1,500 in one run. The rules under "Talking to the SEC" in `CLAUDE.md` apply.

Decided by Q on 2026-12-06: as written.

### Thresholds

| | Measured number | Band | What follows |
|---|---|---|---|
| T5 | Filings where Q and Claude gave the same label, among the 20 of Q's 30 that come from part K or hold an AI word | 16 or more | Claude's labels are the reference of the labelled set |
| | | 15 or fewer | The rule is still not clear enough. Q decides between a third round and a reference that holds only labels Q has checked |

16 of 20 is the same share as the 12 of 15 of T3. The 10 filings without an AI word are left out of T5, because both will label nearly all of them "no" whatever the rule says. In package 001 all of Q's 15 filings held the keyword, and the 11 agreements were ten times "no" from both and once "yes" from both. The agreement on those 10 is reported next to T5, and so is the agreement on all 30. Alternative: T5 as 24 or more of all 30. With 10 easy filings in it, that asks for only 14 of the other 20.

No threshold for the expected "yes" per filing day: how often the page updates is decided in the spec of "Page v0".

Decided by Q on 2026-12-06: T5 as written, 16 or more of 20.

Decided by Q on 2026-12-06, after Claude's labels: T5 is not measured, and Q does not label his 30 filings. Q found that in package 001 he had labelled very strictly and partly not correctly, so the agreement of T3 was probably higher than 11 of 15. Claude's labels are the reference of the labelled set. Instead of T5, the numbers file compares them with Q's 15 labels of package 001.

### Other decisions

| Decision | Recommended | Reason | Alternative |
|---|---|---|---|
| Where the code lives | A new folder `labelled_set/`, which imports the SEC client, the text functions and the quote check from `source_check/` | Package 001 stays as it was reviewed. The shared parts are not copied | Extend `source_check/`. One folder fewer, but two packages mix in it |
| Size of part R | 200 | Enough for the share of "yes" in the whole source, for the lengths and for the cost. It will hold very few "yes". Package 001 found 5 "yes" among the 71 filings of group A, and its sample points to about 4 among the 153 of group B. Even if the other groups and the filings without the keyword hold as many again, that is about 10 to 25 "yes" among the roughly 5,000 filings of a month, so at most about one in 200. The 2.5 % in the sample of group B do not apply here, because every filing of group B holds the keyword. The "yes" of the labelled set come from parts K and P | 400: a narrower interval, twice the labelling, and still only about two "yes" |
| Part P | The 111 filings of package 001 are labelled again and belong to the set | Without them the set has almost no "yes" outside the large deals of part K, so it could not show whether an extraction finds a small deal. Deals below the ledger's size are what this project adds | Leave part P out. Less labelling, and every filing of the set is one Q has not seen with a label of Claude's. The set then tests almost only "no" and large deals |
| How Claude labels | As in package 001: helper agents with the rule word for word, then Claude reads every "yes" and "borderline" itself | It worked for 111 filings in package 001 | Claude labels alone: slower, the same rule |
| Network | The hosts approved for package 001 | Nothing new is needed | - |

Decided by Q on 2026-12-06: the recommended choice in every row.

## Open questions

1. Does Q have about one hour for his 30 labels within two days of approving this spec? If not, the package waits for them.

   Answered by Q on 2026-12-06: he has no time now, and his 30 labels are dropped (see "Thresholds"). The package does not wait.

## New concepts

- **Labelled set:** filings with a label that a person has checked. Later, a program's answers are compared with these labels, and the comparison gives its accuracy.
- **Reference:** the labels the comparison counts as right. Here Claude's labels, if T5 shows that they agree with Q's often enough.
- **Expected number per day:** the share of "yes" in a sample, scaled up to all filings of a day. It says how many deals the page would show on an average filing day.
- **Daily index:** the SEC's official list of everything filed on one day. A structured source, so no page has to be read to count the filings.
