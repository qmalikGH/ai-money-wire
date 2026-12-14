# 015 Design, second round: the explorer

Status: done on 2026-12-14, criteria 2 to 6, 8 and 10 set aside and not checked, criterion 7 met for the start page only. Approved by Q on 2026-12-13. Changed with his approval on 2026-12-14: the map comes into this package, with the seats of the companies ("Decisions needed", from "The map" to "The size of the page"). Set aside by Q for the design of the page on 2026-12-14: its criteria no longer bind the design. The rules that hold for every design are in `docs/design.md`, "Rules that stay". The report built instead, which Q made the start page on the same day, and the removal of the explorer are described there, in "The report of 2026-12-14". Met: criterion 1 (the floors), 9 (the page of all filings, `filings.html`, holds what the start page held), 11, 12 (98 requests to the SEC, no dollars for the model, `page.check`, `database.check` and `daily.check` end no line in "FAILED") and 13 (the detail of each company on the start page names its seat and where it comes from, or says that it is not on the map). Criterion 7 holds for the start page and its script `dashboard.js`, which took the place of `explorer.js`; the other pages run no script and carry no Content Security Policy. Criteria 2 to 6, 8 and 10 describe the explorer, which was removed, and were not checked

## Goal

The start page becomes an explorer on one screen: the AI stack of seven floors drawn in space, each floor a map of the world with every company at its seat, a panel that shows what the visitor selects, down to the quote and the filing at the SEC, and the newest deals of filings as tiles. It has one calm look that Q picks from three variants, and every number on it can be recomputed.

## Context

Q looked at the page of package 013 on 2026-12-13 and named what bothers him (`docs/roadmap.md`, "What package 013 found"): (1) the page is plain, not striking; (2) it looks like a weak copy of existing money maps; (3) the small companies of the filings are not on the map. On the same day he asked for several layers on top of each other, so that one can go from a general view down to a detailed one.

The first draft of this spec, on the same day, answered with a stack of seven floors and four levels, each a page of its own: the stack, a floor, a company, a deal. Claude made an example of it with the real data. Screenshots of it are in `docs/design/015-example-1-stack.jpg` to `015-example-4-deal.jpg`. Q did not approve the draft. He liked the content: the floors, the four levels and the way down to the filing. He did not like the look. It reads like a trading terminal, with typewriter labels everywhere, a ticker, many bordered cards, and everything equally loud. He wants a page that impresses at first sight, because it goes into his portfolio.

Q then worked out a direction in a chat outside this repository, from screenshots of other pages he had collected. The result is the brief `docs/design/015-brief.md`, which this spec follows. The brief decides nothing: each of its proposals is a decision below. In short:

- The start page becomes a tool on one screen: the visitor selects, the page answers. It is not a long page and not a story told by scrolling.
- The four levels of the draft become four states of one screen: nothing selected (the stack), a floor, a company, a deal.
- The look has a dark ground and one accent colour. It has one statement and one focus per screen, a large calm heading, and a typewriter font only for small labels and numbers. Depth comes from light, not from lines. Motion explains something, and none plays on a device set to reduce motion. Detail comes on click.
- The map of the companies is a second view and a package of its own.

On 2026-12-14 Q looked at two previews of the start screen, the floors as plain planes with dots in bands. He found them hard to read and asked for a version with a real map of the world, keeping the floors. Claude built it as a private preview, with seats that Claude had placed from memory and nobody had checked. Q found it "much better" and asked how the seats of the companies are found, and those of new companies. Of the three answers Claude gave, he chose the one in which the seats come by themselves from public lists. This changes the spec in the decisions from "The map" to "The size of the page", in "In scope" 8, in "Out of scope" and in criteria 3, 12 and 13.

The screenshots Q collected gave the structure, which the brief says in words. They are not style references. Q attached one of them for the look. It is another company's page, and it is not committed to this public repository.

