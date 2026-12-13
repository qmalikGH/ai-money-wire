# Extraction of one field: the results

Package 004, spec `specs/004-extraction.md`. Measured on 2026-12-06.

Every number comes from `docs/extraction-numbers.md`. A program writes that file from the data files in `extraction/data/` (`python -m extraction.report`), so each number can be recomputed. The links below go to the section of that file.

## The answers in short

| Question | Answer | Numbers |
|---|---|---|
| Can a model label filings under the rule? | Yes. Claude Haiku 5.5 passes all three thresholds. T6: it answers "yes" for 22 of the 25 reference "yes", and "borderline" for the other 3. T7: it answers "yes" for none of the 288 reference "no". T8: 49 of its 51 quotes stand word for word in the document they name (96.1 %). No answer failed | [Haiku on the measurement set](extraction-numbers.md#claude-haiku-55-on-the-measurement-set) |
| Which model answers the daily run? | Claude Haiku 5.5, by the rule Q decided: the cheapest model that passes, at most 25 dollars a month. One month is estimated at 6.65 dollars with the Batch API. Sonnet and Opus were not measured, because Haiku passed in the first round | [The choice of the model](extraction-numbers.md#the-choice-of-the-model) |
| How often is a filing day's "yes" wrong? | In part R, Haiku answers "yes" for the one reference "yes" and for none of the other 199 filings: 1.6 right "yes" per filing day (95 % interval 0.3 to 9.1) and 0.0 wrong ones (interval 0.0 to 6.2) | [Right and wrong "yes"](extraction-numbers.md#right-and-wrong-yes-per-filing-day-from-part-r) |
| What did Haiku answer for December? | Of the 802 filings of 2026-12-01 to 12-04: 4 "yes", 15 "borderline", 782 "no", and 1 failed. All 19 quotes stand word for word in their documents. When this was measured, nobody had labelled these filings (see "Not measured"). In package 007 a person labelled a sample of them: `docs/fresh-sample.md` | [The filings of 2026-12-01 to 12-04](extraction-numbers.md#the-filings-of-2026-12-01-to-12-04) |
| What did the package cost? | 1.02 dollars of the 60 budgeted: 0.05 for the trial, 0.35 for the measurement, 0.61 for December and less than a cent for asking the failed filing again. From December's answers, one month costs about 4.76 dollars with the Batch API | [Cost of the package](extraction-numbers.md#cost-of-the-package) |

## Method

**The instructions.** `extraction/instructions.md`: the task, `docs/ai-deal-rule.md` word for word with its five examples, the seven readings of "How the rule was read" without the names of companies, and the form of the answer. Their checksum `3322049ecfccade7` is stored with every answer. They were committed before the trial and not changed after it.

**The trial.** On 2026-12-06 Claude Haiku 5.5 answered 5 filings of 2026-12-01: the first three by accession number whose cut holds an AI word, and the first two without one. To find them, the program fetched 16 cuts. All 5 answers were "no", and Claude checked them: the three AI words stand in a list of risks, in the company's own use of AI, and in "computes" in a note on pensions. Each answer had 18 tokens out, and the trial cost 0.05 dollars. It showed no reason to change the instructions. Its answers were deleted with the cache, and its run stays in the run log.

**The measurement.** The 332 filings of the measurement set, fetched again from the SEC with one request each, all answered with status 200 (the table `sec_requests`; until spec 014 the request log of the answers). Every request went out in one batch through the Batch API, with effort "medium" and the fixed form of the answer. The batch was answered within minutes.

**What the model gave back.** 92 of the 332 answers have more than 18 tokens out: there the model thought before it answered. On average an answer "yes" took 638 tokens out, a "borderline" 855 and a "no" 58.

**The quote check.** As in package 002: a quote counts as found when it stands word for word in the document it names, where only the kind and the number of spaces and line breaks may differ. Claude read all 51 quotes of a "yes" or "borderline" before they were committed. None names a person. "Jane Street" in one quote is the trading firm. The two quotes not found both copy a straight apostrophe (') where the filing has a curly one (’): "Technologies’" and "Humanyze’s".

**December.** Claude Haiku 5.5 answered every filing that the Collector fetched for 2026-12-01 to 12-04, one run per day, with the same instructions and settings: 802 filings. 785 cuts were fetched from the SEC again, all with status 200. The other 17 were in the cache: the 16 of the trial, and one filing of 2026-12-01 that is also in part K of the measurement set (Hut 8's lease, "yes" in both). With the trial and the measurement, the package sent 1,133 requests to the SEC, at most 332 in one run. An answer in December took 53 tokens out on average. Claude read the 19 quotes of December before they were committed. None names a person.

**The failed answer.** Snowflake's results of the quarter (2026-12-02) failed in the first run because the quote had more than 30 words. The program asked for it twice more, and each time the quote was too long. It stays failed with this reason, as criterion 4 allows. Since package 006 the answer program keeps the label of such an answer and does not store the quote (spec 006, "A quote of more than 30 words"). This filing keeps its failed answer until the next run for 2026-12-02 asks again.

## Where Haiku and the reference differ

Haiku and the reference give the same label to 320 of the 332 filings. In the 12 others, Haiku is more often one step higher than the reference (8 times) than one step lower (4 times). It never gives "yes" where the reference says "no", or the other way round.

| Reference | Haiku | Filings | What they have in common |
|---|---|---|---|
| no | borderline | 8 | A merger, a purchase or an investment, where the business or the software is described with AI: Lumentum's merger with Marvell, an investment in QAI Labs, a merger with Tensor Networks, Presidio's purchase of oil and gas businesses, software assets of Humanyze, Dropbox's purchase of Tigris Data, a stake in an AI film studio, Alphega's smart-city platform. The reading "Buying a business or software" says "no" when the business only uses AI, and the reference followed it. Haiku gives "borderline" as soon as the text describes the business with AI |
| yes | borderline | 3 | All three are deals of part K: AMD's partnership with Anthropic for up to 2 gigawatts of GPUs, Akamai's cloud commitment with Anthropic, and Applied Digital's bridge loan for its AI Factory campus. The reference reads the text as stating AI capacity, and Haiku as leaving one condition unclear |
| borderline | no | 1 | A contract with a described hyperscale customer for a data centre programme that the text does not say is for AI. The reference applies the reading "Computing without the word AI" |

One of the eight is a question for the reference rather than for Haiku. Dropbox reported the purchase of Tigris Data, "a globally distributed object storage platform built for AI", in two filings. The reference labels the announcement "borderline" and the results of the quarter "no". Haiku labels both "borderline". The reference stays as it is: changing it is out of scope (spec 004, "Out of scope").

## Not measured

- **Sonnet and Opus.** Q decided to measure Claude Haiku 5.5 first and the others only if it does not pass. It passed, so the numbers do not show what more accuracy would cost.
- **Agreement with a person.** The reference labels are Claude's, and a Claude model may agree with them more than it would with a person. Q's 15 labels of package 001 are the only check against a person, and four of them are examples given in the instructions.
- **Small deals.** 22 of the 25 reference "yes" are large deals of part K, which were in the news. Only 3 "yes" lie outside part K. T6 says little about small deals.
- **Filings the readings were made on.** The readings in the instructions were made on filings of the measurement set. On new filings Haiku may do less well.
- **The cost of one month** is estimated from the measurement set at 6.65 dollars. Its filings are longer than those of a filing day, so that is an upper estimate. December's answers give 4.76 dollars.
- **Whether the December answers are right.** In package 004 nobody labelled these filings. In package 007 a person labelled the 19 rows and 21 of the answers "no" (`docs/fresh-sample.md`). Claude read the four "yes" in their filings, without labelling them formally. Hut 8's lease with a developer of frontier AI models is a deal of the ledger and "yes" in part K too. Soluna's agreements move two projects to AI data centres, with money prepaid or lent, and Nexscient's subsidiary was paid by a described robotics AI customer for AI training video: both can be read as "yes". DataMeds AI licenses an AI-based care management platform to use it for patients. The reading "Buying a business or software" would label that "no", so it is likely a wrong "yes".
