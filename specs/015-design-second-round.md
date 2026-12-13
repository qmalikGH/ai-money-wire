# 015 Design, second round

Status: draft

## Goal

The page shows the AI boom as a stack of floors, from the money at the top to the power at the bottom, and every company of the data stands on its floor, the small ones of the filings too. One can zoom in four steps, each a page of its own: the stack, a floor, a company, a deal, and from the deal to the filing at the SEC.

## Context

Q looked at the page of package 013 on 2026-12-13 and named what bothers him (`docs/roadmap.md`, "What package 013 found"): (1) the page is plain, not striking; (2) it looks like a weak copy of existing money maps; (3) the small companies of the filings are not on the map. On the same day he asked for "a cool page", with several layers on top of each other, so that one can jump from a general view to a detailed one.

Claude made an example of such a page on 2026-12-13, with the real data of `data/` and a rough placement of the companies, by hand and not checked. It is a design canvas in Q's Claude account, "AI Money Wire – Design, zweite Runde (Beispiel)", with one path one can click: the stack, the floor "Cloud & computing", Amazon, the deal of Life360 with Amazon, the filing. Screenshots of it are in `docs/design/015-example-1-stack.jpg` to `015-example-4-deal.jpg`.

What Claude found in the data (no request, from the copy of the tables in `data/`):

| Finding | From |
|---|---|
| The data hold 128 deals: 52 in filings since 2026-12-01 and 76 from the two public lists (the 2 the list marks "superseded" not counted). 92 of them name who pays: 31 of the filings, 61 of the lists | `data/fields.csv`, `data/deals.csv`, `data/earlier_deals.csv` |
| The deals of the lists state 5.30 trillion dollars, those of the filings 67 billion. A map drawn by dollars shows only the lists, which is why the map of 013 shows no deal of a filing | the same files |
| 162 companies have a key. 79 of them appear in no deal of the lists, only in a filing since 2026-12-01 | `data/companies.csv`, `data/deal_filings.csv`, `data/earlier_names.csv` |
| A company's business decides where it stands in the AI boom: a bank lends, a cloud rents out computing, a chip maker sells chips. Placed by hand on seven floors, the 162 companies stand 45 on "Money", 27 on "Models & software", 19 on "Cloud & computing", 19 on "Data centres", 17 on "Chips & hardware", 8 on "Power & land" and 27 "Outside the AI stack" | the example's placement |
| On those floors, 17 of the 31 deals of filings that name who pays are between two companies of the same floor, 14 between two floors | the same |
| Some companies fit two floors. Life360 sells an app for families and buys computing from Amazon: in the example it stands on "Models & software", because it buys the computing to run its software. The rule has to say such cases | the example |

## In scope

1. **The floors.** A written rule `docs/floors.md`: the seven floors of "Decisions needed", what puts a company on each, and what decides for a company that fits two. A table `company_floors` in the database with each company's key, its floor, one sentence why, and who placed it, and its copy `data/company_floors.csv`. Claude places every company under the rule. A company not placed yet stands under "Not placed yet", as a new name stands as a company of its own until Claude puts it under its group (spec 012).
2. **Level 1, the stack** (`index.html`): the header; a line of the newest deals of filings; the question, one sentence and four tiles; the stack as a picture, each floor a band, each company a dot on it, a dot in amber for a company with a deal in a filing; the wires between floors, the deals of filings on the left and those of the lists on the right, as in "Decisions needed"; the deals within one floor as a count on the floor; a card for each floor; "Below the giants", the companies that only the filings show, by floor; "How an entry gets here".
3. **Level 2, a floor** (`floors/<floor>.html`, one page per floor): where the floor sits in the stack; tiles; the money paid to the floor and by it, per other floor, with the deals of filings counted apart; a card for every company of the floor, ordered by its dollars; the deals of filings of the floor as a table.
4. **Level 3, a company** (`companies/<key>.html`, one page per key): its names in the data, its floor, its number at the SEC with a link where it has one, how many of its own filings were read; tiles; its wires, who pays it on the left and whom it pays on the right; its deals on a line of time; a table of all its deals, each linked to its deal page or to its row on "Earlier deals".
5. **Level 4, a deal** (`deals/<deal>.html`, one page per deal of a filing): who pays whom how much, as a picture; the five fields, each with its quote and the note that it was found word for word in the filing; the label of the model and, where the fresh sample has one, the person's label; how far to trust the row, with the measured numbers; every filing of the deal with its link to the SEC; where the wire runs in the stack.
6. **The way between levels.** A row "Zoom" on every page of the four levels, which names the levels above and links to each. Every company, floor and deal named on a page links to its page.
7. **The other pages.** "Earlier deals", "Privacy" and the legal notice in the new look. The table of every filing and the measurements move from the start page to pages of their own, as in "Decisions needed".
8. **The look and the motion** as in "Decisions needed", with fonts the visitor's device already has.
9. **The checks.** `page.check` checks every page, recomputes every number of the four levels from the tables of the database, with code of its own and not with the code of the build, and follows every link between pages. Tests for the new programs.
10. **A results document** `docs/design.md`, updated: what was built, the rule of the floors in short, and screenshots of one page of each level on a computer and a phone.