What Claude found in the data (no request, from the copy of the tables in `data/`):

| Finding | From |
|---|---|
| The data hold 128 deals: 52 in filings since 2026-12-01, and 76 from the two public lists, not counting the 2 that the list marks "superseded". 92 of them name two companies and who pays: 31 of the filings and 61 of the lists | `data/fields.csv`, `data/deals.csv`, `data/earlier_deals.csv` |
| The deals of the lists state 5.30 trillion dollars, those of the filings 67 billion. A picture drawn by dollars shows only the lists, which is why the map of 013 shows no deal of a filing | the same files |
| 162 companies have a key, 98 of them the SEC's number. 79 of the 162 appear in no deal of the lists, only in a filing since 2026-12-01 | `data/companies.csv`, `data/deal_filings.csv`, `data/earlier_names.csv` |
| The example of the draft placed the 162 companies by hand, roughly and without a check: 45 on "Money", 27 on "Models & software", 19 on "Cloud & computing", 19 on "Data centres", 17 on "Chips & hardware", 8 on "Power & land", 27 "Outside the AI stack". On those floors, 17 of the 31 deals of filings that name who pays are between two companies of the same floor, and 14 between two floors | the example of the draft |
| Some companies fit two floors. Life360 sells an app for families and buys computing from Amazon. In the example it stands on "Models & software", because it buys the computing to run its software. The rule has to say how such cases are decided | the example of the draft |
| A map needs the place of each company. The table `companies` holds a name and a key and no place. For the 98 keys with the SEC's number, the business address is in the SEC's JSON service. The other 64, such as OpenAI, xAI, funds and foreign firms, have no address in the data | `data/companies.csv` |

## In scope

The work comes in the order of the brief. It has two points where Q looks before the work goes on.

1. **The floors.** A written rule, `docs/floors.md`. It names the seven floors of "Decisions needed", says what puts a company on each, and says what decides for a company that fits two. A table `company_floors` in the database holds each company's key, its floor, one sentence why, and who placed it. Its copy is `data/company_floors.csv`. Claude places every company under the rule. A company that is not placed yet stands under "Not placed yet", just as a new name stands as a company of its own until Claude puts it under its group (spec 012).
2. **Three variants of the look.** All three show the same small piece of the page: one floor with its dots and a wire, the panel with a deal selected, and two tiles. Each variant has its own ground, accent colour, fonts of the device and spacing. Claude shows them to Q as screenshots, `docs/design/015-variant-a.png` to `015-variant-c.png`. **Q picks one.** His pick goes into `docs/design.md` as the colours, sizes and spacing that every page uses.
3. **The start screen** (`index.html`), in the look Q picked and with the real data:
   - **The top:** the name, a large heading of one sentence, the time of the last run, and links to "All filings", "Method" and "Earlier deals".
   - **The stack**, in the centre: the seven floors as maps of the world, seen from the front at an angle and stacked with space between them. Each company is a dot at its seat on its floor (8), or under "No seat yet" beside its floor, and each deal that names two companies and who pays is a wire between their dots. A click on a floor lifts it out and lights its dots. A click on a company lights only its wires. A click on a wire selects its deal.
   - **The panel**, on the right. It always shows what is selected:
     - Nothing selected: the stack in numbers, with one bar of dots per floor, one dot per company.
     - A floor: its companies, and its deals to and from each other floor as bars of dots, one dot per deal.
     - A company: its names, its floor with the sentence why, its number at the SEC with a link where it has one, and its deals.
     - A deal of a filing: who pays whom and how much, each field with its quote, the model's label and, where the fresh sample has one, the person's label, the measured accuracy of each field, and every filing of the deal with its link to the SEC.
     - A deal of a list: the list's entry, a link to the list, and a link to its row on "Earlier deals".
   - **The tiles**, at the bottom: the newest deals of filings. A click on a tile selects its deal in the stack and in the panel.
   - **The script** `page/site/explorer.js`, as in "Decisions needed". Without a script, the page works as "Decisions needed" says.
