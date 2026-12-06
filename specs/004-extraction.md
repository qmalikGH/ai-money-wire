# 004 Extraction of one field

Status: approved

## Goal

A language model reads the cut of a filing and answers one question: is this an AI deal under the rule in `docs/ai-deal-rule.md`? It gives a quote that a program finds word for word. Its answers are measured against the labelled set of package 002 before it answers new filings, and the model for the daily run is chosen from that measurement.

## Context

Package 002 built the labelled set: 337 filings with Claude's labels as the reference. It also measured the cost of reading one month without instructions to the model: about 9 dollars with Claude Haiku 5.5, 129 with Claude Sonnet 5.5 and 258 with Claude Opus 5.5 (`docs/labelled-set-numbers.md`).

Package 003 built the Collector. It listed and fetched the 802 filings of 2026-12-01 to 12-04 and deleted their text at the end of the package, as package 002 did with the labelled set. So this package fetches the cut again, for the labelled set and for those four days.

The roadmap asks this spec for the decision "Language model and monthly budget". It is the first package that pays for a service and needs a key. The cloud sessions of this repository cannot reach the model's service yet: their network allows only the SEC and the website of the ledger.

Known limits:

- The reference labels are Claude's. A Claude model may agree with them more than it would with a person. Q's 15 labels of package 001 are the only check against a person. They agree with the reference on 13 of 15, and the two others are examples in the rule, where Q decided the label in version 2.
- 22 of the 25 "yes" of the measurement set are large deals from part K, which were in the news. A model may know them already. Only 3 "yes" lie outside part K, so the measurement says little about small deals.
- The readings in "How the rule was read" (`docs/labelled-set.md`) were made on filings of the set. A model told the readings may do better on these filings than on new ones.
- The "no" of the set are harder than those of a filing day: 93 of the 288 come from part P, where every filing names artificial intelligence.

## In scope

1. The instructions to the model, `extraction/instructions.md`, as decided below.
2. A program in a new folder `extraction/`, `python -m extraction.answer`. For the measurement set, or for one filing day of `collector/data`, it fetches the cut of each filing from the SEC, sends it with the instructions to the model, checks the answer and stores it: the label, the quote and its document, whether the quote was found, the model, the tokens in and out, and a checksum of the instructions. A filing that has an answer from this model with these instructions gets no new request. A failed answer is stored with the reason and asked for again by the next run. One log entry per run.
3. A trial on 5 filings of 2026-12-01 before the measurement (see "How things are measured").
4. The measurement: Claude Haiku 5.5 answers the 332 filings of the measurement set. If it does not pass, Claude Sonnet 5.5 and Claude Opus 5.5 answer them in a second round (see "The models measured").
5. The choice of the model, by the rule decided below. The chosen model answers every fetched filing of 2026-12-01 to 12-04 in `collector/data`, 802 filings.
6. `docs/extraction.md`: the answers in words, the method and what was not measured. `docs/extraction-numbers.md`: every number, written by a report program from the data files in `extraction/data/`.
7. A check program, `python -m extraction.check`, and tests for everything new.
8. `ANTHROPIC_API_KEY` in `.env.example`, and the key kept as decided below.

Q's part:

- Decide the parts of this spec under "Decisions needed". About 25 minutes
- Check in Anthropic's terms for the API how long it keeps what is sent and whether it trains on it (see "The service, the key and the data sent")
- Set a spend limit in the Claude Console, create a key for the cloud environment, and save it in the form that Claude opens in the cloud session. About 10 minutes

## Out of scope

- The three facts and every field other than the label (Phase 2, "More fields")
- Changing the rule, the reference labels or the readings
- Changing the instructions after the first answer of the measurement set, or trying several versions of them on the set
- Models of providers other than Anthropic (see "The models measured")
- Settings of the model other than those decided below, caching the instructions, a second model when the first is not available
- The page (package "Page v0"), runs without a person starting them and GitHub Secrets (package "Schedule"), merging filings into deals
- Filing days other than 2026-12-01 to 12-04, and exhibits other than 99
- Names or contact details of people in any stored field, quote or log (see "Personal data" in `CLAUDE.md`)

## Acceptance criteria

