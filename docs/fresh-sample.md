# The fresh sample: the results

Package 007, spec `specs/007-fresh-sample-and-walkthrough.md`. Labelled on 2026-12-07.

Every number comes from `docs/fresh-sample-numbers.md`. A program writes that file from the data files in `fresh_sample/data/` and the answers in `extraction/data/` (`python -m fresh_sample.report`), so each number can be recomputed. The links below go to the section of that file.

## The answers in short

| Question | Answer | Numbers |
|---|---|---|
| Does a person agree with the rows of the page? | After a second look, for 17 of the 19 rows. Q labels 1 row "no" where the model says "borderline", and 1 row "borderline" where the model says "yes". On his first reading, without knowing the model's answers, Q gave 4 of the 19 rows the model's label and labelled 12 "no" | [The rows of the page](fresh-sample-numbers.md#the-rows-of-the-page) |
| Did the model miss a deal? | Not in the sample. Q labels none of the 21 answers "no" as "yes", on the first reading or after the second look. He labels 1 of them "borderline", both times | [The answers "no"](fresh-sample-numbers.md#the-answers-no) |
| How much did the second look change? | Q and the model differed on 16 of the 40 filings. After the second look, Q's label is the model's for 13 of them. He kept his first label for 3 | [The second look](fresh-sample-numbers.md#the-second-look) |
| What follows under T9 and T10? | T9: Q labels 1 of the 19 rows "no". Band "0 to 4": the rows hold. T10: Q labels 0 of the 21 answers "no" as "yes". Band "0": nothing missed in the sample. In both bands "Schedule" is the next package. With the first labels, T9 would be 12 rows and fall in the band "5 or more" | [Thresholds](fresh-sample-numbers.md#thresholds) |

## Method

**The sample.** 40 filings of 2026-12-01 to 2026-12-04: the 19 rows of the page, 15 answers "no" whose text holds an AI word, and 6 answers "no" whose text holds none. A program drew them with the seed 20261207 (`python -m fresh_sample.draw`). It sent 76 requests to the SEC, all answered with status 200, and none to the model.

**The first labels.** Q read the rule, `docs/ai-deal-rule.md`. He then read each filing at the SEC from `docs/fresh-sample-list.md`, a list of 40 numbered filings in mixed order that says nothing about the model's answers. He read the documents the model read: the main document and the press releases. He sent his labels in the chat, and a program stored them as he wrote them (`python -m fresh_sample.label`). Nothing was compared before the last label was stored. `python -m fresh_sample.check` checks that order in the commits.

**The second look.** For the 16 filings where his label was not the model's, Q got the model's label, its quote and the link to the document, and gave a label again. His first labels stayed as they were. Both stand in `fresh_sample/data/labels_q.csv`.

**Which label counts.** The spec decided it before the first label: the thresholds and the page use the label after the second look, and both labels are shown in the numbers file.

## Where Q and the model still differ

| No. | Filing | The model | Q, both times | The model's quote |
|---|---|---|---|---|
| 20 | WEC Energy Group, 2026-12-04 | borderline | no | "Oracle is subscribing to a portion of the PPA throughout the end of the original agreement" |
| 28 | DataMeds AI, 2026-12-02 | yes | borderline | "relating to REBOOT’s intellectual property and artificial intelligence-based care management platform" |
| 35 | Aperture AC, 2026-12-03 | no | borderline | none: an answer "no" has no quote |

Filing 28 is the "yes" that Claude found likely wrong when it read the four "yes" of December in package 004 (`docs/extraction.md`, "Not measured"). Filing 35 is not on the page. The page shows only the model's "yes" and "borderline".

## What the first labels show

On the first reading Q was stricter than the model. In 15 of the 16 differences his label is lower than the model's: 11 times "no" where the model says "borderline", 3 times "borderline" where the model says "yes", and once "no" where the model says "yes". Once it is higher, for filing 35. Q gave no filing a "yes" on the first reading.

So the open question is not whether the model finds the passages. Q confirmed 13 of 16 once he had them in front of him. The open question is how much a filing must say before it is a "borderline". The model draws that line lower than Q did when he read alone.

## What follows

- By T9 and T10, "Schedule" is the next package. No package "Instructions, version 2" comes before it.
- The page shows, in each of the 19 rows, the model's label and the person's label after the second look. Under the accuracy it gives both numbers: how often the two agreed on the first reading, and how often after the second look.
- Not decided, and noted for a later package: the "borderline" rows are where a reader and the model part. A later version of the instructions could draw that line more sharply. This sample can no longer test such a version, because it would have been used to write it.

## Not measured

- **Whether the second look found slips or pulled Q towards the model.** Q saw the model's label and its quote, and 13 of his 16 labels became the model's. Both readings fit that number, and the data cannot tell them apart. This is why the first labels are kept and shown.
- **What the explanation of the rule changed.** After Q's first labels were stored and before the second look, Claude explained one reading of the rule to him in the chat: a loan is an agreement with the lender, and "borderline" needs the third condition to be unclear, not denied. This can have changed how Q read the rule the second time.
- **What Q remembered.** Q had seen the page before he labelled, so he may have remembered a row. He was asked not to open the page, the answers or the sample file until his last label was stored.
- **A second person.** One person labelled, on one day. How often two people agree under this rule is not known.
- **The share of missed deals among all answers "no".** Q read 21 of 782. With none missed among 15 filings with an AI word, the share there can still be up to 20.4 %. Among the 6 without one, up to 39.0 %. The two groups were drawn separately, so together they say nothing about all 782 ([Intervals](fresh-sample-numbers.md#intervals)).
- **Other filing days.** The sample holds four filing days of December 2026. The rows of later days are not checked by a person.
- **What stands in other exhibits.** Q read what the model read. A deal stated only in another exhibit is seen by neither.
- **The failed answer.** Snowflake's filing of 2026-12-02 has no answer and is not in the sample.
- **The rule itself.** The sample measures whether a person and the model agree under the rule. It does not measure whether the rule draws the right line.