4. **Claude's look before Q's.** Claude takes screenshots of the start screen at 1440 and at 390 pixels, with nothing selected and with a floor, a company and a deal selected. Claude looks at them and corrects what is cut off, overlaps or reads badly. **Then Q looks at the start screen on the branch.**
5. **The other pages.** "All filings" (`filings.html`) holds the table of every filing that the start page holds now. "Method" (`method.html`) holds the measurements and "How an entry gets here". "Earlier deals", the privacy notice and the legal notice get the new look. The privacy notice says what the script does and what it does not do.
6. **The checks.**
   - `page.check` recomputes every number of the start screen with code of its own, not with the code of the build: the dots, the wires, every panel and every tile.
   - It checks the rules for the script, the motion and the look in "Acceptance criteria".
   - It follows every link between pages and every link to a panel.
   - The new programs get tests.
7. **A results document**, `docs/design.md`, updated: the look Q picked, as colours, sizes and spacing; what was built; the rule of the floors in short; and screenshots of the start screen and of "All filings" on a computer and a phone.
8. **The seats** (added on 2026-12-14). A written rule, `docs/seats.md`, says where a company's seat comes from, which lists turn it into a point on the map, and what a seat is not. A table `company_seats` in the database holds each company's key, the city, the state or country, the postcode, who gave the seat ("SEC" or "Claude") and, for Claude, one sentence why. Its copy is `data/company_seats.csv`. It holds no street and no phone number.
   - For each key with the SEC's number, a program `deals/seats.py` fetches the business address from the SEC's JSON service, one request per company.
   - For each key without, Claude gives the seat by hand, with one sentence why, as for the floors.
   - Three public lists turn a seat into a point, committed in `page/geo/` in a reduced form, with the program that reduces them: the Census Bureau's list of ZIP areas for the United States, the populated places of Natural Earth for the rest of the world, and the land of Natural Earth for the map itself.
   - The daily run fetches the address of each new company with the SEC's number. A company whose seat no list places stands under "No seat yet" beside its floor, until Claude names a place of the lists for it.

## Out of scope

- A switch between the stack and a flat map: since 2026-12-14 each floor of the stack is the map ("Decisions needed", "The map")
- Where the money of a deal lands, such as the place of a data centre: a seat is the address of a company's head office
- A picture one can turn, and any library for 3D
- A search field
- Any change to the data, the labels, the fields, the deals, the company names or the rule of what counts as an AI deal. The table `company_seats` is new (In scope 8); no table that exists changes
- Fonts, images or anything else fetched from another server
- A judgment of the deals, such as a sentence about money going in a circle
- Placing companies by the model or by the SEC's industry codes
- The page in German
- The accuracy of the labels on the new forms, which Q decided to check after some weeks of running

## Acceptance criteria

