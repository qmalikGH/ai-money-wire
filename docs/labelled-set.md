# Labelled set: the results

Package 002, spec `specs/002-rule-source-labelled-set.md`. Measured on 2026-12-06, on the filings of type 8-K and 8-K/A of November 2026.

Every number comes from `docs/labelled-set-numbers.md`. A program writes that file from the data files in `labelled_set/data/` (`python -m labelled_set.report`), so each number can be recomputed. The links below go to the section of that file.

## The answers in short

| Question | Answer | Numbers |
|---|---|---|
| How large is the source? | 6,256 filings in November 2026, on 19 filing days: 329 per filing day on average. The spec estimated about 5,000 from one day. Early November is the season of quarterly results | [The source](labelled-set-numbers.md#the-source-in-november-2026-criterion-4) |
| How often does a filing of the source report an AI deal? | 1 of the 200 filings of part R is a "yes" (0.5 %, 95 % interval 0.1 % to 2.8 %), and 2 more are "borderline". That is 1.6 "yes" per filing day, with an interval from 0.3 to 9.1 | [Part R](labelled-set-numbers.md#part-r-criterion-8) |
| Does the label find the known large deals? | Of the 31 filings of part K, 22 are "yes", 8 "borderline" and 1 "no" | [Part K](labelled-set-numbers.md#part-k-criterion-8) |
| What does the new rule change? | Of the 111 filings of part P, 6 get another label than in package 001. Each change follows from one of the three parts that version 2 of the rule made clear | [Part P](labelled-set-numbers.md#part-p-criterion-8) |
| What does one month cost to read? | The cut of a filing of part R has a median of 12,742 characters, about 4,551 tokens. One month of the source costs about 8.63 dollars with Claude Haiku 5.5, 128.90 with Claude Sonnet 5.5 and 257.81 with Claude Opus 5.5, before instructions to the model | [Length and cost](labelled-set-numbers.md#length-and-cost-criterion-9) |
| Do Q and Claude apply the rule the same way? | T5 is not measured: Q decided on 2026-12-06 not to label his 30 filings. Instead, Q's 15 labels of package 001 are compared with Claude's labels of this set: the same label for 13 of 15. In package 001 it was 11 of 15. The two that differ are Valor Energy and Tempus AI, where Q decided the label in version 2 of the rule. Q looked at both again on 2026-12-06: in Valor Energy he had overlooked the data centre in package 001, and for Tempus AI "no" is right | [Q's 15 labels](labelled-set-numbers.md#qs-15-labels-of-package-001-instead-of-threshold-t5) |

## Method

**The source.** Every filing of type 8-K and 8-K/A filed from 2026-11-01 to 2026-11-30, counted from the SEC's daily index (`form.YYYYMMDD.idx`). The list is in `labelled_set/data/source.csv`. The count of 2026-11-06, 266 filings, is the same as in package 001.

**The parts.** A program draws them with the seed 20261206 (`python -m labelled_set.sample`):

- part R: 200 filings drawn at random from the source
- part K: the 31 filings of type 8-K that report a deal of the ledger in package 001
- part P: the 111 filings labelled in package 001

Five filings are in two parts. Each is labelled once, so the set holds 337 filings. Q's 30 are drawn with the same seed: 10 from part K, 10 from part R with an AI word in the cut, 10 from part R without one. None of them was labelled in package 001. Q's list gives the accession number and a link, sorted by accession number, so it does not show the part. Q decided on 2026-12-06 not to label them (spec 002, "Thresholds").

**The cut.** For each filing, the main document and the press releases (exhibits 99), as plain text. The 337 filings were fetched once, with 357 requests to the SEC, all answered with status 200 (`labelled_set/data/requests.csv`). The lengths are in `labelled_set/data/cut.csv`.

**How Claude labelled.** Under `docs/ai-deal-rule.md`, version 2, which was committed before the first label. Helper agents labelled 8 to 20 filings each, from the cut, with the rule quoted word for word. A script checked every row: the allowed values, a quote for each "yes" and "borderline", the quote word for word in its document, no quote for a "no", and no e-mail address or telephone number. Claude then read the filing text of every "yes" and "borderline", of every filing of part P whose label differs from package 001, and of the one "no" in part K. Claude changed five labels of the helpers in that review:

| Filing | Helper | Claude | Why |
|---|---|---|---|
| SOAR AI, GPU capacity for a described AI company | yes | borderline | The text never says the capacity is for AI. Package 001 said the same |
| Reliance Global, assets of the GPU cloud Oblivus | yes | borderline | The money buys a business. AI appears in describing it. Package 001 said the same |
| VisionWave, AI software bought from SofTech | no | borderline | The same case as Foldlab, borderline here and in package 001 |
| Dell, results of the quarter | no | borderline | Booked AI orders, the same case as Oracle's booked AI cloud contracts (see below) |
| NVIDIA, results of the quarter of 2026-08-26 | yes | borderline | Partnerships with named financial firms aim to raise over $500 billion from third parties. No party to them commits money itself |

**The quote check.** `python -m labelled_set.quotes` found all 47 quotes word for word in the document they name. Only the kind and the number of spaces and line breaks may differ, as in package 001.

## How the rule was read

The rule leaves some cases open. These readings decided labels in this set. Q can overrule each of them.

- **Several agreements in one filing.** The filing gets the highest label that one of its agreements earns. An earnings release that reports one agreement with a named party can be a "yes".
- **Totals over unnamed customers.** Oracle's "more than $30 billion of additional AI cloud contracts" in a quarter and Dell's "$60.2 billion of orders" of AI servers state money and AI, but no specific other party. So "borderline", as in the rule's example "no specific other party can be made out". Super Micro's "new orders in excess of $60 billion" do not say that they are for AI: "no".
- **Computing without the word AI.** When the money or the capacity of an agreement is for a data centre, cloud computing capacity or server chips, and the text does not say AI, the label is "borderline", like "high-performance computing" or "GPUs" in the rule's example. Examples: CoreWeave's order form with OpenAI of 2025, Qualcomm's agreement with Amazon, Wesco's grid services for a data centre programme, Core Scientific's loan for data centre assets.
- **A site with a plan that is not AI.** WhiteFiber buys two sites and plans data centre campuses on them. AI appears only in the description of the company. The agreement is about a site, and not even the plan is AI, so "no", one step below Valor Energy. In package 001 it was "borderline".
- **Buying a business or software.** "Borderline" when the text says that what is bought serves AI: AI models and software (Foldlab, SofTech), a supplier of power delivery to AI processors (Ferric), a GPU cloud for AI training (Oblivus). "No" when the company bought only uses AI, as the rule says (Tensor Networks).
- **Capital to be raised from others.** Partnerships that aim to raise money from third parties, where no party to them commits money itself, leave condition 2 unclear: "borderline".
- **A guarantee.** A guarantee for payments under a lease of AI data centre capacity counts as money, as in package 001 (TeraWulf with Google's backstop, NVIDIA's residual value guaranties with SB Energy).
- **The AI words for Q's draw.** "AI" counts as a word of its own in capitals. The other words count in any case, with a plural "s". "Computer" and "computing" do not count as "compute". The words only decided which filings Q gets.

## Not measured

- **T5.** Q decided on 2026-12-06 not to label his 30 filings: in package 001 he had labelled very strictly and partly not correctly, so the agreement of T3 was probably higher than 11 of 15. Instead, his 15 labels of package 001 are compared with Claude's labels of this set. Four of these 15 are the cases from which version 2 of the rule was made clear, so the comparison is not a fresh test of the rule.
- **An independent check of the reference.** Claude labelled all 337 filings. Q labelled 15 of them, in package 001 and without seeing Claude's labels. 11 of the 15 are "no" for Q and for Claude. The 4 others are examples written into the rule, and so is 1 of the 11. Package 004 leaves the 5 examples out of its measurement. So of the 332 filings it measures on, a person labelled 10, each of them "no". None of the 25 "yes" and none of the 19 "borderline" among them was labelled by anyone but Claude.
- **One purchase, two labels.** Dropbox reported its purchase of Tigris Data in two filings of part R. The reference labels the announcement "borderline" (`0001467623-26-000056`) and the results of the quarter "no" (`0001467623-26-000058`). Both labels stay as they are. `docs/extraction.md` says what the model answered for the two.
- **The "no" of the helpers.** Of the 290 "no", Claude read the reason of each that mentions data centres, GPUs, computing or cloud, and the filing of the one "no" in part K. The others were checked by the script for form, not read one by one.
- **Only one month.** The source and part R come from November 2026, a month with many quarterly results. Another month can have fewer filings and another share of "yes".
- **The share of "yes" rests on one filing.** With 1 "yes" in 200, the interval for the expected "yes" per filing day runs from 0.3 to 9.1.
- **The cost.** It counts the text of the filings and 300 tokens out per filing. Instructions to the model, caching and the discount of the Batch API are not in it.
- **What the cut leaves out.** Exhibits other than 99, such as the agreement itself in exhibit 10, were not read. A deal that stands only there is not in these labels.
