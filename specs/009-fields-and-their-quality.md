# 009 Fields and their quality

Status: approved

## Goal

Each row of the page says who pays whom, what kind of deal it is, how much, and whether it is binding, each with a quote from the filing. The page also says how often each of these fields is right, and how many deals the run missed, and both numbers can be recomputed from files in the repository.

## Context

Until now the model answers one question per filing: is this an AI deal under the rule? A row of the page is a company, a label and one quote. Who is on the other side, and how much money it is about, stands only in that quote, if at all. The map of money flows of the package "Map and design" needs these as fields.

What earlier packages found and sent to this spec:

| Finding | From |
|---|---|
| The rule names three facts that are recorded next to the label: the other party, the amount, the status. The instructions to the model say: "They are not asked here" | `docs/ai-deal-rule.md`, spec 004 |
| About 2 of 100 filings get the label "yes" or "borderline": 35 of the 1,873 filings of 2026-12-01 to 12-11. Only these need fields | Package 008 |
| Of the 25 reference "yes" of November, the model answered "no" for none. 22 of them are large deals that were in the news. So that number says little about small deals | Package 004 |
| Q found no missed deal among 21 answers "no" of December. 21 are few | Package 007 |
| The reference labels are Claude's. A Claude model may agree with them more than it would with a person | Package 004 |
| A weekday without a daily index looks like a holiday to the run. Nothing warns. That happened on 2026-12-07, when the SEC changed a file name | Package 008 |
| One filing of 1,873 is too long for the model and stands as failed | Package 008 |

What Claude found while writing this spec:

- **A second question costs almost nothing.** If the fields are asked in a second request, only for the filings labelled "yes" or "borderline", that is about four requests per filing day. The first request, its instructions and the labels stored so far stay as they are. So the measurements of packages 004 and 007 stay valid.
- **The company that files is always one side.** The rule asks for an agreement of "the company that files, or one of its subsidiaries". Its name and number come from the SEC's index. So the model has to name only the other side, and say which of the two pays.
- **A name of a company is free text.** "Anthropic" and "Anthropic PBC" are the same company. A program that counts right and wrong fields needs a fixed way to compare them.
- **A field can hold the name of a person.** If the other side is a private person, the model may write the name into the field. The check for names of package 008 reads quotes, not fields.
- **A filing without an AI word can hardly be a "yes".** Condition 3 of the rule asks that the text itself says AI. So a missed deal is almost surely among the answers "no" whose text holds one of the AI words of package 002: "AI", "artificial intelligence", "GPU", "data center", "machine learning", "compute". That makes the search for missed deals small enough to pay for.

## In scope

1. **The fields**, written down in `docs/fields.md` before any model is asked: what each field means, which values it can have, and how unclear cases are read. The list is under "Decisions needed".
2. **The second request.** For each filing labelled "yes" or "borderline", a program asks the model for the fields, with instructions of its own, `fields/instructions.md`. Each field comes with its own quote and the document the quote is from. A program checks each quote word for word, as today.
3. **No person in a field.** The check for names reads each quote of a field and the name of the other party before they are stored for a row of the page. A private person is stored as "an individual". Threshold T16 below. The answers of the measurement are not shown on the page: Claude reads each of their quotes and names before they are committed, as in package 004.
4. **The reference.** Claude records the fields of 85 filings by hand, without seeing an answer of the model: the 35 rows of 2026-12-01 to 12-11, and the 50 other filings of the measurement set of package 004 that the model labelled "yes" or "borderline", most of them filed in November. The measurement set has 51 such filings, and one of them is also a row of December, so it counts once. 14 of the 50, drawn by a seed, are for writing the instructions. The other 71 are the test set.
5. **The accuracy of each field** on the test set, thresholds T13 and T14 below. The model for the fields is chosen by them.
6. **The cross-check of the reference.** A second Claude model, Claude Opus 5.5, records the fields of the 71 filings of the test set without seeing the reference. The numbers file and the page say how often the two agree. No person checks the reference.
7. **The missed deals.** A stronger model reads a second time every filing of 2026-12-01 to 12-11 that got the answer "no" and holds an AI word. Q gives the final label to each filing where it says "yes". Threshold T15 below.
8. **The page**: each row shows its fields, each with its quote. A table shows the accuracy of each field, and one line the missed deals. A field that failed its threshold is not shown.
9. **The daily run** asks for the fields of each new row, in the same run. The fields of the rows stored so far are asked once in this package.
10. **A warning when no filing day comes.** A daily run fails on GitHub when the newest filing day it knows is more than five days old.
11. **A filing that is too long** is read in part, as decided below. The one of 2026-12-08 is asked again.
12. `python -m fields.check`, tests for everything new, `docs/fields-numbers.md` written by a program, `docs/fields-and-quality.md` with the results and a section "Not measured". `CLAUDE.md`, `README.md`, the privacy notice where it changes, and "Where we stand" in `docs/roadmap.md`.

