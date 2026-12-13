# The fields and their quality: the results

Package 009, spec `specs/009-fields-and-their-quality.md`. Measured from 2026-12-13 on.

Every number comes from `docs/fields-numbers.md`. A program writes that file from the data files in `fields/data/` (`python -m fields.report`), so each number can be recomputed. The links below go to the section of that file. What each field means is in `docs/fields.md`.

State on 2026-12-13: the measurement is complete. Claude Sonnet 5.5 answers the fields of the rows of the page. It recorded the fields of the 35 rows of 2026-12-01 to 12-11 on 2026-12-13, for 1.37 dollars, which count in the budget of the daily run, not in this package. In one row the check for names reported a person's name, so two of its fields, who pays and the amount, are held back.

## The answers in short

| Question | Answer | Numbers |
|---|---|---|
| Which model answers the fields? | Claude Sonnet 5.5. Under the rule of T13 the cheapest model that passes T14 and passes T13 with all five fields. Claude Haiku 5.5 failed with the status, Claude Opus 5.5 passed too and costs more | [The model for the fields](fields-numbers.md#the-model-for-the-fields) |
| How often is a field of Claude Sonnet 5.5 right? | In 59 to 63 of the 71 filings of the test set, depending on the field: the other party 62, who pays 60, the kind 63, the amount 63, the status 59. T13 asks for 57 | [Claude Sonnet 5.5 on the test set](fields-numbers.md#claude-sonnet-55-on-the-test-set) |
| Do the quotes stand in the filing? | 321 of the 326 quotes of Claude Sonnet 5.5 stand word for word in the document they name (98.5 %). T14 asks for 95 % | [Claude Sonnet 5.5 on the test set](fields-numbers.md#claude-sonnet-55-on-the-test-set) |
| How did the other models do? | Claude Haiku 5.5: four fields pass, the status agrees in 55 of 71 and fails. Claude Opus 5.5: all five pass, 63 to 68 of 71 | [The model for the fields](fields-numbers.md#the-model-for-the-fields) |
| Does a second model agree with the reference? | Claude Opus 5.5, recording the same 71 filings without seeing the reference, gives the reference's value in 63 to 68 of 71, depending on the field. On the rows where it does, Claude Sonnet 5.5 agrees in 56 of 63 (the status) to 62 of 67 (the amount) | [The cross-check of the reference](fields-numbers.md#the-cross-check-of-the-reference) |
| Did the first request miss deals? | None found. Claude Sonnet 5.5 read a second time the 317 answers "no" of 2026-12-01 to 12-11 whose text holds an AI word. It called none "yes" and 2 "borderline". T15: 0, no missed deal found | [T15: the missed deals](fields-numbers.md#t15-the-missed-deals) |
| Does the check for names catch a person as the other party? | It reported all 30 invented people of set C, and none of the 75 companies of set D. T16 passes: the name of the other party is stored when the check passed it | [T16: no person in a field](fields-numbers.md#t16-no-person-in-a-field) |
| What did it cost? | 11.91 dollars in the run logs, and about 0.05 dollars for one single request to Claude Opus 5.5 that tested whether the account had credit again. Of the 13 dollars of the package: the second reading 6.52 of its 8, the fields about 5.44. Q decided that the fields may go above their 5 dollars to measure Claude Sonnet 5.5 | [The cost](fields-numbers.md#the-cost) |
| What does it cost each day? | Claude Sonnet 5.5 is asked once for each new row, about 4 rows a filing day. With about 20,700 tokens in and 400 out per filing, at the price without a batch, that is about 4.5 cents a row and 18 cents a filing day. It counts in the 15 dollars a month of the daily run. An estimate from the test set, not measured | |

## Method

**The fields.** Five fields describe the one agreement that earns the filing its label: the other party, who pays, the kind of deal, the amount and the status. They were written down in `docs/fields.md` before a model was asked.

**The reference.** Claude recorded the fields of 85 filings by hand, from their text: the 35 rows of the page of 2026-12-01 to 12-11, and 50 other filings of the measurement set of package 004 that the model labelled "yes" or "borderline". 14 of the 50, drawn with the seed 20261213, were set aside for writing the instructions. The other 71 are the test set. Every number of T13 and T14 counts only these.

**The instructions.** Claude wrote `fields/instructions.md` and tried it on the 14 filings set aside. It was not changed after that trial, and not after the first request for the test set. `python -m fields.check` checks that every answer of the test set was given with the instructions as they stand.

**The answers.** The model got the label of the filing and its cut, the main document and the press releases, as in the first request. It answered the five fields in a fixed form, each with a quote and the document the quote is from. A program checks each quote word for word. A value whose quote is not found is not stored, and counts as wrong.

**Is a field right (T13).** A field agrees when its value is the reference's value. For the other party after lower case, without punctuation and without words such as "Inc." and "Corp.", the name has to be one of the spellings the reference lists. For the amount the same kind, number and unit.

**The second reading (T15).** Claude Haiku 5.5 answered 1,836 filings of 2026-12-01 to 12-11 with "no". The 317 whose text holds an AI word were read a second time with the instructions of the first request. The spec names Claude Opus 5.5 for that, and Claude Sonnet 5.5 if the estimate for Opus is above 8 dollars. It was 14.40 dollars, so Claude Sonnet 5.5 read.

**No person in a field (T16).** Before the name of the other party is stored for a row of the page, Claude Haiku 5.5 is asked whether it is the name of a person. The two test sets were committed before the first question.

## Where the models and the reference differ

The numbers file lists each differing field of each model with both values. The status differs most often: Claude Haiku 5.5 differs from the reference in 16 of the 71 filings, Claude Sonnet 5.5 in 12, Claude Opus 5.5 in 8. Claude Haiku 5.5 and Claude Opus 5.5 mostly say "definitive" where the reference says "unclear" or "change to an earlier agreement": 15 of 16 times, and 6 of 8. Claude Sonnet 5.5 differs both ways: 4 times it says "definitive", 8 times another value, most often "change to an earlier agreement" where the reference says "definitive". Whether the reference or a model reads these filings right, no person looked.

The account ran out of credit while the measurement ran. The first batch of Claude Opus 5.5 was refused for that reason, cost nothing and holds no answer. Its row stays in the run log. Q added credit, and the batch was sent again.

## Not measured

- **Whether the reference is right.** Claude recorded it, and no person checked it. Q decided on 2026-12-12 that a second Claude model checks it in his place. A mistake that both Claude models make stays hidden.
- **Whether the instructions are flattered.** Claude, who wrote the instructions, had also recorded the reference of the test set, so it had seen those rows before it wrote them. It did not look at them while writing, and the instructions were not changed after the trial on the 14 filings set aside.
- **The quotes of the measurement.** The answers for the sets are not shown on the page and did not go through the check for names. Claude read each of their quotes and names before they were committed, as in package 004. No program checks that.
- **Descriptions of a party.** Where a filing only describes the other side, such as "a leading AI laboratory", the model's words agree only if they are one of the spellings the reference lists. A description with other words counts as wrong.
- **Further agreements.** The mark whether a filing reports more agreements is stored and not measured.
- **The model in the daily run.** Claude Sonnet 5.5 was measured with a batch. The daily run asks it one filing at a time. The answers should be the same; that is not measured.
- **Missed deals beyond the second reading.** A deal in a filing whose text holds no AI word was not read a second time. A deal that both Claude Haiku 5.5 and Claude Sonnet 5.5 miss is not found. Claude Sonnet 5.5 read in place of Claude Opus 5.5, for cost.
- **Other filing days.** The test set holds filings of November 2026 and of 2026-12-01 to 12-11, and some older deals of the measurement set.
