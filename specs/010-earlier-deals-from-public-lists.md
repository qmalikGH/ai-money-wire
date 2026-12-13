# 010 Earlier deals from public lists

Status: approved

## Goal

The page shows the AI deals from before December 2026 that public lists already record. Each deal is shown with the list it comes from. Claude checks a random sample of them against the companies' own filings at the SEC. The page says how many of the sample agreed. This costs nothing for the model. All numbers can be recomputed from files in the repository.

## Context

The page starts on 2026-12-01. Reading the filings of earlier months with the model would cost about 100 dollars for 15 months. On 2026-12-13 Q decided that this is too much for now: "für ein Hobbyprojekt sind diese Kosten, die Vergangenheit nachzuholen, einfach viel zu viel". The project starts from the public lists. If that turns out to be too little as a baseline, the filings can still be read later.

What earlier packages found and sent to this spec:

| Finding | From |
|---|---|
| The AI Compute Deal Ledger of Regards of Wallstreet is free to use under the licence CC BY 4.0. A copy of 2026-12-05 is in `source_check/data/ledger.csv` | Package 001 |
| Of its 65 deals, package 001 found 33 in an 8-K, and 52 in some filing at the SEC. Some deals of the ledger are totals, such as a backlog, and not one agreement | Package 001 |
| Claude labelled the 337 filings of the labelled set in the session. That cost nothing for the model | Package 002 |

What Claude found while writing this spec:

- **The ledger has grown a little.** On 2026-12-13 it lists 66 deals, updated on 2026-12-11. 64 of them were announced before December 2026. For 26 of these 64 it links to a document at sec.gov.
- **Few other lists can be used.** A web search found three more. Epoch AI's "AI Data Centers" is under the licence CC BY, but it records data centers, not agreements between companies. The "AI data center buildout and funding tracker" offers a CSV file; its terms are not known yet. The "AI Datacentre & Compute Deals Tracker" sells its data. This session cannot open the first two pages yet: their hosts are not in the network of the cloud environment.
- **A list is not a filing.** A row of such a list has no quote that a program found in a filing. So these deals cannot be rows of the table of the page, where every row has one.

## In scope

1. **The lists.** The ledger, copied on the day of the work, with its name, link, licence and date. A further list joins only if its licence allows copying and it records agreements between companies. For each list the spec's decision says why it joins or not. Only the columns that name the companies, the date, the amount, the kind, the status and the sources are kept.
2. **One list of earlier deals**, `earlier/data/deals.csv`. One row per deal announced before 2026-12-01. A deal that two lists name is one row, and the row says which lists name it. Claude decides by hand which rows are the same deal, and writes down each merge.
3. **No person.** Claude reads every name before the commit. A private person is stored as "an individual".
4. **The sample.** 20 deals drawn with a seed. For each, Claude looks for the filing at the SEC that reports it and records whether the filing names the same companies, the same amount and a date that fits. A quote shows it, and a program checks the quote word for word.
5. **The numbers file** `docs/earlier-numbers.md`: the deals of each list, the merges, the result of T17 and every deal of the sample. A program writes it from files in the repository.
6. **The page.** A page of its own, "Earlier deals", linked from the main page. It lists the deals with their date, companies, amount and the list they come from, with a link. A deal of the sample shows the filing and the result of the check. The page says where the deals come from, that only the sample was checked, and the result of T17.

## Out of scope

- Reading the filings of earlier months with the model. Decided by Q on 2026-12-13: too expensive for now
- Lists that have to be paid for
- Keeping the lists up to date. The copies are of the day of the work
- Deals announced from 2026-12-01 on. The page has those from the filings
- Merging an earlier deal with a row of the page, or one name per company across lists ("Deals and company names")
- Any change to the daily run, the rule, the instructions or a stored row

## Acceptance criteria