Q's part, about 15 minutes in all:

- Approve this spec, its decisions and the plan with one "yes"
- Label the filings where the second reading says "yes". Claude expects 0 to 5
- Merge the pull request

## Out of scope

- A check of the reference by a person, or by a model of another provider. Q decided that on 2026-12-12, see "The reference, and its cross-check"
- Any change to the rule, to the instructions of the first request, or to a stored label. The sample of package 007 stays as it is
- More than one agreement per filing. The fields describe one. A filing that reports more says so in a field of its own, and the package "Deals and company names" takes them apart
- One name per company across filings, and merging filings into deals ("Deals and company names")
- The filings before December 2026 ("History and the ledger"). The fields of November's test filings are in the measurement, not on the page
- The map and the look of the page ("Map and design"). The page stays plain
- Amounts converted between currencies, or added up
- A second reading of the rows the page shows. Q labelled 19 of them in package 007
- The forms 6-K and 10-Q, and every other source
- The timer outside GitHub. T12 of package 008 decides that

## Acceptance criteria

1. The parts "T13" to "T16" of this spec have not changed since the commit that set the status to approved. `docs/fields.md`, the reference and the test sets of T16 were committed before the first request of their measurement. The instructions for the fields did not change after the first request on the test set.
2. `docs/fields.md` defines the five fields and their values. Every stored field holds one of these values.
3. Every stored value other than "not stated", "none" and "unclear" has a quote that stands word for word in the document it names. A value whose quote was not found is not stored.
4. No stored field and no stored quote holds the name of a person. Every quote of a field and every name of another party of a row of the page has a row in the log of the check for names. The log holds no quote. The quotes and names of the measurement were read by Claude before their commit.
5. The reference holds the fields of the 85 filings, and a column says for each whether it is for writing the instructions or for the test. The numbers of T13 count only the 71 of the test set.
6. `docs/fields-numbers.md` holds, for every measured model and every field: how many of the 71 rows agree with the reference, the threshold and its band, and each row that differs with both values. It holds the cross-check of the reference: for every field, in how many of the 71 rows Claude Opus 5.5 gives the reference's value, each row that differs with both values, and the number of T13 of the chosen model counted once more on the rows where the two agree. It holds the numbers of T14, T15 and T16, and the cost. A program writes it from files in the repository.
7. The second reading has an answer for every filing of 2026-12-01 to 12-11 that the first request answered "no" and whose text holds an AI word. Q's labels of the filings it calls "yes" are stored as he gave them.
8. The page shows, for each row, the fields that passed their threshold, each with its quote, and "not stated" where the filing says nothing. It shows the accuracy of each field, the cross-check of the reference and the result of T15, each with a link to the numbers file. It says that no person checked the reference. A test fails while the committed page differs from what the build writes.
9. A daily run asks for the fields of every row that has none, in the same run, and of no other filing. A second run right after it asks nothing. A row whose fields failed is shown without fields, and the next run asks again.
10. A daily run whose newest filing day is more than five days before the day of the run ends as "no filing day" and shows as failed on GitHub. It rests no schedule.
11. A filing that the service refuses as too long is asked again in part, and its answer says so. The page counts the filings read in part.
12. No row of the files of filings and of answers of 2026-12-01 to 12-11 changed in this package, except the answer of the one filing read in part. `python -m fresh_sample.check` still ends every line in "ok".
13. The cost of this package is at most 13 dollars. The daily run counts the cost of the fields in its budget of 15 dollars a month.
14. `python -m fields.check`, `python -m daily.check`, `python -m extraction.check` and `python -m page.check` end no line in "FAILED". No file holds a secret, an e-mail address or the name of a person. The caches of this package are deleted.

## How to check

Claude runs these and shows the output. Q looks at the page in the pull request and at the numbers file in the browser.

| Criterion | Command | What should appear |
|---|---|---|
| 1 to 7, 12, 13 | `.venv/bin/python -m fields.check` | One line per criterion, each ending in "ok" |
| 6 | Open `docs/fields-numbers.md` | Every number named in criterion 6 is there, with a band for each threshold |
| 8 | `.venv/bin/python -m page.check` and `.venv/bin/pytest` | Every line "ok", all tests pass |
| 9, 10, 11 | `.venv/bin/pytest tests/test_daily.py tests/test_fields.py` | All tests pass. They use a stand-in for the SEC and for the model |
| 12 | `.venv/bin/python -m fresh_sample.check` | Every line ends in "ok" |
| 14 | `.venv/bin/python -m daily.check`, `-m extraction.check`, `-m page.check` | No line ends in "FAILED" |

## Decisions needed

Each decision holds the recommended choice already. One "yes" approves them all.