1. The parts "The instructions", "How things are measured" and "Thresholds" of this spec have not changed since the commit that set the status to approved. That commit is older than the first commit with an answer of the measurement set.
2. `extraction/instructions.md` holds `docs/ai-deal-rule.md` word for word and the readings as decided below. Its last change is older than the first commit with an answer of the measurement set. Every stored answer carries the checksum of the committed instructions.
3. Every model decided below has an answer for each of the 332 filings of the measurement set, or the filing is marked failed with a reason.
4. If a model was chosen, it has an answer for every fetched filing of 2026-12-01 to 12-04 in `collector/data`, or the filing is marked failed with a reason.
5. Every answer "yes" or "borderline" has a quote of at most 30 words and names a document of the cut, and is marked as found or not found word for word. No answer "no" has a quote.
6. No stored quote names a person. No file in the repository contains an e-mail address, a telephone number or a key for the API.
7. Running the answer program again for filings that all have answers sends no request to the SEC or to the model, and changes no file except the run log, which gets one new entry.
8. The request log of the SEC shows at most one request per second within each run, at most 1,500 per run, and no address fetched twice in one run.
9. The numbers file gives for every measured model: the table of reference label against answer, for the set and for each part, the numbers of T6, T7 and T8 and their bands, the expected right and wrong "yes" per filing day with their 95 % intervals, the failed answers, the tokens and the cost of the measurement, and the estimated cost of one month with and without the Batch API. For the chosen model, also the tokens and the cost of the December answers.
10. Running the report program again changes no file.
11. The cost of all answers of this package, as the numbers file gives it, is within the budget decided below.
12. The test command and the lint command from `CLAUDE.md` pass.
13. No fetched filing is in the repository. Git ignores `extraction/cache`, and it is deleted at the end of the package.

## How to check

| Criterion | What to do | Expected |
|---|---|---|
| 1 | Run `git log --format="%h %ad %s" --date=short -- specs/004-extraction.md extraction/data`. Then `git diff <approval commit> HEAD -- specs/004-extraction.md` | The approval commit is older than every commit with answers. The diff shows changes only in the status line, in "Decided by Q" lines and in answers under "Open questions" |
| 2 | Run `git log --format="%h %ad %s" --date=iso -- extraction/instructions.md extraction/data` | The last change of the instructions is older than the first commit with answers |
| 2, 3, 4, 5, 6, 8 | Run `.venv/bin/python -m extraction.check` | Every line ends in `ok` |
| 5 | Pick three answers "yes" yourself, open the link of each, and search the page for the quote | The three quotes are on their pages |
| 7 | Run `python -m extraction.answer` again for a day of December, then `git status --short` | Only the run log has changed |
| 9, 11 | Open `docs/extraction-numbers.md` | Every number named in these criteria is there. A band is named for T6, T7 and T8. The total cost is within the budget |
| 10 | Run the report program, then `git status --short` | No output |
| 12 | Run `.venv/bin/pytest -v` and the lint command | No failed test, no findings |
| 13 | Run `git ls-files extraction` and `git check-ignore extraction/cache` | Programs, instructions and data files only. The second command prints the folder name |

## Decisions needed

Q decides every part of this section when he approves the spec. Afterwards the parts "The instructions", "How things are measured" and "Thresholds" stay fixed.

### The instructions

What the model reads before each filing. They are committed before the first answer of the measurement set and not changed after it.

**Recommended:** four parts.

1. The task: label one filing under the rule, from the cut alone, and give a quote.
2. `docs/ai-deal-rule.md` word for word, with its five examples. The five example filings are left out of the measurement, because the instructions give their labels.
3. The readings of "How the rule was read" in `docs/labelled-set.md`, without the names of companies, so that they name no filing of the measurement set. The reading on the AI words is left out: it only chose Q's filings. In the instructions they would read:
   - **Several agreements in one filing.** The filing gets the highest label that one of its agreements earns. Results of a quarter that report one agreement with a named party can be a "yes".
   - **Totals over unnamed customers.** A total of AI contracts or AI orders over customers who are not named states money and AI, but no specific other party: "borderline". A total of orders that does not say it is for AI: "no".
   - **Computing without the word AI.** When the money or the capacity of an agreement is for a data centre, cloud computing capacity or server chips, and the text does not say AI: "borderline".
   - **A site with a plan that is not AI.** An agreement about a site, where the plan for the site does not say AI either and AI appears only in the description of the company: "no". This is one step below Valor Energy, where the plan is AI.
   - **Buying a business or software.** "Borderline" when the text says that what is bought serves AI, for example AI models and software, a supplier of parts for AI processors, or a GPU cloud for AI training. "No" when the company bought only uses AI.
   - **Capital to be raised from others.** Partnerships that aim to raise money from third parties, where no party to them commits money itself: "borderline".
   - **A guarantee.** A guarantee for payments under a lease of AI data centre capacity counts as money.
