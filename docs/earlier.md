# Earlier deals from public lists: the results

Package 010, spec `specs/010-earlier-deals-from-public-lists.md`. Built on 2026-12-13.

State on 2026-12-13: two public lists joined, with 78 deals announced before 2026-12-01. Claude checked a sample of 20 of them against the companies' filings at the SEC: 11 of the 15 deals with a filing agreed (73 %). That is in the band "70 % to 89 %" of T17, so the page "Earlier deals" shows the deals with this number, and the numbers file lists every difference. The model was not asked. This cost nothing.

Every number here comes from `docs/earlier-numbers.md`. A program writes that file from the files in `earlier/data/` (`python -m earlier.report`).

## The answers in short

| Question | Answer | Lines |
|---|---|---|
| Which lists joined | The AI Compute Deal Ledger (Regards of Wallstreet) and the AI data center buildout and funding tracker (Carbon Neutral Data Center), both under CC BY 4.0 | [11 to 12](earlier-numbers.md?plain=1#L11-L12) |
| How many earlier deals | 78: 64 from the ledger, 14 from the tracker, no deal in both | [11 to 12](earlier-numbers.md?plain=1#L11-L12), [16 to 18](earlier-numbers.md?plain=1#L16-L18) |
| Does the sample agree with the filings (T17) | 11 agree, 4 differ, 5 without a filing. 11 of 15 is 73 %, with a 95 % interval from 48.0 % to 89.1 % | [26 to 32](earlier-numbers.md?plain=1#L26-L32) |
| What differs | Three amounts and one date. No filing names another company than the list | [38 to 41](earlier-numbers.md?plain=1#L38-L41) |

## The lists

**Method.** A list joins if its licence allows copying and it records agreements between companies (spec 010, "The other lists"). Claude read the terms of three candidates on 2026-12-13:

- The **AI Compute Deal Ledger** of Regards of Wallstreet: CC BY 4.0. It joins, as decided in the spec. The copy keeps every column but the notes and the conditions, and keeps only the sources at sec.gov.
- The **AI data center buildout and funding tracker** of Carbon Neutral Data Center: its page says "Data is free to reuse with attribution (CC BY 4.0)". Its CSV file records funding rounds, debt and acquisitions with date, company, investors and amount. It joins. The copy leaves out the column purpose.
- Epoch AI's **AI Data Centers**: CC BY, but it records data centers with their owner, users and capital cost, not agreements with an amount and a date. It does not join.
- The **AI Datacentre & Compute Deals Tracker** sells its data. Paid lists are out of scope.

Each copy starts with the name of its list, its address, its licence, the day it was read and what was left out. `earlier/data/sources.csv` holds the address, the time of reading, the size and the checksum of each file read.

**Merges.** Claude compared the 64 deals of the ledger with the 14 of the tracker by hand. None is the same deal: the tracker records funding of builders and AI labs, the ledger mostly contracts for compute. `earlier/data/merges.csv` therefore holds only its header.

**No person.** Claude read all 72 values of the columns provider, buyer and financiers. Each names companies or describes a party ("Various AI developers", "Undisclosed hyperscaler"). None names a person. `earlier/data/names-read.csv` records this reading, and `earlier.check` fails when a value appears that is not in it.

## The check of the sample

**Method.** The sample was drawn with the seed 20261213 and committed (64e13cb) before the first request to the SEC. For each deal Claude looked first at the link to sec.gov that the list gives, otherwise at the filings of the companies in the SEC's JSON service, from 30 days before to 120 days after the list's date, as in package 001. Forms read: 8-K, 10-Q, 10-K and prospectuses. 38 requests went to the SEC, all answered with status 200. Claude recorded for each deal whether the filing names the same companies, the same amount (rounded as the list rounds it) and a date within 30 days of the list's, with one quote. `earlier.quotes` found all 15 quotes word for word in their filings, and stored each filing's checksum. The fetched filings were deleted afterwards.

Two readings Claude made on the way, both written down in the notes of `earlier/data/sample-checks.csv`:

- A filing that dates an agreement only to a month agrees on the date if the list's date lies in that month: every day of a month is within 30 days of any other day of it. Two deals of the Anthropic prospectus rest on this.
- A filing that dates an agreement only to a quarter cannot show a date within 30 days. The Amazon investment in Anthropic of 2024 therefore counts as "differs", although its two amounts add up to the list's. Counted as "agrees", the share would be 12 of 15, 80 %, in the same band.

**Result.**

| Outcome | Deals |
|---|---|
| agrees | 11 |
| differs | 4 |
| no filing found | 5 |

The four differences:

- **SpaceX and Anthropic, May 2026** ($45 billion in the ledger). Anthropic's prospectus gives one sum, up to $120.5 billion, for several agreements of May to October 2026. SpaceX's prospectus dates the first agreement May 3, 2026 and names a monthly fee, but no total.
- **Amazon's investment in Anthropic, 2024** ($4 billion). Dated only to a quarter, see above.
- **Applied Digital's contracted backlog, July 2026** ($41 billion). The 8-K of the list's date gives $36 billion. $41 billion appears only in the 8-K of November 24, 2026.
- **Microsoft and Nvidia's investment in Anthropic, November 2025** ($15 billion). Nvidia's 10-Q states its part, up to $10 billion. Microsoft's part stands in none of the filings read.

For the five deals without a filing, either the party that would report the deal does not file with the SEC (Together AI, xAI at the time, OpenAI), or the filings of the parties that do file do not name it (the purchase of Aligned, in BlackRock's filings; SpaceX's agreement with Google). Oracle's filings of September 2025 speak of large contracts, but do not name OpenAI.

## Not measured

- **Most deals were not checked.** 58 of the 78 deals were not looked at. 20 deals show a gross problem of a list, not an exact share: the 95 % interval of the share runs from 48.0 % to 89.1 %.
- **Whether the lists are complete.** A deal that no list records is not on the page. Both lists record large deals.
- **The tracker on its own.** 3 of the 20 deals came from the tracker: 1 agreed, 2 had no filing. That says almost nothing about the tracker.
- **The lists after 2026-12-13.** The copies are of the day of the work. Keeping them up to date is out of scope.
- **The judgement behind each result.** Whether a filing names "the same companies" or "the same amount" was Claude's reading, written down in the notes of each deal. No person checked it.