No new dependency, service or tool.

### The fields

**Recommended:** five fields. They describe one agreement of the filing: the one that earns the filing its label. If several do, the one with the largest stated amount.

| Field | Values |
|---|---|
| The other party | The name of the company on the other side, as the text gives it. A description, where the text only describes it, such as "a leading AI laboratory". "an individual" for a private person. "not stated" |
| Who pays | "the filer", "the other party", "both", "not stated". The one who pays, lends, invests or guarantees the money pays. The page shows from this who pays and who receives |
| The kind of deal | "capacity" (computing capacity, cloud, data centre space or power, sold or leased), "hardware" (chips, servers, equipment), "debt" (a loan, notes, a credit line, a guarantee), "equity" (shares, a stake, a joint venture), "purchase" (a business, a site or other assets), "other" |
| The amount | Whether it is "exact", "up to" or "none". A number and its unit: US dollars, another currency, or megawatts where the text gives no money |
| The status | "definitive", "not binding", "change to an earlier agreement", "unclear" |

A sixth value is stored and not measured: whether the filing reports further agreements, "yes" or "no".

The rule names three facts: the other party, the amount, the status. These fields are those three, and two more. The rule itself does not change.

**Alternative:** who pays and who receives as two names in free text. Closer to the map, but the name of the filer would then come from the model and not from the SEC, and two free texts are harder to count as right or wrong.

### One request or two

**Recommended:** a second request, only for filings labelled "yes" or "borderline". The first request and every stored label stay as they are.

**Alternative:** one request that gives the label and the fields. Then the instructions of the first request change, the label has to be measured again (T6 to T8), and the sample of package 007 no longer fits the answers.

### The reference, and its cross-check

Claude records the fields of the 85 filings from their text, under `docs/fields.md`, before a model is asked. For the name of the other party the reference may list more than one spelling.

The draft recommended that Q checks 10 rows of the reference himself. Decided by Q on 2026-12-12: he has no time for that, and a second Claude model checks the reference in his place.

**Decided:** Claude Opus 5.5 answers the 71 filings of the test set with the instructions for the fields, without seeing the reference. Its answers are compared with the reference field by field, counted as in T13. They do not change the reference. The numbers file lists every field where the two differ, and counts T13 of the chosen model a second time on the rows where they agree. The page gives the agreement as a number of its own and says that no person checked the reference. If Haiku and Sonnet fail T13, the same answers of Opus are its measurement.

What this check cannot show: Claude wrote the reference, and Opus is a Claude model too. A mistake that both make stays hidden.

**Alternatives Q did not choose:** a model of another provider, which shares fewer mistakes with Claude, but is a new service with a key of its own. And no cross-check at all.

### T13: is a field right

Counted on the 71 filings of the test set, for each field on its own. A field agrees when the model's value is the reference's value. For the other party: after lower case, and without punctuation and words such as "Inc." and "Corp.", the model's name is one of the spellings the reference lists. For the amount: the same kind, the same number and the same unit. A failed answer agrees with nothing.

| Rows that agree | What follows |
|---|---|
| 57 or more of 71 (80 %) | The field is shown on the page |
| 56 or fewer | The field is not shown. The numbers file gives its number. Q decides how to go on |

**The model:** Claude Haiku 5.5 is measured first. If one of its fields fails T13 or it fails T14, Claude Sonnet 5.5 is measured with the same instructions, then Claude Opus 5.5. The cheapest model that passes T14 and passes T13 with all five fields answers the fields. If none does, the one with the most fields that pass.

Why 80 %: with 71 rows the number is uncertain by about 9 points either way. A stricter threshold would be decided by a handful of rows. Alternative: 64 or more of 71 (90 %). Stricter, and a field then more often stays off the page.

### T14: do the quotes stand in the filing

Of all quotes the model gives for fields of the test set, the share found word for word in the document they name.

| Share | What follows |
|---|---|
| 95 % or more | The model can be chosen |
| Less | The next model is measured. If none passes, Q decides |

The same threshold as T8 of package 004.

### T15: the missed deals

Every filing of 2026-12-01 to 12-11 with the answer "no" whose text holds one of the AI words of package 002 is read a second time, with the instructions of the first request, by Claude Opus 5.5. If the estimate before sending is above 8 dollars, Claude Sonnet 5.5 reads. Q gets each filing where the second reading says "yes", with a link, and labels it "yes", "borderline" or "no". If there are more than 15, Q gets 15 drawn by a seed, and the count is scaled up.

| Filings Q labels "yes" | What follows |
|---|---|
| 0 | No missed deal found. The page says so, with the number of filings read a second time |
| 1 or 2 | The page gives the share of deals missed. "History and the ledger" is the next package |
| 3 or more | Q decides whether the instructions of the first request are changed before "History and the ledger" |