1. `docs/floors.md` names the seven floors, what puts a company on each, and what decides for a company that fits two. Every key of the table `companies` has a row in `company_floors`, with a floor of the rule and one sentence why.
2. `docs/design/` holds the three variants as screenshots, and `docs/design.md` names the one Q picked, with its colours, sizes and spacing. Every colour in the style sheet of the site is one of these colours. Text and its ground differ in contrast by at least 4.5 to 1, and large text by at least 3 to 1 (the level AA of the Web Content Accessibility Guidelines). `page.check` computes both.
3. In the stack, each company with a key stands as one dot on the floor of its row in `company_floors`, or under "Not placed yet". On its floor it stands near the point of its seat, or under "No seat yet" beside the floor when no list places its seat. Each deal that names two companies and who pays stands as one wire between their dots. No other wire is drawn.
4. Every floor, company and deal in the stack has a panel, and every deal of the tiles has one too. Every number in a panel and on a tile can be recomputed from the tables, and `page.check` recomputes each one.
5. The panel of a deal of a filing shows each field with its quote and links every filing of the deal to the SEC. It shows only fields and quotes that the table of every filing shows for the same filing, so no page shows anything about a person that the page of package 013 does not. The panel of a deal of a list links to the list and to the deal's row on "Earlier deals".
6. Every floor, dot, wire and tile is a link to its panel on the same page, and without a script that link shows the panel. Every link from one page of the site to another, or to a panel, leads to something that exists.
7. The start page runs one script, `page/site/explorer.js`, and no other page runs any. The script sends nothing, stores nothing in the browser and loads nothing. It contains none of `fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon`, `import`, `eval`, `Function(`, `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `cookie`, `localStorage`, `sessionStorage`, `indexedDB`, and no address. Every page carries a Content Security Policy that lets the browser load scripts, styles and pictures only from the site's own address and connect to no address. As before, no page loads anything from another address and none has a form.
8. Something moves only in answer to a click, and every transition of the style sheet is switched off on a device set to reduce motion. `page.check` checks the style sheet.
9. Nothing that the page of package 013 shows is lost. Every filing with its label, quote and link stands on "All filings", and every measurement stands on "Method".
10. On a screen 390 pixels wide, nothing on the start page or on "All filings" is cut off, no text overlaps, and the page does not scroll sideways. Claude takes screenshots at 1440 and at 390 pixels and puts them into `docs/design.md`. Q looked at the start screen on the branch before the other pages were built, and he looks at the published page after the merge.
11. A test fails while a committed page differs from what the build writes from the copy in `data/`. A daily run that changes no data changes no page.
12. The package costs no dollars for the model. It sends requests to the SEC only for the seats: one to `data.sec.gov` per company with the SEC's number, at most 120 in the package and at most 20 in a daily run, under the rules of `CLAUDE.md`, "Talking to the SEC". `python -m page.check`, `python -m database.check` and `python -m daily.check` end no line in "FAILED". (Until 2026-12-14 this criterion said that the package sends no request to the SEC.)
13. `docs/seats.md` says where a seat comes from and what it is not. Every key of the table `companies` with the SEC's number has a row in `company_seats` that says "SEC" and holds the city, the state or country and the postcode of its business address as the SEC's JSON service gives them. Every other row says "Claude" and has one sentence why. No row holds a street or a phone number. The point of each seat is computed from the files in `page/geo/` by the rule in `docs/seats.md`, and the panel of each company names its seat and where it comes from, or says that it has none yet.

## How to check

Claude runs these and shows the output. Q looks at the screenshots of the variants and of the start screen on the branch, and at the published page in the browser after the merge, on his computer and his phone.

| Criterion | Command | What should appear |
|---|---|---|
| 1 to 9, 11 | `.venv/bin/python -m page.check` and `.venv/bin/pytest` | Every line "ok", all tests pass |
| 1, 12 | `.venv/bin/python -m database.check` | Every line "ok", the table `company_floors` among the tables |
| 2 | The screenshots `docs/design/015-variant-a.png` to `015-variant-c.png` and the section on the look in `docs/design.md` | Three variants, and Q's pick with its colours, sizes and spacing |
| 10 | The screenshots in `docs/design.md` | The start screen with nothing, a floor, a company and a deal selected, and "All filings", on a computer and a phone |
| 12 | `.venv/bin/python -m daily.check` | No line ends in "FAILED" |
| 12, 13 | `.venv/bin/python -m page.check`, `.venv/bin/pytest` and the table `sec_requests` | The lines on the seats "ok"; the requests of `deals.seats` at least one second apart |

## Decisions needed

Each decision holds the recommended choice already. One "yes" approves them all.

No new dependency, service or tool. The table `company_floors` is a new table in the database of package 014. The screenshots use the browser that is in the cloud environment already. The script is a file of our own, not a library.

Added on 2026-12-14: two new sources of data, the Census Bureau's list of ZIP areas and Natural Earth, both in the public domain, each read once and committed ("From a place to a point on the map"). The table `company_seats` is new. Reading the Census list needed the host `www2.census.gov` in the cloud environment, which Q allowed on 2026-12-14.

### A script on the start page

**Recommended:** one script of our own, `page/site/explorer.js`, served from the page's own server and committed. It contains no data. It only shows the panel of what was clicked, and it lifts, dims and lights parts of the picture that the build drew. Every page also carries a Content Security Policy: a line in the page that tells the browser to load nothing from another address and to connect nowhere, whatever a script asks. So the browser itself enforces what the privacy notice says.

**This goes against three rules in force:**

- Spec 005, "Acceptance criteria", criterion 7: "The page contains no `<script>`, no `<form>`, no `<iframe>`, and no address that a browser fetches by itself, such as a stylesheet, a picture or a font."
- Spec 013, "Acceptance criteria", criterion 4: "The browser runs nothing and fetches nothing by itself, on both pages: no script, no font, no image from elsewhere."
- The privacy notice, `page/privacy.py`, section "What this site does not do": "The site sets no cookie, runs no script and has no form."

For the pages of this package, criterion 7 of this spec takes their place. Specs 005 and 013 keep their status. Selecting, filtering and a picture that reacts, which spec 013 left out of scope ("A script on the page, a map one can drag or zoom, a search or a filter"), are what the explorer is.

**Why it is safe:** the script comes from the page's own server and sends no visitor data anywhere. The privacy notice keeps the sentence that the browser loads nothing from another address. A visitor without a script still reaches every panel.

**Alternative:** no script at all. Every selection works through the address of the page and the style sheet alone: the link `#cik-1018724` shows that panel. This needs no change to the rules, but the picture cannot light the wires of a company, a click makes the page jump, and the motion is lost.