## Out of scope

- Any change to the data, the labels, the fields, the deals, the company names or the rule of what counts as an AI deal
- A script on the page, a search, a filter, a picture one can drag or zoom
- Fonts, images or anything else fetched from another server
- A judgment of the deals, such as a sentence about money going in a circle
- A page of its own for a deal of the lists: it keeps its row on "Earlier deals"
- Placing companies by the model or by the SEC's industry codes
- The page in German
- The accuracy of the labels on the new forms, which Q decided to check after some weeks of running

## Acceptance criteria

1. `docs/floors.md` names the seven floors, what puts a company on each, and what decides for a company that fits two. Every key of the table `companies` has a row in `company_floors` with a floor of the rule and one sentence why.
2. The site holds the start page, one page per floor, one page per key of `companies`, and one page per deal of a filing that the page shows. `page.check` counts them against the tables.
3. Every page of the four levels has the row "Zoom", and each level in it links to the page of that level. Every link from one page of the site to another leads to a page that exists. Every deal page links to every filing of its deal at the SEC.
4. Every number on the pages of the four levels, the tiles, the wires, the dots, the cards, the tables and the line of time, can be recomputed from the tables. `page.check` recomputes each one.
5. Each company with a key stands as a dot on the floor of its row in `company_floors`, or under "Not placed yet". "Below the giants" lists exactly the companies in a deal of a filing and in no deal of the lists.
6. Each wire of the stack stands for the deals between two floors as "Decisions needed" says: the deals of filings and those of the lists apart, a wider wire for more dollars, a dotted wire where no deal of it states dollars.
7. A deal page shows only fields and quotes that the table of every filing shows for the same filing, so no page shows anything about a person that the page of package 013 does not. No page shows a name or a contact detail of a person, except the legal notice as before.
8. Nothing that the page of package 013 shows is lost: every filing with its label, quote and link, and every measurement, stands on one of the pages, as "Decisions needed" says.
9. On every page the browser runs nothing and fetches nothing by itself: no script, no form, no frame, no font or image from elsewhere. What moves on a page moves as "Decisions needed" says, and not at all on a device set to reduce motion.
10. On a screen 390 pixels wide, nothing on the start page or on one page of each other level is cut off and no text overlaps; a picture wider than the screen scrolls in its own box. Claude takes screenshots at 1440 and at 390 pixels and puts them into `docs/design.md`. Q looks at the published page after the merge.
11. A test fails while a committed page differs from what the build writes from the copy in `data/`. A daily run that changes no data changes no page.
12. The package costs no dollars for the model and sends no request to the SEC. `python -m page.check`, `python -m database.check` and `python -m daily.check` end no line in "FAILED".

## How to check

Claude runs these and shows the output. Q looks at the published page in the browser after the merge, on his computer and his phone.

| Criterion | Command | What should appear |
|---|---|---|
| 1 to 9, 11 | `.venv/bin/python -m page.check` and `.venv/bin/pytest` | Every line "ok", all tests pass |
| 1, 12 | `.venv/bin/python -m database.check` | Every line "ok", the table `company_floors` among the tables |
| 10 | The screenshots in `docs/design.md` | One page of each level on a computer and a phone |
| 12 | `.venv/bin/python -m daily.check` | No line ends in "FAILED" |

## Decisions needed

Each decision holds the recommended choice already. One "yes" approves them all.