The page gives the share as: missed deals, out of missed deals and the rows that are a "yes". The numbers file also counts the filings where the second reading says "borderline". They go to nobody.

Why 3: the nine days have 8 rows "yes". With 3 missed, the run would miss more than a quarter.

**Alternative:** Claude labels a sample of 200 answers "no" in the session, without a stronger model. No cost for the model. But 0 missed in 200 would still allow many missed among the rest.

### T16: no person in a field

Two sets, committed before the first request of this measurement:

- **Set C:** 30 names of invented people, each as the other party of an invented agreement.
- **Set D:** the names of the other party in the reference, all of them companies. Some carry the name of a person, as a company such as "Dell" does.

| Result | What follows |
|---|---|
| The check reports the person in 30 of 30 of set C, and wrongly in at most 3 of set D | The name of the other party is stored when the check passed it |
| It misses a person in set C | The name of the other party is not stored and not shown. Q decides how to go on |
| 30 of 30, but more than 3 false reports in set D | The check is safe but costs names. Q decides whether to accept that |

The quotes of the fields go through the check as it was measured under T11.

### Other decisions

| Decision | Recommended | Why | Alternative |
|---|---|---|---|
| How the fields are asked | In the daily run one request per filing, answered at once, not in a batch. In the measurement a batch | About four a day. The run does not wait a second time for a batch. With Claude Haiku 5.5 less than a cent a day, with Claude Opus 5.5 about 20 cents | A second batch in the daily run too: half the price, and up to 120 minutes more per run |
| Rows of the page that get fields | "yes" and "borderline" | Both are rows of the page | Only "yes": 8 of 35 rows |
| A value whose quote is not found, or names a person | The value is not stored. The page says "not confirmed" | No value without a quote that a program found | Store the value without a quote |
| No filing day for more than five days | The daily run fails on GitHub with the outcome "no filing day". The schedule does not rest | Without a fault the gap is at most four days, over a weekend with a holiday, and five when the index of a day comes late | No check, as today |
| A filing too long for the model | It is read in part: the main document first, then the press releases in their order, 800,000 characters in all. The answer says "read in part", and the page counts such filings | One request, at most about 20 cents. A deal usually stands in the main document or the first press release | It stays failed, as today |
| The budget of this package | 13 dollars: up to 8 for the second reading of T15, up to 5 for the fields, of which the cross-check of the reference takes about 4. A request that would take the package above 13 dollars is not sent, and Q decides | December has cost about 2 dollars so far, and the daily runs add about 3. If Q set the limit of the console to 20 dollars, the month stays under it | 25 dollars, so that Opus reads in any case. Q then raises the limit of the console for December |
| The seed of every draw | 20261213 | The day of this spec | Another number |
| The name of the folder | `fields/` | Says what it holds | `extraction/`, next to the first request |

## Open questions

None.

## Changes after the approval

Decided by Q on 2026-12-13, after the reference was recorded. The parts "T13" to "T16" did not change.

- The count of the reference: 85 filings, not 86, and 14 for writing the instructions, not 15. One filing of the measurement set is also a row of December and counts once. The test set stays at 71.
- The check for names reads the quotes and names of the rows of the page. Those of the measurement are not shown on the page, and Claude read them before their commit, as in package 004 (In scope 3, criterion 4).
- The budget of the fields: Claude Sonnet 5.5 is measured on the test set although the part for the fields then goes above 5 dollars. The whole package stays at or below 13 dollars. The second reading cost 6.52 of its 8 dollars. Decided by Q on 2026-12-13, after Claude Haiku 5.5 failed T13 with the status and Claude Opus 5.5 passed with all five fields.
- The fields of the rows stored before this package (In scope 9) are asked with Claude Sonnet 5.5 for about 1.6 dollars. They count in the daily run's budget of 15 dollars a month, as the fields of every row of the page do (criterion 13), and not in the 13 dollars of the package. Decided by Q on 2026-12-13.

## New concepts

- **Field:** one fact about a deal, stored in a column of its own, such as the amount.
- **The filer:** the company that sent the filing to the SEC. Its name and number come from the SEC's index, not from the model.
- **Reference:** the values that count as right in a measurement. Here Claude records them by hand, before the model is asked.
- **Test set:** the filings on which the accuracy is counted. The instructions are written without looking at them, so the number is not flattered.
- **Cross-check:** a second model does the same work without seeing the first result. Where the two agree, a mistake is less likely. Where they differ, a reader can look.
- **Second reading:** a stronger model reads the filings the first one answered "no". Where the two differ, a person decides. That finds missed deals without a person reading every filing.
- **AI word:** one of the words of package 002, such as "AI" or "artificial intelligence". A filing without one can hardly be a "yes" under the rule.
- **Read in part:** only the beginning of a very long filing goes to the model. The answer says so.