1. The part "T17" of this spec has not changed since the commit that set the status to approved. The sample was drawn and committed before Claude looked for its first filing.
2. Each list that joined is in `earlier/data/` with its name, link, licence and the date it was copied. No list without a licence that allows copying is in the repository.
3. `earlier/data/deals.csv` has one row for each deal of the lists announced before 2026-12-01, less the merges. Each merge is written down. No row holds the name of a person.
4. Each deal of the sample has a result: the filing found or not, and whether companies, amount and date agree. Each quote of the sample stands word for word in its filing.
5. `docs/earlier-numbers.md` holds the counts per list, the merges, T17 with its band and every deal of the sample. A program writes it.
6. The page "Earlier deals" shows every row of `earlier/data/deals.csv` with its source, and the sample with its result. The main page links to it. A test fails while the committed page differs from what the build writes.
7. The model was not asked. At most 100 requests went to the SEC. The cache is deleted. `python -m earlier.check`, `python -m page.check` and `python -m daily.check` end no line in "FAILED". No file holds a secret, an e-mail address or the name of a person.

## How to check

Claude runs these and shows the output. Q looks at the page in the pull request in the browser.

| Criterion | Command | What should appear |
|---|---|---|
| 1 to 5, 7 | `.venv/bin/python -m earlier.check` | One line per criterion, each ending in "ok" |
| 6 | `.venv/bin/python -m page.check` and `.venv/bin/pytest` | Every line "ok", all tests pass |
| 7 | `.venv/bin/python -m daily.check` | No line ends in "FAILED" |

## Decisions needed

Each decision holds the recommended choice already. One "yes" approves them all.

No new dependency or service. One change to the network of the cloud environment, see "The other lists".

### The way

**Recommended:** the earlier deals come from public lists. Claude checks a sample. No cost for the model.

**Alternative:** the model reads the filings of earlier months. It finds also the small deals that no list records. About 3 dollars a month of filings with a filter for AI words, about 7 without one. Q decided on 2026-12-13 against it for now.

### The other lists

**Recommended:** the ledger joins. Claude reads the terms of the "AI data center buildout and funding tracker" and of Epoch AI's "AI Data Centers". For that the cloud environment has to reach `carbonneutraldatacenter.com` and `epoch.ai`, and Claude asks for this in an approval prompt. A list joins only if its terms allow copying and it records agreements between companies. If none does, the package works with the ledger alone and says so.

**Alternative:** only the ledger, without looking at other lists.

### A row of a list on the page

**Recommended:** a page of its own, "Earlier deals", not the table of the main page. Its text says that the deals come from public lists and that only the sample was checked against a filing. This is an exception to the rule that every row of the page links to the filing it came from and has a quote. `CLAUDE.md` records it.

**Alternative:** only the deals of the sample whose filing agreed appear on the page. That is about 15 deals. The rule stays without exception.

### T17: does the sample agree with the filings

A deal of the sample agrees when a filing at the SEC names the same companies, the same amount as the list (rounded as the list rounds it) and a date within 30 days of the list's. A deal for which no filing is found, for example because no party files with the SEC, counts apart and not as a disagreement.

| Agreed, of the sample's deals with a filing | What follows |
|---|---|
| 90 % or more | The page shows the earlier deals with this number |
| 70 % to 89 % | The page shows them with this number. The numbers file lists every difference |
| Less than 70 % | The earlier deals are not shown. Q decides how to go on |

Why 20 deals: Claude reads them in the session, which costs nothing for the model. 20 show a gross problem of a list, not an exact share: with 18 of 20, the share lies between about 68 % and 99 %.

**Alternative:** 40 deals, a narrower interval, about twice the work.

### Other decisions

| Decision | Recommended | Why | Alternative |
|---|---|---|---|
| How Claude finds the filing | First the link to sec.gov that the list gives. Otherwise the filings of the companies at `data.sec.gov`, in a window of 30 days before and 120 days after the list's date, as in package 001 | Structured sources first. The window is that of package 001 | The full-text search of the SEC. It is not a documented interface |
| Which copy of the ledger | A new copy of the day of the work | It has one deal more, and the copy of package 001 stays as it is | The copy of 2026-12-05 |
| The seed | 20261213 | The day of this spec | Another number |
| The folder | `earlier/` | Says what it holds | `history/` |

## Open questions

None.

## New concepts

- **Public list:** a table of deals that someone else keeps and publishes, such as the ledger.
- **Licence:** the terms under which a list may be copied. CC BY allows it if the source is named.
- **Sample:** a few deals drawn at random. Checking them shows whether a list is roughly right, without checking every deal.
- **Merge:** two rows of different lists that describe the same deal become one row.
