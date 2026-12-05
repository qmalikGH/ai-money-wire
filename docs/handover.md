# Handover

The state of unfinished work, for the next session. Read it after `CLAUDE.md` and before the spec it names. It changes when a session ends with work left over, and it is deleted when that work is merged.

State on 2026-12-05, 22:41 UTC.

## Where things stand

Package 001, source check (`specs/001-source-check.md`, status approved):

- Step 1, rules and access: merged (pull request 4).
- Step 2, counts and labels: merged (pull request 5).
- Step 3, coverage, length, results: in progress on the branch `claude/nice-lovelace-zl47by`, pushed, no pull request yet.

Done in step 3, with the numbers in `docs/source-check-numbers.md`:

- Question 5, length and cost (criterion 18): `source_check/length.py`, `data/lengths.csv`, `data/prices.csv`.
- Question 3, coverage of the ledger (criteria 16 and 17): the ledger read once (`ledger.py`), its 57 parties mapped to CIKs (`parties.py`, `data/ledger_parties.csv`), the candidate filings searched (`coverage.py`, `data/coverage_searched.csv`), one outcome per deal (`data/coverage.csv`).
- The final quote check, on 2026-12-05 with all fetched filings at hand: `python -m source_check.quotes` found 20 of 20 quotes of the labels and 52 of 52 quotes of the coverage word for word.

Results so far:

| Threshold | Result | Band |
|---|---|---|
| T1 | 5 of 19 filing days with a "yes" in group A | 5 or fewer, reported as not reliable because of T3 |
| T2 | 11 of 65 deals with outcome 1, 16.9 % | under 40 % |
| T3 | 11 of 15 labels the same as Q's | 11 or fewer |
| T4 | the probe runs until 2026-12-08 07:17 UTC | open |

Coverage outcomes: 1: 11, 2: 22, 3: 19, 4: 13, 5: 0. Of the deals with outcome 1 to 3, the deal stands under item 2.02 (earnings releases) in 10, under item 1.01 itself in 8, and in a prospectus in 9.

## What is left in step 3

1. **Check the probe (criterion 7).** It runs once an hour at minute 17 from 2026-12-06 08:17 to 2026-12-08 07:17 UTC, 48 runs. List the scheduled runs with `gh api "repos/qmalikGH/AI-Money-Map/actions/runs?event=schedule&per_page=100"`. Look at the first ones on 2026-12-06. A log may show only the status lines, never the contact string.
2. **From 2026-12-08 07:17 UTC**, after the last probe run:
   - `data/probe_runs.csv` from the scheduled runs of "SEC probe": run, start, conclusion. The report gives their number, the successes and the band of T4.
   - Delete `.github/workflows/sec-probe.yml` (criterion 8).
   - Write `docs/source-check.md` (criteria 15, 18, 20): the five answers with their method, the line in the numbers file for every number, the ledger's address, day, licence and number of deals, the price list with its date, that Q's blind labelling rests on his word, that T3 makes question 2 and T1 not reliable, the interpretations and calls listed below, and a section "Not measured". That section names at least: free writing prospectuses (SpaceX-Google), the windows still open on the day the ledger was read (23 deals, 2 of them with outcome 4 at that time), cost without a prompt around the filing text, and the 50 % discount of the Batch API.
   - Update the section "What we know so far" in `docs/roadmap.md` with the measured values next to the reported ones (criterion 22).
   - Set the status of spec 001 to `done`, delete `source_check/cache` if it exists, delete this file.
   - Run every check from "How to check" in the spec and show the output. For the quotes command, show the output of 2026-12-05 above, unless the session still has the fetched filings. Push, then open one pull request with a reading order.

## Interpretations made in step 3

Name each in `docs/source-check.md` and in the pull request.

- Candidates are the filings of the parties with a CIK. 8-K and 8-K/A from 30 days before to 30 days after the ledger's date. 10-Q, 10-K, 6-K, 20-F and 40-F from 30 days before to 120 days after: the spec sets only the end of this window.
- Prospectuses: decided by Q on 2026-12-05, the prospectuses of a public offering of shares count as "another form" for outcome 3: S-1, S-1/A, F-1, F-1/A and 424B4, in the same window as a 10-Q. Of these, only the one a party filed last in the window is a candidate, because a later prospectus of an offering replaces the earlier ones. Prospectuses for debt (424B2, 424B3, 424B5) and free writing prospectuses (FWP) are not searched. The search for them fetched 9 prospectuses, 4 of them for deals that already had outcome 1 to 3.
- 8-K, 8-K/A, 6-K and 40-F are read as the whole submission, with exhibits. 10-Q, 10-K, 20-F and the prospectuses are read as the main document only.
- "Files with the SEC" means the party has a CIK.
- Outcome 1 reads the spec word for word: an 8-K whose item list holds 1.01 and which reports the deal anywhere, also in a press release under another item. The column `item_of_the_deal` keeps the item under which the deal stands. Read strictly, outcome 1 has 8 deals, not 11.
- A total that the ledger lists as one deal (a backlog, remaining performance obligations, all commitments of a company) counts as reported when the filing gives that total. This concerns Dell, Supermicro, Oracle, IREN's contracts of July 2026, Anthropic's total commitments and SB Energy's backlog.
- The full-text search was not used for question 3. The spec names it only for question 1.