### How the stack is drawn

**Recommended**, changed on 2026-12-14: each floor is a map of the world, drawn in SVG as a sheet seen from the front at a fixed angle, the sheets stacked with space between them. The Python build draws it as the map of 013 is drawn now. There is no dependency, every line can be reviewed, and `page.check` can count the dots and wires in it. Until 2026-12-14 this row recommended plain planes without a map, in isometric view.

**Alternative:** real 3D with a library such as three.js, committed as a file. The picture can then be turned, but it is a dependency (`CLAUDE.md`, "How we work", rule 6: "Ask before adding a dependency, a service or a tool") with far more code than Q can review.

### How the data reach the script

**Recommended:** they do not reach it. The build writes the panel of every selection into the page as HTML, hidden until it is selected: the stack in numbers, 7 floors, 162 companies and 128 deals. The script reads only the key of what was clicked. `page.check` checks the panels as it checks the table of every filing now, with code of its own.

**This differs from both options of the brief** ("Open, for Claude to recommend in the spec", point 2: "A JSON block in the page or a JSON file in `page/site/`"). With either of those, the script would write the panels, so the arithmetic and the wording would sit in the script, which Python's checks cannot read. A visitor without a script would see no panel at all.

**Alternative:** a JSON block in the page, which the build writes from the tables and the script turns into panels. `page.check` recomputes the JSON. The page is smaller, but the script is larger and holds the wording of every panel.

### Without a script

**Recommended:** the stack stands as a still picture. Every floor, dot, wire and tile in it is a link to its panel on the same page, and the style sheet shows the panel whose link was followed. Every control is a link, not a button, so it also works without a script. This keeps the still picture with links of the draft, as the brief proposes ("Open, for Claude to recommend in the spec", point 3), with the panels on the same page instead of 230 pages of their own.

**Alternative:** the four levels of the draft as pages of their own, one per floor, company and deal, linked from the still picture.

### The phone

**Recommended:** at 390 pixels the stack fills the width of the screen. It shows the floors and the dots, with no names inside the picture. The panel stands below the picture, and the tiles stand in one column below the panel. The page does not scroll sideways.

