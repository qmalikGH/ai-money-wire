# What the 6-K and the 10-Q added (package 011)

Spec: `specs/011-more-sources.md`. The numbers: `docs/sources-numbers.md`, written by `python -m sources.report`. The check: `python -m sources.check`.

## The answers in short

- **The run reads two more forms.** Since package 011 the run reads every 6-K and 10-Q, with their amendments, besides the 8-K. The back-fill read them from 2026-12-01 to 2026-12-11: 998 6-Ks and 183 10-Qs.
- **The filter keeps the deals of a 10-Q (T18).** It kept 6 of the 7 quotes of package 001 from a 10-Q, so the run reads 10-Qs through it. It keeps about a tenth of a 10-Q.
- **The package cost 4.58 dollars, above its limit of 4.** The estimate in the spec was too low (below).
- **The running cost was estimated too low too (T19).** The 6-K and the 10-Q would add about 20 dollars in a month like November 2026, not 5 to 8. Most of it came from a few very long 6-Ks. Q decided on 2026-12-13 that a 6-K longer than 60,000 characters goes through the filter as well. Then the estimate is about 12 dollars for such a month.
- **The model labels too much of the new forms "borderline".** Claude read the 23 filings of the new forms the model labelled "yes" or "borderline". Claude gives the same label to 5. The other 18 are mostly the purchase of a company that uses AI, which the rule labels "no". Of 20 drawn answers "no", Claude labels 19 "no"; the 20th, a quarterly report of NVIDIA, holds deals the rule labels "yes".

## What was built

- `sources/filter.py`: the filter. A paragraph is kept if it holds a word of an agreement and an amount or an AI word, at most 60,000 characters, the paragraphs with an AI word first.
- The Collector (`collector/collect.py`) lists the 6-K and the 10-Q with their amendments. A 10-Q, and since Q's decision a 6-K longer than 60,000 characters, keeps what the filter keeps. A filing of which the filter keeps nothing is stored as "nothing kept" and is not fetched again.
- The daily run's log gives the cost of each form (the table `daily_runs`, columns `cost_8k`, `cost_6k`, `cost_10q`).
- The page shows the rows of all forms in one table, each with its form, names the forms and counts them, and says that the accuracy was measured on 8-Ks.
- `sources/t18.py`, `sources/november.py`, `sources/backfill.py`, `sources/reading.py`, `sources/recut.py`, `sources/report.py` and `sources/check.py`: the measurements, the back-fill, the reading list, the re-cut of the long 6-Ks, the numbers file and the check.

## T18: the filter keeps the deals

The filter ran on the 5 10-Qs of package 001 that hold its 7 quotes from a 10-Q. It kept 6. The one it missed, an expansion of CoreWeave's contract with OpenAI, stands in a paragraph without an AI word ("cloud computing capacity"), late in a 10-Q of 430,289 characters. The filter kept 59,980 characters of it, up to its limit, and the paragraphs with an AI word came first. A higher limit, or the paragraphs with "billion" first, would have kept it. That is a decision of Q, not of this package.

## The back-fill and its cost

The daily run read the 6-Ks and 10-Qs of 2026-12-01 to 12-11 in two runs by hand. The first cost 4.5763 dollars, the second 0.0005. The labels cost about 2.1 dollars, the fields of the new rows 2.45. The fields are read by the larger model, and most of their cost went to two very long 6-Ks. The spec had estimated the package at no more than 4 dollars without counting the fields of the new rows at their real size. Criterion 10 of the spec therefore shows the cost as above the limit.

1,244 requests went to the SEC, of the 4,000 allowed.

## T19 and the long 6-Ks

T19 takes the cost per filing of each form from the back-fill and the count of each form in November 2026, the busiest month known. The 6-K: about 11.60 dollars a month, the 10-Q about 8.63, together about 20 dollars more than the 8-K's 8. At 15 dollars the run asks the model nothing more until the month ends, so in such a month the page would stand still from about its middle on.

Of the 990 6-Ks the back-fill fetched, 106 held more than 60,000 characters. They cost 3.34 of the 4.14 dollars of the 6-K. Ten of them were too long for the model. Q decided on 2026-12-13: a 6-K longer than 60,000 characters goes through the filter. `sources/recut.py` marked the ten to be fetched and cut anew; the filter kept nothing of 8 of them, and 2 were answered. The 6-Ks the back-fill read whole keep their answers.

With the filter, an estimate: about 3.50 dollars a month for the 6-K, and about 12 dollars for the 6-K and the 10-Q in a month like November 2026. With the 8-K, a quiet month comes to about 13 dollars, a month after the end of a quarter (February, May, August, November) to about 20, and in such a month the run stops in its last week. 4 answers "borderline" from long 6-Ks would not have been found; none is clearly an AI deal.

## Claude reads the new rows

Claude labelled the filings of the reading list under the rule, without the model's label in front: every 6-K and 10-Q the model labelled "yes" or "borderline" (23), and 20 answers "no" whose cut holds an AI word, drawn with the seed 20261214.

- **Yes or borderline: Claude gives the model's label to 5 of 23.** The one "yes", a quarterly report of Snowflake with a purchase commitment of 390 million dollars to an AI service provider, holds. Four "borderline" hold. 18 are "no" for Claude: 10 are the purchase of a company, or of a stake in one, that uses AI; the others name AI only in the description of a company, or in an agreement about something else.
- **No with an AI word: 19 of 20.** The 20th is NVIDIA's quarterly report. It reports, among other things, credit support guarantees of up to 105 billion dollars for the data centre leases of an OpenAI affiliate, and a license agreement with Poolside for 6.6 billion dollars. The filter kept these paragraphs; the model answered "no".

The accuracy of the model was measured on 8-Ks (package 004). On the new forms it labels many purchases of companies "borderline". The page shows these rows, and each costs a reading of its fields by the larger model as well.

## Corrections in the data

- **"NT 10-Q" is not a 10-Q.** The daily index lists the notice that a 10-Q comes late as "NT 10-Q". The Collector read it as a 10-Q, for 7 filings of the back-fill, and the count of November held 261 of them. The Collector and its check now leave the form out. The 7 rows went with the next listing of their day, and the count of November was made again from the cached indexes.
- **No stored row of an 8-K changed.** The back-fill asked once more for one 8-K of 2026-12-04 whose answer had failed, and got an answer. The spec changes no stored row of an 8-K, so that answer and the row of fields read after it were taken out again, and the row stands as it did when the spec was approved. The logs of what was asked stay.

## Not measured

- The accuracy of the model on 6-Ks and 10-Qs. Claude's reading is a look at 43 filings, not a measurement against a reference.
- The cost with the filter for long 6-Ks is an estimate from the back-fill. The daily run's log gives the real cost from now on.
- Whether the filter misses deals in 10-Qs other than the 5 of T18.

## Open points for Q

1. The model's "borderline" on the new forms: 18 of 23 are "no" for Claude. Each such row shows on the page and costs a reading of its fields. A change, for example to the instructions or to which rows get fields, would need a spec of its own. Q decided on 2026-12-13: not now. The accuracy is checked at the end, once the run has read the new forms for some weeks, and reworked only if it is really poor.
2. The filter's limit of 60,000 characters missed one quote of T18. A higher limit, or the paragraphs with "billion" first, is a decision for later.
3. The instructions of the first request still say "8-K or 8-K/A". Changing them would ask every answer again, so the spec leaves them.
4. In January 2027, after the first month with the new forms, Claude reads the cost of each form in the daily run's log and tells Q.