4. The form of the answer (see "How things are measured").

With this choice Q approves these readings for the extraction. The rule document stays as it is.

**Alternative:** the rule document alone, without the readings. Claude's reference labels followed the readings, so the model would differ from the reference in these cases because of what it was told, not because of what it can do.

Decided by Q on 2026-12-06: the recommended choice, the rule document with its examples and the readings without the names of companies.

### How things are measured

**The measurement set.** The 337 filings of the labelled set, without the five examples of the rule (Nocera, Valor Energy, GridAI Power, Aether Holdings, Tempus AI): 332 filings. The reference is Claude's labels of package 002 (`labelled_set/data/labels_claude.csv`).

| Part | yes | borderline | no |
|---|---|---|---|
| R: drawn from the source | 1 | 2 | 197 |
| K: the 8-K filings of the ledger | 22 | 8 | 1 |
| P: labelled in package 001, without the five examples | 4 | 9 | 93 |
| The set, each filing once | 25 | 19 | 288 |

**What the model reads.** The instructions, then the cut of one filing: the main document and the press releases (exhibits 99) as plain text, each document with its file name. The cut is fetched again from the SEC.

**The answer.** The label: yes, borderline or no. For "yes" and "borderline" a quote of at most 30 words, word for word from the cut, that shows why, and the file name of the document it comes from. For "no" no quote. The model answers in a fixed form that a program checks. An answer in another form, a refusal, or a filing too long for the model counts as failed.

**Settings.** Every model gets the same instructions and the effort decided below. Nothing is set for one model alone.

**Counting.** For each model, its answers against the reference labels, in a table of 3 by 3, for the set and for each part. A failed answer is no answer: for a reference "yes" it counts as missed in T6.

**The quote check.** As in package 002: the quote stands word for word in the document it names, and only the kind and the number of spaces and line breaks may differ. Claude reads every quote of a "yes" and a "borderline" before it is committed. A quote that names a person is not stored: the answer keeps its label, and the quote counts as not found in T8.

**Right and wrong "yes" per filing day.** From part R, as in package 002. Right: the share of its 200 filings with reference "yes" and answer "yes". Wrong: the share with another reference label and answer "yes". Each share times 329.3 filings per filing day, with a 95 % interval.

**Cost.** The tokens in and out of each answer, as the service reports them, at the prices in `source_check/data/prices.csv`, and half of that for an answer sent through the Batch API. One month is the mean cost of an answer times 6,256, the filings of November 2026. For every measured model it is computed from the measurement set, whose filings are longer than those of a filing day (11,074 tokens on average, against 6,249 in December), so it is an upper estimate. For the chosen model it is also computed from its December answers.

**The trial.** Before the first answer of the measurement set, every measured model answers 5 filings of 2026-12-01: the first three by accession number whose cut holds an AI word of package 002, and the first two without one. The trial checks the program and measures the tokens out. Claude may change the instructions after it. Its answers are deleted, and its runs stay in the run log. If its tokens point to a cost of the package above the budget, Claude stops and asks Q.

**Requests to the SEC.** About 1,140: 332 filings of the measurement set, 802 of December, and the trial. At most 1,500 in one run. The rules under "Talking to the SEC" in `CLAUDE.md` apply.

Decided by Q on 2026-12-06: as written.

### The models measured

Models of other providers: on 2026-12-06 Claude compared the prices of the current models of Google and OpenAI, from a web search, with the same estimate as in the table below. In the cheapest tier they cost about the same as Claude Haiku 5.5: GPT-6 Luna has the same prices, Gemini 2.5 Flash-Lite costs a little less, and one month would cost about 5 to 6 dollars with each, with the Batch API. In the middle tier Gemini 3.8 Flash (about 36 dollars a month until 2026-12-31, twice that afterwards) and GPT-6.1 Terra (about 49 dollars) cost less than Claude Sonnet 5.5 (about 97 dollars). Each further provider needs its own key, its own library and its own check of how it treats the data sent.