**This differs from the map of 013**, which keeps its size on a phone and scrolls sideways in its own box (`docs/design.md`, "How the map is drawn").

**Alternative:** the picture keeps its size on a phone and scrolls sideways in its own box, as the map of 013 does.

### Motion

**Recommended:** motion only in answer to a click, made by the style sheet. A selected floor rises, the others step back, and the wires of a selected company light up. Nothing moves by itself: no ticker and no running light. On a device set to reduce motion, nothing moves.

**This goes against a rule of spec 013:** `page/check.py` refuses the parts of a picture that "change the picture by themselves" (the SVG tags `animate`, `animateMotion`, `animateTransform` and `set`). These stay refused. The motion of this package is in the style sheet and starts only with a click.

**Alternative:** nothing moves. A click changes the picture at once.

### The look

**Recommended:** three variants as the brief describes them ("The look"), each with a dark ground, one accent colour used sparingly, and the fonts of the device. The typewriter font is used only for small labels and numbers. Each variant has much empty space and almost no borders. They differ in their ground, their accent and their type sizes. Q picks one.

**This goes against what Q attached:** the screenshot that Q attached for the look has a light ground and five colours, while the brief's list says "a dark ground and one accent colour". The variants follow the list. What read like a trading terminal in the draft, as the brief says, were "typewriter labels everywhere, a ticker, many bordered cards, everything equally loud" (`docs/design/015-brief.md`, first section). In the variants these are gone. Corrected on 2026-12-14: an earlier version of this row said that the draft's dark look with amber read like a terminal. Q did not say that, and on 2026-12-14 he said that he never rejected look B with its amber; he picked it.

**Alternative:** two of the three variants on a dark ground and one on a light ground, so the screenshot can be compared too.

### The fonts

**Recommended:** the fonts the visitor's device already has, as the brief asks ("Nothing is fetched from another server. No Mapbox, no CDN, no web fonts").

**Alternative:** one font file under an open licence, committed in `page/site/` and loaded from the page's own server, so no third party sees the visitor. The large heading then looks the same on every device. It costs about 50 to 100 kilobytes and a line on the licence, and the brief's rule "no web fonts" would change for it.

### The floors

**Recommended:** seven floors, from top to bottom:

1. Money: banks, funds and investors.
2. Models & software: who builds AI models or software and buys the computing to run it.
3. Cloud & computing: who rents out computing.
4. Data centres: who builds, owns or runs the buildings.
5. Chips & hardware: chips, servers and networking.
6. Power & land: electricity, energy and land.
7. Outside the AI stack: whose main business is elsewhere, such as aviation, paper or health.

A company stands on the floor of the business it does in its deals. Where it has several, it stands on the floor of the one that brings it the most revenue. Q liked the floors of the draft.

**Alternative:** five floors, without "Money" and "Outside the AI stack". Banks and funds then stand on the floor they finance, and companies of other businesses on the floor of what they buy.

### Who places a company on its floor

**Recommended:** Claude, by hand, under the rule in `docs/floors.md`, with one sentence why for each company. A new company of the daily run stands under "Not placed yet" until Claude places it. This costs nothing, and the reason for each placement can be read.

**Alternative:** the model places each new company from its filings. No company waits, but it costs a little on each run and needs a measurement first. The SEC's industry codes are no alternative: they know no AI, and Microsoft stands there as "prepackaged software".

### How a wire looks

**Recommended:** one wire per deal, every wire equally thin:

- The wire of a deal of a filing has the accent colour.
- The wire of a deal of a list is quiet.
- A deal that is not final is dotted.
- A deal between two companies of one floor is an arc on that floor.

The dollars stand in the panel, not in the width of the wire. A wire stands for a deal, and the sums of the lists, about 80 times those of the filings, do not cover the filings.

**This differs from the draft**, which drew the wires of filings on the left of the stack and those of the lists on the right, each wider for more dollars. In a picture seen from above at an angle, the wires run between dots and have no left and right.