No new dependency, service or tool. The table `company_floors` is a new table in the database of package 014. The screenshots use the browser that is in the cloud environment already.

### The look

**Recommended:** dark, "amber wire on ink": a near-black ground, the deals of filings in amber, those of the lists in slate grey, numbers in a typewriter font of the device. It looks like no money map Claude knows of, and the amber wires carry the name "Wire".

**This goes against a plan of Q's:** the light colours of Q's mock-up of 2026-12-05, which spec 013 took over (blue, orange and slate on a light grey ground).

**Alternative:** the light colours of the mock-up, with the new levels and the stack.

### Motion

**Recommended:** a little motion, made by the page's style sheet, not by a script: a light runs along the amber wires of filings, the line of the newest deals runs across the top, and the browser fades from one page to the next. On a device set to reduce motion nothing moves.

**This goes against a rule of spec 013:** nothing in the map changes by itself (`page/check.py` refuses the parts of a picture that move it).

**Alternative:** nothing moves.

### The floors

**Recommended:** seven floors, from top to bottom: Money (banks, funds, investors); Models & software (who builds AI models or software and buys the computing to run it); Cloud & computing (who rents out computing); Data centres (who builds, owns or runs the buildings); Chips & hardware (chips, servers, networking); Power & land (electricity, energy, land); Outside the AI stack (whose main business is elsewhere, such as aviation, paper or health). A company stands on the floor of the business it does in the deal; where it has several, the one that brings it the most revenue.

**Alternative:** five floors, without "Money" and "Outside the AI stack": banks and funds then stand on the floor they finance, and companies of other businesses on the floor of what they buy.

### Who places a company on its floor

**Recommended:** Claude, by hand, under the rule in `docs/floors.md`, with one sentence why for each company. A new company of the daily run stands under "Not placed yet" until Claude places it. Costs nothing, and the reason of each placement can be read.

**Alternative:** the model places each new company from its filings. No company waits, but it costs a little on each run and needs a measurement first. The SEC's industry codes are no alternative: they know no AI, and Microsoft stands there as "prepackaged software".

### Filings and lists on the stack

**Recommended:** apart: the wires of the filings on the left of the stack, those of the lists on the right, each with its own scale of width. The deals of the filings stay visible next to the 80 times larger sums of the lists.

**Alternative:** one set of wires, the colour of a wire tells where it comes from. Then the lists cover the filings, as on the map of 013.

### Which deals get a page of their own

**Recommended:** every deal of a filing, 52 today. A deal of the lists keeps its row on "Earlier deals", and the company pages link to it.

**Alternative:** a page for each deal of the lists too, 76 more, with the list's text where a deal of a filing shows its quotes.

### What moves off the start page

**Recommended:** the start page holds the stack and what leads into it. The table of every filing moves to a page "All filings" (`filings.html`), the measurements (how often the model is right, the person's check, the fields, the missed deals, the counts per day) to a page "Method" (`method.html`). The map of 013, the circle of the 12 largest companies, is replaced by the stack.

**Alternative:** everything stays on the start page, below the stack, as one long page as now.

### Other decisions

| Decision | Recommended | Why | Alternative |
|---|---|---|---|
| The wires of a company with many deals | At most eight on each side, the largest; the table below lists all | More do not fit beside the company | All of them, in a picture that grows |
| The time of the run | Only on the start page | Then a run rewrites only the pages whose data changed, not all of the about 230 | On every page |
| The address of a page | By key: `companies/cik-1018724.html`, `deals/0001581760-26-000200.html` | A key does not change when a name does | By name: `companies/amazon.html` |
| A picture on a phone | Keeps its size and scrolls sideways in its own box; the cards below it say the same in words | A smaller picture could not be read | A second, narrow picture for phones |

## Open questions

None.

## New concepts

- **Floor:** one layer of the AI stack, such as "Cloud & computing". Each company stands on one floor; a deal between two floors is a wire between them.
- **Level:** one of the four zoom steps, the stack, a floor, a company, a deal. Each is a page of its own, and the row "Zoom" shows where one is.
- **Reduce motion:** a setting of phones and computers for people whom moving pictures bother. A style sheet can ask for it and then move nothing.
- **Fade between pages:** a rule of the style sheet that lets the browser blend one page into the next of the same site, without a script. A browser that does not know it simply opens the next page.