Decided by Q on 2026-12-06: only Claude models in this package. If none of them passes, a later package can measure models of other providers.

The three current Claude models of `source_check/data/prices.csv`. The estimates assume 1,000 tokens out per filing, the model's thinking included, and instructions of about 4,300 tokens. The trial measures the tokens out. The numbers file estimates one month from the measurement set, whose filings are longer, so its estimate will be about a third higher than the one in this table.

| Model | Measurement of 332 filings, Batch API | One month at December's lengths, Batch API | The same without the Batch API |
|---|---|---|---|
| Claude Haiku 5.5 | 0.42 dollars | about 6 dollars | about 12 dollars |
| Claude Sonnet 5.5 | 6.76 dollars | about 97 dollars | about 194 dollars |
| Claude Opus 5.5 | 13.52 dollars | about 194 dollars | about 389 dollars |

**Recommended:** all three, about 21 dollars. The numbers then show what more accuracy costs, also if the smallest model passes. **Alternative:** Claude Haiku 5.5 alone, for less than one dollar. If it does not pass, a second round measures the others with the same instructions.

Decided by Q on 2026-12-06: the alternative. Claude Haiku 5.5 is measured first. If it does not pass T6, T7 and T8, a second round measures Claude Sonnet 5.5 and Claude Opus 5.5 with the same instructions. Before its measurement, each model of the second round answers the 5 filings of the trial, and the instructions stay as they are.

### Thresholds

| | Measured number | Band | What follows |
|---|---|---|---|
| T6 | Of the 25 reference "yes", how many the model answers "yes" | 20 or more | The model can be chosen, if it passes T7 and T8 too |
| | | 19 or fewer | The model is not chosen. It misses more than one deal in five |
| T7 | Of the 288 reference "no", how many the model answers "yes" | 3 or fewer | The model can be chosen, if it passes T6 and T8 too |
| | | 4 or more | The model is not chosen |
| T8 | Of the model's answers "yes" and "borderline", the share with a quote found word for word in the document it names | 95 % or more | The model can be chosen, if it passes T6 and T7 too |
| | | under 95 % | The model is not chosen. Too many of its rows could not be published, because every published row needs a checked quote |

If no model passes all three, no filing of December is answered, and Q decides the next step. For example, a new package with changed instructions, measured on filings labelled anew, because the measurement set has then been seen.

Why these numbers: T7 matters most for the page. In part R, 1 filing in 200 is a "yes". 3 wrong "yes" among 288 "no" is about 1 %, and on a filing day with about 327 "no" that could be about 3 wrong "yes" next to about 1.6 right ones. The set's "no" are harder than a filing day's, so the real number is likely lower. The expected wrong "yes" per filing day from part R is reported next to T7. Alternative: T6 at 23 or more of 25, and T7 at 1 or fewer of 288. Stricter, and likely no model passes on a first try.

Decided by Q on 2026-12-06: T6, T7 and T8 as in the table.

### How the model is chosen, and the budget

**Recommended:** the cheapest model that passes T6, T7 and T8, if one month of it costs at most 25 dollars with the Batch API, as the numbers file estimates it from the measurement set. If only models above 25 dollars pass, Q decides. The budget of this package is 60 dollars: about 21 for the measurement, up to about 25 for December, the rest for more tokens out than estimated. Q sets a spend limit in the Claude Console. **Alternative:** Q picks a model after seeing the numbers, among those that pass.

Decided by Q on 2026-12-06: the recommended choice, the cheapest model that passes, at most 25 dollars a month, and 60 dollars for this package.

### The service, the key and the data sent