**Alternative:** a wire grows wider with its dollars, on two scales of width, one for the filings and one for the lists.

### Which deals get a panel

**Recommended:** every deal, 128 today. A deal of a list shows the list's entry, links to the list and to its row on "Earlier deals", and says that only a sample of 20 of the lists' deals was checked against a filing (spec 010).

**Alternative:** only the 52 deals of filings. A wire of a list then leads straight to its row on "Earlier deals".

### What moves off the start page

**Recommended:** the start page holds the explorer. The table of every filing moves to a page "All filings" (`filings.html`). The measurements move to a page "Method" (`method.html`): how often the model is right, the person's check, the fields, the missed deals, the counts per day and "How an entry gets here". The map of 013, the circle of the 12 largest companies, is replaced by the stack. The brief keeps this from the draft ("Rules that stay": "The table of every filing and the measurements move to pages of their own").

**Alternative:** everything stays on the start page, below the explorer, as one long page.

### The map

Changed on 2026-12-14. Until then this row recommended a package of its own after this one, with a switch between stack and map, and Q approved that on 2026-12-13.

**Recommended:** the map in this package, as the floors of the stack. Each of the seven floors is a map of the world, and each company stands at its seat on its floor ("How the stack is drawn"). There is no switch, because the stack is the map.

**This goes against a plan Q approved:** this row recommended the map as a package of its own on 2026-12-13, and Q said yes. It follows his wish of 2026-12-14 for a real world map with the floors, and the cut of the packages of 2026-12-12, which had "Map and design" as one package (`docs/roadmap.md`, "How the packages are cut").

**Alternative:** this package ends without a map, and the map with the seats becomes package 016.

### Where a company's seat comes from

**Recommended:**

- For the 98 keys with the SEC's number: the business address from the SEC's JSON service, `https://data.sec.gov/submissions/CIK##########.json`, one request per company, through the project's client for the SEC: at most one request a second, every request in the table `sec_requests`, the cache, and the rule for a refusal. The table keeps the city, the state or country and the postcode, and no street and no phone number. Claude does not overrule the SEC's address.
- For the 64 keys without it, such as OpenAI, funds and foreign firms: Claude gives the seat by hand, with one sentence why, as for the floors.

**This goes against two rules of this spec as Q approved it:** criterion 12 said "sends no request to the SEC"; the package now sends about 98, once. "Out of scope" said "Any change to the data"; a table is added, and no table that exists changes.

**Alternative:** Claude gives all 162 seats by hand, and the package sends no request to the SEC.

### From a place to a point on the map

**Recommended:**

- In the United States, the postcode becomes the inner point of its ZIP area, from the Census Bureau's Gazetteer file of ZIP Code Tabulation Areas (2024, about 33,800 areas, in the public domain). A postcode that is no ZIP area, such as one of a post office box, takes the mean of the areas with the same first three digits.
- Elsewhere, the city and the country become a place of the populated places of Natural Earth (version 5.1.2, 7,342 places, in the public domain).
- The land of the map comes from Natural Earth too, in its coarsest scale, instead of the copy in the npm package world-atlas that the preview used.
- Reduced copies of the three lists are committed in `page/geo/`, with the program that reduces them. The page loads nothing from another address.
- A seat that no list places stands under "No seat yet" beside its floor, until Claude names a place of the lists for it, with one sentence why.

**New sources of data** (`CLAUDE.md`, "How we work", rule 6: "Ask before adding a dependency, a service or a tool"): this row is the question. Reading the Census list once needs the host `www2.census.gov` in the cloud environment. The daily run on GitHub needs no host for it.

**Alternative:** Natural Earth alone. Of the 64 places of the preview, 18 are not among its places, such as Redmond, Menlo Park, Mountain View, Sunnyvale, Palo Alto and Armonk, so about one new company of the United States in four would wait for Claude.