## Calls in the coverage

Each is named in the pull request, with what changes under the other reading. Under every reading T2 stays between 10.8 % and 18.5 %, in the band "under 40 %".

- Changed in review: `spacex-google-colossus2-2026-06` from 2 to 4. The SpaceX 8-K of 2026-06-15 only lists the title of a free writing prospectus, "Cloud Service Agreement with Google LLC". It does not say that the agreement was made. SpaceX's 424B4 names no agreement with Google either.
- `iren-nvidia-cloud-2026-05`, outcome 1, party not named: the Dell purchase 8-K (item 1.01) mentions the "previously announced $3.4 billion managed services AI cloud contract". Strictly: outcome 2 with 0001878848-26-000025, the 8-K of 2026-05-08 that names Nvidia.
- `hut8-first-inhouse-build-lease-2026-12`, `apld-hyperscaler-lease-150mw-2026-11`, `hive-buzzhpc-bell-cohere-2026-06`: outcome 1, but item 1.01 of these 8-Ks is about another agreement. The deal stands under 8.01 or 7.01.
- `amd-anthropic-equity-2026-07`, outcome 3, party not named: the 10-Q gives "investment commitments of up to $5.0 billion" in the plural. Strictly: outcome 4.
- `anthropic-aws-commitment-2026-04`, outcome 2: Amazon's earnings release names Anthropic and up to 5 GW, but no amount. Strictly: outcome 3, through Amazon's 10-Q.
- `anthropic-broadcom-tpu-leases-2026`, outcome 3: Anthropic's 424B4 gives $161.2 billion for several master leases with Broadcom together, not for one. Strictly: outcome 4.
- `anthropic-lambda-cloud-2026-05`, outcome 3: Anthropic's 424B4 names the agreements with Lambda of May and June 2026, but gives no amount for them alone. The ledger computes its $6.4 billion as $41.3 billion less the $34.9 billion of August. Strictly: outcome 4.
- `spacex-anthropic-colossus1-2026-05`, outcome 3: SpaceX's 424B4 dates one agreement with Anthropic to May 3, 2026, and its business section speaks of agreements across Colossus and Colossus II. Strictly: outcome 4, if the filing means a combined arrangement.
- `spacex-anthropic-compute-arrangements-2026-10`, outcome 3: the amount ($120.5 billion) matches, the term does not quite (into 2029, the ledger has 3.5 years).
- `nscale-anthropic-monarch-lease-2026-08`, outcome 3 through Nscale's S-1/A of 2026-11-12, the earlier of two prospectuses that report it. Anthropic's 424B4 reports it too.
- `atlas-energy-frontier-ai-lab-2026-09`, outcome 2 (283 MW). The 8-K of 2026-09-24 with item 1.01 (0001193125-26-401172) has a similar agreement with a frontier AI lab for another project of 328 MW. If the ledger's deal means both: outcome 1.
- `galaxy-coreweave-helios-2025-03`, outcome 3: the 10-Q gives 133 MW plus an option on 260 MW, the ledger 526 MW.
- `nvidia-openai-loi-2025-09`, outcome 3: the 10-Q names a letter of intent to invest in OpenAI, without an amount.
- `coreweave-backlog-2026-08`, outcome 4, although the ledger cites a candidate (0001769628-26-000362). That filing gives $104 billion at June 30. The ledger's $132.5 billion comes from a filing of November (0001769628-26-000461), outside the window of an 8-K.
- `anthropic-azure-commitment-2025-11`, outcome 4: the ledger cites Anthropic's 424B4, filed a year after the ledger's date and so outside every window.
- `duos-axe-compute-columbus-2026-07`, outcome 4: Duos reports the deal 34 days after (8-K) and 123 days after (10-Q), both outside the windows.
- `duos-axe-compute-expansion-2026-08`: Duos and Axe Compute filed an 8-K on the same day. The Duos filing was taken because it is listed first.

The 27 deals whose ledger entry cites a document at sec.gov: outcomes 1: 5, 2: 10, 3: 10, 4: 2. The two with outcome 4 are the CoreWeave backlog and Anthropic-Azure.

## For a new cloud session

- The cache `source_check/cache` does not come with a new container. In this session it held about 1,300 fetched files. Part C needs none of them.
- Do not run `python -m source_check.coverage` in a new container. It would fetch about 365 addresses again, and the filing lists have grown since 2026-12-05, so `coverage_searched.csv` would change.
- If a quote has to be checked again, fetch only the filings that carry quotes: `python -m source_check.fetch LIST_FILE` fetches a list of addresses through the SEC client. Write the list into the session's scratchpad, not into the repository.
- `data/coverage.csv` holds every decision with its quote and reason. The helpers' working files of 2026-12-05 stayed in the old session.