| Part | Recommended | Alternative |
|---|---|---|
| The service | Anthropic's API for Claude models, a new service. Q creates a key for it in the Claude Console and sets a spend limit | - |
| Where the key lives in the cloud session | In the settings of the cloud environment, through the form Claude opens: the environment's network adds the key to every request to `api.anthropic.com`, so the key never appears in the session, a file or a log. Saving it also allows that address, which the network blocks now | The model runs only on Q's own machine, with the key in `.env`. The runs then need Q's machine and time |
| On Q's machine | `ANTHROPIC_API_KEY` in `.env`. `.env.example` gets the name, without a value | - |
| On GitHub | Not now. Package "Schedule" puts the key into GitHub Secrets | - |
| What is sent | The cut of each filing. Filings are public, but their text can name people, for example the officer who signs. These names go to Anthropic. What comes back and is stored holds no names (see "The quote check"). Q checks in Anthropic's terms for the API how long it keeps what is sent and whether it trains on it | Remove names before sending. No program can find every name, so a check would still be needed |

Decided by Q on 2026-12-06: the recommended choice, with two additions. Each place gets a key of its own: the cloud environment, Q's machine, and later GitHub. A key that leaks is revoked alone, and the others keep working. The spend limit in the Claude Console caps what a leaked key can cost. A key in GitHub Secrets stays hidden also when the repository becomes public. The spec of "Schedule" makes sure that no workflow hands it to code from outside.

Decided by Q on 2026-12-06, after the approval and before the first answer: in the cloud session the key lives in the environment variable `ANTHROPIC_API_KEY` in the settings of the cloud environment. The form that Claude was to open cannot save a key for `api.anthropic.com`, and the environment's network adds no key to requests to it. This replaces the recommended row "Where the key lives in the cloud session" and the step "save it in the form" of Q's part. Every command in a session of the environment can read the variable. No program prints the key or writes it to a file or a log. The key is the cloud environment's own, with a small amount for testing, and Q revokes it at the end of the package. The address `api.anthropic.com` answered from the cloud session without a change to the network.

Decided by Q on 2026-12-06, before the first answer: in the settings of the cloud environment the key is named `MONEY_MAP_API_KEY`. This replaces the name `ANTHROPIC_API_KEY` in the decision above. A cloud session did not receive a variable of that name, likely because Claude Code uses it for its own sign-in. A new session receives `MONEY_MAP_API_KEY`; a session that only resumed after the change does not. The programs still read `ANTHROPIC_API_KEY`, and `.env` on Q's machine keeps that name. In a cloud session each run starts with `ANTHROPIC_API_KEY="$MONEY_MAP_API_KEY"` before the command, so the shell hands the key to the program without showing it.

### Other decisions

| Decision | Recommended | Reason | Alternative |
|---|---|---|---|
| Where the code lives | A new folder `extraction/`, which imports the SEC client and the quote check of `source_check/` and the cut of `collector/` | The packages before stay as they were reviewed. The shared parts are not copied | Extend `collector/`. One folder fewer, but two packages mix in it |
| How the program talks to the model | Anthropic's Python library `anthropic`, pinned to one exact version in `requirements.txt`. A new dependency | It sends the requests, repeats them after a passing error and reads the answers. Less code to read | Plain requests with Python's own `urllib`, as the SEC client does. No dependency, about 100 lines more |
| One request at a time, or the Batch API | The Batch API: the requests of a run go out together | Half the price. The answers come within 24 hours, mostly within an hour | One request at a time: simpler code and answers at once, at twice the price |
| Effort, how much the model thinks before it answers | Medium for every model | The same setting for all keeps them comparable. It is the default of Opus and Haiku | The default of each model: Sonnet's is high, with more tokens out |
| Which filings the chosen model answers | The 802 filings of 2026-12-01 to 12-04 | "Page v0" then has rows to show, and the model is tried on filings that nobody labelled | None. "Page v0" answers its first days itself |

Decided by Q on 2026-12-06: the recommended choice in every row.

## Open questions

None.

## New concepts

- **Instructions:** the text the model reads before each filing. Here they hold the rule, so the model labels under the same rule as a person.
- **Measurement set:** the filings whose reference labels the answers are compared with.
- **Tokens in and out:** the units in which the service counts text and sets the price. The model's thinking counts as tokens out.
- **Effort:** a setting that says how much the model thinks before it answers. More effort costs more tokens out.
- **Batch API:** many requests sent together and answered within 24 hours, at half the price.
- **Checksum:** a short fingerprint of a file. If one character changes, the fingerprint changes. Here it shows which instructions an answer was given with.
- **Spend limit:** a ceiling for what the account may spend in a month, set in the Claude Console. Requests above it are refused.