### New companies in the daily run

**Recommended:** after the step that puts the rows into deals, the run fetches the business address of each company with the SEC's number that has no seat yet: at most 20 requests a run, and none after a refusal in the same run. A new company without the SEC's number stands under "No seat yet" until Claude gives its seat, as it stands under "Not placed yet" until Claude places it.

**Alternative:** no new step in the daily run. Claude fetches the seats when he places the floors.

### What the page says about a seat

**Recommended:** the panel of a company names its seat and where it comes from: "from the SEC's record of its business address", or "placed by Claude" with the sentence why. The overview says that a seat is the address of a company's head office, not the place where the money of a deal lands: data centres stand elsewhere.

**Alternative:** the place alone, without where it comes from.

### The size of the page

**Recommended:** rule 7 of `page.check` stays ("nothing fetched", which refuses the SVG tag `use`, decided in spec 013). Each floor therefore carries its own drawing of the land. The start page grows from 551 to about 793 kilobytes, and from 69 to about 135 kilobytes in the compressed form in which GitHub Pages sends it.

**Alternative:** rule 7 allows `<use href="#…">` for a part of the same page, and the land is drawn once. The page is smaller, but a rule of spec 013 changes.

### Other decisions

| Decision | Recommended | Why | Alternative |
|---|---|---|---|
| The tiles | The 12 newest deals of filings, newest first by the day of their first filing, each with its day, kind, companies and amount | One row of tiles on a computer. A deal that is filed again is not new, as on the page of 013 | One column per filing day of the last week |
| The address of a selection | By key: `#cik-1018724` for a company, `#deal-0001581760-26-000200` for a deal, `#floor-money` for a floor | A key does not change when a name does, and a selection can be linked to | By name: `#amazon` |
| A deal without two named companies or without a payer | No wire. Its company's dot is lit and its panel opens | A wire needs two ends and a direction | A short wire to an empty point "unnamed" |
| The order of the work | As the brief says: the floors, then the three variants, Q's pick, the start screen, Q's look, then the other pages, the checks and `docs/design.md` | Q sees the look before anything is built in it | Everything built at once, and Q sees the end |
| The privacy notice | The sentence "runs no script" is replaced by what `explorer.js` does and does not do, with a new date | The notice has to stay true | – |

## Open questions

None.

## New concepts

- **Explorer:** a page on which the visitor selects and the page answers, instead of reading from top to bottom.
- **Floor:** one layer of the AI stack, such as "Cloud & computing". Each company stands on one floor, and a deal between two companies is a wire between their dots.
- **Panel:** the part of the explorer on the right that always shows what is selected: the stack, a floor, a company or a deal. The four states take the place of the four levels of the draft.
- **Isometric:** a way of drawing in space at a fixed angle, in which lines of the same length stay the same length. The picture looks three-dimensional and can still be drawn as SVG.
- **Seat:** the city of a company's head office, as the SEC's record of its business address gives it, or as Claude gives it for a company without the SEC's number.
- **ZIP Code Tabulation Area:** the area of a US postcode as the Census Bureau draws it. Its inner point stands for the postcode on the map.
- **Natural Earth:** a public collection of maps of the world, in the public domain, made by volunteers and kept on GitHub.
- **Content Security Policy:** a line in a page that tells the browser from where it may load scripts, styles and pictures and where it may connect. The browser refuses everything else, even if a script asks for it.
- **The address of a selection:** the part of a page's address after `#`. A link to `#cik-1018724` opens that company's panel. The style sheet can show a part of the page when the address names it, without a script.
- **Reduce motion:** a setting of phones and computers for people whom moving pictures bother. A style sheet can ask for it and then move nothing.
- **Contrast ratio:** how far the brightness of text and its ground differ, from 1 to 1 (equal) to 21 to 1 (black on white). Level AA of the Web Content Accessibility Guidelines asks for at least 4.5 to 1 for text.
