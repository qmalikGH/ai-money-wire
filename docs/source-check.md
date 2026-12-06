# Source check: the results

Package 001, spec `specs/001-source-check.md`. Measured from 2026-12-05 to 2026-12-06, on 8-K filings of November 2026.

Every measured number links to its line in `docs/source-check-numbers.md`. A program writes that file from the data files in `source_check/data/` (`python -m source_check.report`), so each number can be recomputed. The thresholds T1 to T4 were fixed in the spec before the first measurement.

## The five answers in short

| Question | Answer | Threshold | Lines |
|---|---|---|---|
| 1 Counts | The reported numbers hold exactly: 754 documents in 637 filings, 71 of them with item 1.01. Without a keyword, 779 filings of type 8-K with item 1.01 were filed in the month | - | [26](source-check-numbers.md?plain=1#L26), [33](source-check-numbers.md?plain=1#L33) |
| 2 Real deals | 5 of the 71 filings with item 1.01 report a real AI deal, 12 more are borderline. Not reliable, because the rule is not clear enough | T1: 5 of 19 days, "5 or fewer", not reliable. T3: 11 of 15, "11 or fewer" | [54](source-check-numbers.md?plain=1#L54), [57](source-check-numbers.md?plain=1#L57), [63](source-check-numbers.md?plain=1#L63) |
| 3 Coverage | 11 of the 65 deals of the ledger (16.9 %) are reported in an 8-K with item 1.01. Any 8-K reports 33 of them (outcomes 1 and 2), any form searched 52 (outcomes 1 to 3) | T2: "under 40 %" | [68](source-check-numbers.md?plain=1#L68), [72 to 74](source-check-numbers.md?plain=1#L72-L74), [78](source-check-numbers.md?plain=1#L78), [80](source-check-numbers.md?plain=1#L80) |
| 4 Access | From cloud sessions, 883 of 887 requests got status 200. From GitHub, all three hosts answered 200 in 3 of 3 test runs. But GitHub's schedule started none of the 6 runs that were due | T4: not measured, no scheduled run | [7 to 15](source-check-numbers.md?plain=1#L7-L15), [159](source-check-numbers.md?plain=1#L159), [167 to 178](source-check-numbers.md?plain=1#L167-L178) |
| 5 Length and cost | The main document of a filing with item 1.01 has a median of 13,760 characters, about 3,440 to 4,914 tokens. Reading all 779 filings of a month with Claude Haiku 5.5 costs 0.43 dollars for the main documents and 28.68 dollars with all exhibits | - | [33](source-check-numbers.md?plain=1#L33), [109](source-check-numbers.md?plain=1#L109), [123](source-check-numbers.md?plain=1#L123), [143 to 147](source-check-numbers.md?plain=1#L143-L147) |

What follows from the thresholds is decided by Q in the specs after this package. See "What the thresholds say" at the end.

## 1 Counts

**Method.** The SEC's full-text search, form 8-K, filed from 2026-11-01 to 2026-11-30, for the phrase "artificial intelligence". The idea paper did not say whether the phrase was in quotes or whether changed filings (8-K/A) were included, so all four variants were measured. Each filing found was put into one group by its item codes (group A: item 1.01). The count of all 8-K filings with item 1.01 comes from two more searches, for the heading "Entry into a Material Definitive Agreement" and for "Item 1.01". One day, drawn with the seed 20261205, was checked against the SEC's daily index and against the item codes on each filing's own index page.

The full-text search is not a documented interface of the SEC. It was used here because the reported numbers come from it and the spec names it.

**Answer.**

- The reported 754 documents in 637 filings hold, with the groups 71, 153, 395 and 18 ([line 26](source-check-numbers.md?plain=1#L26)). Quotes around the phrase change nothing ([line 28](source-check-numbers.md?plain=1#L28)). Without 8-K/A there are 742 documents in 628 filings ([line 27](source-check-numbers.md?plain=1#L27)).
- 779 filings of type 8-K with item 1.01 were filed in November 2026. The search for the heading found 764 of them, the search for "Item 1.01" found 777 ([line 33](source-check-numbers.md?plain=1#L33)).
- The day drawn was 2026-11-06, with 266 filings of type 8-K or 8-K/A ([line 37](source-check-numbers.md?plain=1#L37)). 41 of them show item 1.01 on their index page, and the search found the same 41 ([lines 41 to 42](source-check-numbers.md?plain=1#L41-L42)). It missed none, so the count for the month stands ([line 46](source-check-numbers.md?plain=1#L46)).

## 2 Real deals

**Method.** The rule for a real AI deal is in the spec. Q approved it on 2026-12-05, before the first label. Claude labelled all 71 filings of group A and 40 filings drawn from group B with the seed 20261205. Every "yes" and "borderline" has a quote of at most 30 words, and a program found each quote word for word in its filing. Q labelled 15 of these filings, 10 from group A and 5 from the sample of group B. Claude's labels were committed first (fc4c933), Q's after them (5361484). That Q did not open Claude's labels before labelling rests on his word.

**Answer.**

- Group A: 5 "yes", 12 "borderline" and 54 "no". The share of "yes" is 7.0 %, with a 95 % interval from 3.0 % to 15.4 % ([line 54](source-check-numbers.md?plain=1#L54)).
- The sample of group B: 1 "yes", 2 "borderline" and 37 "no", 2.5 % "yes" ([line 55](source-check-numbers.md?plain=1#L55)).
- Filing days with at least one "yes" in group A: 5 of 19 ([line 57](source-check-numbers.md?plain=1#L57)). Band of T1: "5 or fewer" ([line 58](source-check-numbers.md?plain=1#L58)). With "borderline" counted too: 13 of 19 ([line 59](source-check-numbers.md?plain=1#L59)).
- Q and Claude gave the same label to 11 of Q's 15 filings, with a 95 % interval from 48.0 % to 89.1 % ([line 63](source-check-numbers.md?plain=1#L63)). Band of T3: "11 or fewer" ([line 64](source-check-numbers.md?plain=1#L64)).

So the rule is not clear enough. The shares above and the band of T1 are reported as not reliable, and the spec asks that the rule is revised and the labelling repeated before Phase 1. The four filings where Q and Claude differ point to three unclear parts of the rule:

- Does a stated plan or strategy count as a stated AI purpose?
- Does a contribution in kind, such as a site, power or shares, count as "money or capacity"?
- Does AI in the company's name count, when the rule mentions only the company's description?

## 3 Coverage of the ledger

**The ledger.** The AI Compute Deal Ledger of Regards of Wallstreet, read once from `https://www.regardsofwallstreet.com/data/ai-deals.csv` on 2026-12-05. The file states the licence CC BY 4.0 and the update day 2026-12-04. It lists 65 deals, announced from 2024-11-22 to 2026-12-01 ([line 68](source-check-numbers.md?plain=1#L68)). Because of the licence, a copy of that day is in `source_check/data/ledger.csv`, with its name, link and licence. The copy leaves out the columns with notes and conditions, and keeps only the addresses at sec.gov from the column of sources.

**Method.** Every party of a deal was mapped to its company number at the SEC (CIK), or to none. For the parties with a CIK, their filings were listed through `data.sec.gov`, and the filings in a window around the ledger's date of the deal became the candidates:

- 8-K and 8-K/A: from 30 days before to 30 days after
- 10-Q, 10-K, 6-K, 20-F and 40-F: from 30 days before to 120 days after
- the prospectuses of a public offering of shares (S-1, S-1/A, F-1, F-1/A, 424B4), in the same window as a 10-Q. Of these, only the one a party filed last in the window

Each deal got the first of the five outcomes in the spec that fits. A filing reports a deal when it says the agreement was made and names the other party, or when amount or capacity and date fit this deal and no other; such a row is marked "party not named". Every outcome 1, 2 or 3 names the filing and a quote, and a program found each quote word for word in that filing. All decisions, with quote and reason, are in `source_check/data/coverage.csv`. The searched candidates are in `source_check/data/coverage_searched.csv`.

**Answer.**

| Outcome | Deals | Line |
|---|---|---|
| 1: an 8-K with item 1.01 reports the deal | 11 | [72](source-check-numbers.md?plain=1#L72) |
| 2: an 8-K without item 1.01 reports it | 22 | [73](source-check-numbers.md?plain=1#L73) |
| 3: another form reports it | 19 | [74](source-check-numbers.md?plain=1#L74) |
| 4: a party files with the SEC, no filing found | 13 | [75](source-check-numbers.md?plain=1#L75) |
| 5: no party files with the SEC | 0 | [76](source-check-numbers.md?plain=1#L76) |

- Threshold T2, outcome 1 of all deals: 16.9 %, band "under 40 %" ([line 78](source-check-numbers.md?plain=1#L78)). Since no deal has outcome 5, the share among the deals with outcome 1 to 4 is the same ([line 79](source-check-numbers.md?plain=1#L79)).
- 17 of the 52 deals with outcome 1 to 3 are marked "party not named" ([line 80](source-check-numbers.md?plain=1#L80)).
- Where the deal stands in the reporting filing: under item 1.01 in 8 deals, under item 2.02 (results of the quarter) in 10, under 7.01 in 6, under 8.01 in 7, under 3.02 in 2. In other forms: 7 in a 10-Q, 7 in a 424B4, 2 in an S-1/A, 2 in a 6-K and 1 in a 10-K ([lines 86 to 97](source-check-numbers.md?plain=1#L86-L97)).
- Every one of the 13 deals with outcome 4 had at least one candidate filing that was read ([line 99](source-check-numbers.md?plain=1#L99)).
- 27 deals of the ledger cite a document at sec.gov. Their outcomes: 1: 5, 2: 10, 3: 10, 4: 2 ([line 100](source-check-numbers.md?plain=1#L100)). The two with outcome 4 are the CoreWeave backlog and Anthropic's commitment to Azure (see the calls below).

**Interpretations.** Where the spec left a choice, it was made as follows:

- The 120-day window of the other forms starts 30 days before the ledger's date, like the window of an 8-K. The spec sets only its end.
- Prospectuses of a public offering of shares count as another form for outcome 3: S-1, S-1/A, F-1, F-1/A and 424B4. Q decided this on 2026-12-05. Only the prospectus a party filed last in the window is a candidate, because a later prospectus of an offering replaces the earlier ones. Prospectuses for debt (424B2, 424B3, 424B5) and free writing prospectuses (FWP) were not searched.
- 8-K, 8-K/A, 6-K and 40-F were read as the whole submission, with exhibits. 10-Q, 10-K, 20-F and the prospectuses were read as the main document only.
- "A party files with the SEC" means the party has a CIK.
- Outcome 1 reads the spec word for word: an 8-K whose item list holds 1.01 and which reports the deal anywhere, also in a press release under another item. The column `item_of_the_deal` keeps the item under which the deal stands. Read strictly, outcome 1 has 8 deals ([line 86](source-check-numbers.md?plain=1#L86)).
- A total that the ledger lists as one deal (a backlog, the remaining performance obligations, all commitments of a company) counts as reported when the filing gives that total. This concerns Dell, Supermicro, Oracle, IREN's contracts of July 2026, Anthropic's total commitments and SB Energy's backlog.
- The full-text search was not used for question 3. The spec names it only for question 1.

**Calls.** Each of these deals could be read another way. Under every reading, T2 stays in the band "under 40 %": if every call is read against outcome 1, 4 of the 11 deals drop out (7 of 65, 10.8 %); with the wider reading of the Atlas deal, one joins (12 of 65, 18.5 %). The amounts below are quoted from the filings or the ledger; every row is in `source_check/data/coverage.csv`.

- `spacex-google-colossus2-2026-06`: changed in review from outcome 2 to 4. The SpaceX 8-K of 2026-06-15 only lists the title of a free writing prospectus, "Cloud Service Agreement with Google LLC". It does not say that the agreement was made. SpaceX's 424B4 names no agreement with Google either.
- `iren-nvidia-cloud-2026-05`, outcome 1, party not named: the 8-K with item 1.01 about a purchase from Dell mentions the "previously announced $3.4 billion managed services AI cloud contract". Read strictly: outcome 2, with the 8-K of 2026-05-08 that names Nvidia (0001878848-26-000025).
- `hut8-first-inhouse-build-lease-2026-12`, `apld-hyperscaler-lease-150mw-2026-11`, `hive-buzzhpc-bell-cohere-2026-06`: outcome 1, but item 1.01 of these 8-Ks is about another agreement. The deal stands under item 8.01 or 7.01.
- `amd-anthropic-equity-2026-07`, outcome 3, party not named: the 10-Q gives "investment commitments of up to $5.0 billion", in the plural. Read strictly: outcome 4.
- `anthropic-aws-commitment-2026-04`, outcome 2: Amazon's earnings release names Anthropic and up to 5 GW, but no amount. Read strictly: outcome 3, through Amazon's 10-Q.
- `anthropic-broadcom-tpu-leases-2026`, outcome 3: Anthropic's 424B4 gives $161.2 billion for several master leases with Broadcom together, not for one. Read strictly: outcome 4.
- `anthropic-lambda-cloud-2026-05`, outcome 3: Anthropic's 424B4 names the agreements with Lambda of May and June 2026, but gives no amount for them alone. The ledger computes its $6.4 billion as $41.3 billion less the $34.9 billion of August. Read strictly: outcome 4.
- `spacex-anthropic-colossus1-2026-05`, outcome 3: SpaceX's 424B4 dates one agreement with Anthropic to May 3, 2026, and its business section speaks of agreements across Colossus and Colossus II. Read strictly: outcome 4, if the filing means one combined arrangement.
- `spacex-anthropic-compute-arrangements-2026-10`, outcome 3: the amount ($120.5 billion) matches, the term does not quite (into 2029, where the ledger has 3.5 years).
- `nscale-anthropic-monarch-lease-2026-08`, outcome 3 through Nscale's S-1/A of 2026-11-12, the earlier of two prospectuses that report it. Anthropic's 424B4 reports it too.
- `atlas-energy-frontier-ai-lab-2026-09`, outcome 2 (283 MW). The 8-K of 2026-09-24 with item 1.01 (0001193125-26-401172) has a similar agreement with a frontier AI lab for another project of 328 MW. If the ledger's deal means both: outcome 1.
- `galaxy-coreweave-helios-2025-03`, outcome 3: the 10-Q gives 133 MW and an option on 260 MW, the ledger 526 MW.
- `nvidia-openai-loi-2025-09`, outcome 3: the 10-Q names a letter of intent to invest in OpenAI, without an amount.
- `coreweave-backlog-2026-08`, outcome 4, although the ledger cites a candidate (0001769628-26-000362). That filing gives $104 billion at June 30. The ledger's $132.5 billion comes from a filing of November (0001769628-26-000461), outside the window of an 8-K.
- `anthropic-azure-commitment-2025-11`, outcome 4: the ledger cites Anthropic's 424B4, filed a year after the ledger's date and so outside every window.
- `duos-axe-compute-columbus-2026-07`, outcome 4: Duos reports the deal 34 days after (8-K) and 123 days after (10-Q), both outside the windows.
- `duos-axe-compute-expansion-2026-08`: Duos and Axe Compute filed an 8-K on the same day. The Duos filing was taken because it is listed first.

## 4 Access

**Method.** Every request goes through one program part, `source_check/sec_client.py`, which keeps the rules under "Talking to the SEC" in `CLAUDE.md`: the contact string in every request, at least one second between two requests, nothing fetched twice in one run, a pause after a refusal. Every request from a cloud session has a row in `source_check/data/requests.csv`. The check command tests the rules against that log.

The probe is a temporary GitHub workflow. Each run sends one request to each of the three SEC hosts (`www.sec.gov`, `data.sec.gov`, `efts.sec.gov`) and is green only if all three answer with status 200. Counted for T4 are the runs that the schedule started. Runs started by a push to a branch, to test the workflow, are not counted. The schedule was to start the probe once an hour from 2026-12-06 08:17 to 2026-12-08 07:17 UTC. The times at which it was due are computed from the cron lines on `main` and the time each line was in force there (`source_check/data/probe_schedule.csv`, taken from the history of `main`). The statuses of every run are in `source_check/data/probe_runs.csv`, because GitHub deletes the logs after a while.

**Answer, cloud sessions.** 887 requests in 16 runs, 883 of them with status 200 ([line 7](source-check-numbers.md?plain=1#L7), [lines 11 to 15](source-check-numbers.md?plain=1#L11-L15)). One request to the full-text search got 500 and was answered in a later run. One full submission, 0001213900-26-116431, got 504 three times on 2026-12-06, when the filings with a quote were fetched again for the quote check, and 200 on the fourth try, in a run eight minutes later.

**Answer, the probe on GitHub.** The SEC answers requests from GitHub: in all 3 test runs, all three hosts answered 200 ([line 159](source-check-numbers.md?plain=1#L159), [lines 161 to 165](source-check-numbers.md?plain=1#L161-L165)). But GitHub's schedule did not start the probe once. From the merge of the workflow on 2026-12-05 at 19:22 UTC until Q switched it off on 2026-12-06 at 13:51 UTC, a run was due 6 times, and 0 runs started ([lines 167 to 178](source-check-numbers.md?plain=1#L167-L178)).

What Q tried on `main` in that time:

- At 09:46 UTC, a new cron line that Q wrote himself, in case GitHub ties a schedule to the account that last changed it. The runs due at 10:49 and 11:49 did not start.
- At 12:24 UTC, the workflow switched off and on again in the "Actions" tab, and at 12:27 a cron line without dates, `30 * * * *`. The runs due at 12:30 and 13:30 did not start. The one at 12:30 was due three minutes after the change.

Others report the same. Since July 2026, several threads in GitHub's community forum describe a schedule that never starts in a new, mostly private repository, while a push or a start by hand works, for example [#201436](https://github.com/orgs/community/discussions/201436), [#203822](https://github.com/orgs/community/discussions/203822) and [#213232](https://github.com/orgs/community/discussions/213232). None of them has an answer from GitHub. In one, the schedule started by itself after about two days. In another, switching the workflow off and on did not help, and the author moved to an outside timer that starts the workflow through GitHub's API. Workflow files of open-source projects that fetch from EDGAR, found with GitHub's code search, use the same kind of cron line, for example in `dgunning/edgartools` and `JerBouma/FinanceDatabase`. Whether their scheduled runs start was not checked.

Q decided on 2026-12-06 to take this as the answer to question 4, without waiting for the rest of the planned 48 hours.

## 5 Length and cost

**Method.** Length is counted in characters of plain text, in three cuts: the main document alone, the main document with the press releases (exhibits 99), and the main document with all exhibits. Three sets of filings were measured: the 71 filings of group A, the 40 of the sample of group B, and the 41 filings with item 1.01 of 2026-11-06, the day of the cross-check. No model was called. Tokens are estimated as characters divided by 4.0, 3.3 and 2.8. The cost uses the highest estimate, with 300 and with 2,000 tokens of output per filing, for two volumes: the 71 filings of group A, and all 779 filings with item 1.01 of the month, as the mean of the 41 filings of 2026-11-06 times 779.

The price list is the table "Current Models" of the Claude API reference that comes with Claude Code, as of 2026-11-03 (`source_check/data/prices.csv`). Claude Haiku 5.5 costs more for a prompt above 100,000 tokens ([line 137](source-check-numbers.md?plain=1#L137)).

**Answer.**

- Group A, median length: 13,760 characters for the main document, 26,325 with the press releases, 354,627 with all exhibits ([lines 109 to 111](source-check-numbers.md?plain=1#L109-L111)). For the 41 filings with item 1.01 of 2026-11-06: 8,770, 10,893 and 136,054 ([lines 115 to 117](source-check-numbers.md?plain=1#L115-L117)).
- In tokens, the median main document of group A is 3,440 to 4,914 tokens, below the 8,000 the idea paper assumed. Nine of ten main documents have at most 12,709 to 18,156 tokens ([line 123](source-check-numbers.md?plain=1#L123)).
- With all exhibits, 30 to 42 of the 71 filings of group A are longer than 100,000 tokens ([line 125](source-check-numbers.md?plain=1#L125)).
- Cost of one month with Claude Haiku 5.5 and 300 tokens out: 0.07 dollars for the main documents of group A, 0.43 dollars for the main documents of all 779 filings with item 1.01, 2.38 with the press releases, and 28.68 with all exhibits ([lines 143 to 147](source-check-numbers.md?plain=1#L143-L147)).
- The same 779 filings with all exhibits cost 140.07 dollars with Claude Sonnet 5.5 and 280.13 dollars with Claude Opus 5.5 ([line 143](source-check-numbers.md?plain=1#L143), [line 150](source-check-numbers.md?plain=1#L150), [line 153](source-check-numbers.md?plain=1#L153)).

## Not measured

- Any month other than November 2026.
- Free writing prospectuses (FWP) and prospectuses for debt. A deal that only they report was not found, for example SpaceX and Google: the SpaceX 8-K of 2026-06-15 lists the title of an FWP, "Cloud Service Agreement with Google LLC".
- How the deals end whose windows were still open on the day the ledger was read: the 120 days for other forms for 23 deals, 2 of them with outcome 4 so far, and the 30 days for an 8-K for 4 deals ([line 101](source-check-numbers.md?plain=1#L101)).
- The cost of a prompt around the filing text: instructions, examples and the answer format. The cost above counts only the filings. It also leaves out caching and the discount of 50 % for the Batch API ([line 141](source-check-numbers.md?plain=1#L141)).
- Tokens were estimated from characters, not counted by a model's tokenizer.
- How many AI deals the keyword misses. Of the 779 filings with item 1.01 ([line 33](source-check-numbers.md?plain=1#L33)), only the 71 with the keyword were labelled ([line 26](source-check-numbers.md?plain=1#L26)). Groups C and D were not labelled at all.
- How complete the ledger is. It is a yardstick here, not the truth. A deal it lacks is not counted.
- Whether a request without a contact string is refused. Every request of this project carries one.
- Whether the full-text search stays available. It is not a documented interface.
- That Q labelled blind rests on his word.
- How often the SEC answers a scheduled run from GitHub over two days, Monday included. Only 3 test runs reached the SEC from GitHub. The schedule started none, so T4 has no share.

## What the thresholds say

The spec fixed what follows from each band. These are the bands that were measured. What is built next is decided by Q in the specs after this package.

- **T1, "5 or fewer", not reliable:** item 1.01 with this keyword cannot carry a page that updates every filing day. Widening the source comes before the page.
- **T2, "under 40 %":** item 1.01 is the wrong first net. Phase 1 starts from the form and item with the largest share. The roadmap says it changes first.
- **T3, "11 or fewer":** the rule is not clear enough. T1 and the shares of question 2 are not reliable. The rule is revised and the labelling repeated before Phase 1.
- **T4, not measured:** the schedule started none of the 6 runs that were due, so there is no share. What follows is the same as in the band "under 50 %": the scheduled run needs another home. Here it needs another trigger: the runs themselves can stay on GitHub, because all three hosts answered GitHub's test runs with 200. A timer outside GitHub starts the workflow through GitHub's API. Q chose on 2026-12-06 the recommended timer, the one built into Supabase, if no fix within GitHub is found. The spec of "Schedule" says how.
