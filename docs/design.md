# Design of the page

The design of the page, newest first: the published start page of 2026-12-19, Explore, its maps and the intro of package 020, the intro, the proof and the review of package 019, the story page of package 018, the detailed map of package 016, the report of 2026-12-14, then the results of package 013.

## The published start page of 2026-12-19

Q published a new start page on 2026-12-19 (`portfolio/`, commit `336282a`). The workflow "Page" builds it from the committed files and writes it over the story page in what it publishes. Everything below about "the start page" describes the pages before it.

From top to bottom: the question and who orders from whom, the latest deals, the 3D explorer (the "Explore" of the story page, in a frame), four counts, one filing with its quote, the rankings of buyers, suppliers and financing, what is left without the two largest buyers, and how it was built.

Package 024 ([`specs/024-clean-up.md`](../specs/024-clean-up.md)), part A, brought it under the rules that hold for every design ("Rules that stay", below):

- **Policy.** The page carries a Content Security Policy. It names every script and style block by its checksum, those of the explorer too, because the frame is held to the policy of the page. It allows no connection and no picture. Only the attribute `style` is open, because the bars take their width from it.
- **Tests.** `tests/test_portfolio.py` builds the page on every push and in the daily run, and counts its orders, financing, deals from filings, matched filings, filings read and newest deals again. It expects no number of one day: on 2026-12-31 it passed with the data up to 2026-12-18 and with those up to 12-28. A build that no longer fits the story page stops with an error.
- **In a browser.** `python -m portfolio.smoke` clicks through the page at 360, 390, 1024 and 1440 pixels, by hand. It fails on an error, on a violation of the policy and on any request. On 2026-12-31 it passed at all four widths, and it noticed three faults that were put in on purpose: a refused style, a picture from another address and a wrong checksum.
- **Latest deals**, asked for by Q on 2026-12-31, stands right under the headline, above the 3D explorer. Before, the newest deals were section 04, far down. It shows the four newest deals from filings; "All deals" opens every one, the newest first, with a search. Since package 025 the four under the headline are the newest that state an amount, the panel has a switch "Only with an amount", and an amount in another currency has its dollars in front ("≈ $10 billion (13.4 trillion KRW)"). Within a day the largest dollar amount comes first, then megawatts and currencies without a rate, and last the deals without an amount. For this the story page's data hold every deal from filings instead of the newest eight, and `page.check` counts all of them again (line "018-8 the newest deals"). The window "Newest deals" of the story page still shows eight.
- **Links.** The foot of the page links to "All filings" and "Earlier deals". Otherwise the page looks as before: full-page pictures before and after, at 1440 and 390 pixels, differ only in the foot.

Not checked: a browser other than Chromium, and a real phone.

## Explore, its maps and the intro of package 020

After package 019 Q looked at the published page on 2026-12-17 and named six points: the towers of Explore look different from those of "How big?", the cubes that float between the towers disturb, the world map cannot be zoomed, Explore should start on the world, it is unclear what filings and deals are and what the colours mean, and it should be clearer that the data are daily. Claude proposed a solution for each, and Q approved them ([`specs/020-explore-and-intro.md`](../specs/020-explore-and-intro.md)).

### What changed

- **One look for the towers.** Explore's city draws its towers as chapter 1 does, in the scale of chapter 1: one block in the layer's colour, a storey of $20 bn, as tall as what the company receives. A switch "Receives | Pays" under the views shows what a company pays instead, in its own scale, so that the largest payer is as tall as the largest receiver. The maps keep their smaller scale, of the measure shown. The pale body of what a company pays is gone, and the key of the card says only "One storey: $20 bn". With "Pays" the sentence of the city names who pays the most: "Anthropic pays the most. The largest part of it goes to Broadcom."
- **Still lines.** No cube travels. The lines of a pointed or opened tower, or of an opened layer or country, stand still: thicker for more dollars, with an arrow on the receiver's roof and the dollars written near it, left out where they would cover a name. Explore rests with a tower opened too.
- **Explore starts on the world.** It begins with the city as chapter 1 shows it; after 0.9 seconds the camera pulls back and the towers fly to their head offices on the world map. With reduced motion it opens on the world map at once. "City" stays a button: the city sorts the companies by layer, not by place, so it is no level of the map's zoom.
- **Zoom and move.** On the world map and on the map of the United States the wheel and two fingers zoom towards the point under them, and "+" and "−" towards the middle, from 1 to 6 times. A drag moves the map with the pointer; in the city it still turns it. Each view button sets the zoom and the move back. Zoomed in, a tower grows by the root of the zoom only, so it stays slender, and more names show. The sentence of a map stands on white, so that zoomed land does not run under it, and the hint below says "Drag to move, zoom with + and −".
- **The intro explains.** The 4,129 filings lie in one row for each of the 12 filing days from 1 Dec to 16 Dec, the oldest at the back; "1 Dec" stands beside the first row, "16 Dec: 335 filings" beside the last, which is framed. The filings that the model marked turn dark in the row of their day, and the 18 deals read from filings rise there. Under the question and its sentence three lines come one after the other with the picture: what a filing is, that 94 of them report a deal and a language model marks them, and when a deal counts (final, both sides, dollars: 18 from these filings, 52 more from two public lists), with the six layers and their colours. The picture stands right of the words on a wide window and below them on a phone. The data hold the filings read and marked on each filing day (`proof.days`), and `page.check` counts them again (line "019-9").
- **Daily.** The top says "Updated every filing day: 17 Dec, 18:31 UTC, 335 filings read, 12 new" from 1760 pixels, and from 1890 on a day with nothing new, whose line is longer; below that "Updated 17 Dec, 12 new". From 1440 to 1495 pixels the steps have a pixel less padding, so that "Updated" keeps its place there.

### How it was checked

- `page.check`'s rules on the copy of the tables after the run of 2026-12-17, 18:31 UTC: 63 lines, none failed.
- The tests and the linter pass, but for the one test that fails only on Windows. New tests in Node: a tower of Explore's city against the same tower of chapter 1 (height, width and colour, at 1440 and 390 pixels), the largest payer with "Pays", the lines of an opened company with their arrows and dollars, the same at two times, the camera of a zoomed and moved map, the rows of the intro by day and its two days written, Explore beginning in the city and ending on the world map, resting with a company opened, the buttons, the wheel and two fingers within 1 and 6, the wheel towards the pointer, a drag that moves the map with the pointer and opens nothing, the view buttons that set the zoom back, a drag that turns the city, and "Pays", with and without reduced motion.
- In Chromium the page at 1440 by 900 and 390 by 844, the intro also at 1280 by 720, 1024 by 768 and 1920 by 1080, and Explore with reduced motion: no error and no request to another address. The header measured at 113 widths from 1024 to 1920 pixels, on a usual day and on a day with nothing new: at least 13 pixels between the last run and the steps, at least 10 between it and "Legal".
- No dollars for the model, no request to the SEC.

### Screenshots

![The intro](design/020-01-intro.jpg)

![Explore begins in the city, as chapter 1 shows it](design/020-02-explore-city.jpg)

![Explore ends on the world map](design/020-03-explore-world.jpg)

![The world map zoomed in](design/020-04-world-zoomed.jpg)

![The world map, Anthropic opened](design/020-05-world-open.jpg)

![The city, OpenAI opened](design/020-06-city-open.jpg)

![The city with "Pays"](design/020-07-city-pays.jpg)

On a phone:

![The intro on a phone](design/020-phone-01-intro.jpg)

![Explore's world map on a phone](design/020-phone-02-explore-world.jpg)

![The city on a phone, OpenAI opened](design/020-phone-03-city-open.jpg)

### Open

- Two fingers were tested in the stand-in of the tests, not on a phone. Safari and Firefox are not checked.
- On a phone the map of Explore fills a small part of its canvas; zoom helps, but the canvas itself is as package 018 left it. The buttons "+" and "−" stand above the map there, beside the switch.
- The questions that packages 018 and 019 left open stay open (below).

## The intro, the proof and the review of package 019

On 2026-12-17 Q asked for an assessment of the whole project. Seven reviewers, each from another field, looked at the published page, the code and the data, and Claude checked the weightiest of their findings again. Q then approved package 019 ([`specs/019-intro-and-proof.md`](../specs/019-intro-and-proof.md)): the numbers follow stricter rules, Explore is calm, the towers are plain, and the page says at its start what the project is and at its end how the numbers were made.

### What changed

- **The total counts investments and orders only.** The big number of chapter 1, the deals before it, what each company receives and pays, the links and towers of Explore and the shares of the sources leave out what is not ranked. It fell from $2.29 trillion in 83 deals to $1.61 trillion in 70 deals. Explore no longer counts Nvidia's guarantee as money that OpenAI receives.
- **A backlog is not a deal.** A row of the ledger whose `value_basis` is `total_backlog`, `order_intake` or `program_envelope` adds up all the orders a company has. It stands under "not ranked" as "a backlog". SB Energy's $439 bn is one, so Oracle now leads the orders.
- **Corrections of stored fields.** `page/corrections.csv` names a filing, a field, the value the pages show and why; `page/corrections.py` applies it wherever the pages and their checks read the table `fields`, which stays as the model wrote it. The first one: the $42 bn of Oracle's filing 0001193125-26-495937 were "signed with Google, Meta and several other customers", so who pays is "not stated". By the rule that a deal counts when it names who pays whom, it counts in no sum, Oracle's included. The second one, asked for by Q on 2026-12-31: in XMax's filing 0001493152-26-057042 the $8.02 million for kt cloud are a "direct cash security deposit" in place of a standby letter of credit, and the model recorded "debt", because the rule for the kinds puts a guarantee there. It is security, neither a loan nor an order, so its kind is "backstop guarantee", as the lists call it, and it counts in no sum.
- **The last run** at the top names the filings read and the new deals of all runs of its day, so a second run without news no longer says "nothing new" on a day with 12 new deals. It reads "Last run" and leads to chapter 7.
- **Two quick clicks on "Next"** no longer leave towers far too low: a tower that was still fading out fades in again.
- **The towers** have one plain facade for every layer: walls in a deeper tone of their own colour, a band of glass along each storey and a plain roof. The signs on the roofs, the windows lit at random and the tiles at random on the ground are gone. Where a storey is lower than 9 pixels, a line marks every $100 bn.
- **Explore** draws no line at rest, and its loop stops. Pointing at a tower or opening it, or a layer or a country, draws its lines, at most eight, with one cube each, and no arc rises into the sentence. What a company pays is a pale body with a fine edge.
- **The intro** comes before chapter 1: the question, two sentences on why the project is there, and an animation of four seconds. The 4,129 filings that the model read lie as tiles on the ground, the 94 it marked turn dark, and the 70 deals that count rise as flat tiles, those read from filings and those of the two lists. A tile is a deal, not its dollars. "Start" leads to chapter 1, and the name at the top back to the intro.
- **Chapter 7, "How do we know?",** shows a tower for each source: $1,326 bn from the ledger, $277 bn from the tracker, $7.9 bn from the filings read here. Below it: how the filings are read and their quotes checked, how often a person agreed with the model (4 of 19 at first, 17 of 19 after a second look), how many deals of the lists agreed with their filing (11 of 15), the last run, the two lists with their licence, and links to the method, the code and all deals. The window "Sources" is gone; its words stand here. On a phone the chapter shows its words without the towers.
- **Smaller things.** An opened tower says how many years a deal runs where the ledger states it ("$300 bn over 5 years"). The page has a description, a preview picture without numbers (`page/site/preview.png`) and an icon (`page/site/icon.svg`); `page.check` allows the one icon. The name at the top of the report leads to the start page. Below 1440 pixels the steps other than the current one show only their number.

### How it was checked

- `page.check`'s rules on the copy of the tables after the run of 2026-12-17, 18:31 UTC: 63 lines, none failed. The new line "019-9" counts the filings read and marked again from the tables, and the two measurements from the numbers files of packages 007 and 010.
- The tests and the linter pass, but for the one test that fails only on Windows. New tests: a backlog of the ledger, two runs of one day, a correction, the term of a deal, and in Node two clicks 150, 250 and 350 ms apart, Explore at rest without lines, the intro and chapter 7. Each new test in Node was tried against a copy of the script with its fix taken out, and failed.
- In Chromium the whole page at 1440 by 900, 1200 by 800, 390 by 844, and 1440 by 900 with reduced motion: no error, no request to another address, and no control that covers another, the header measured at 18 widths from 1024 to 1920 pixels.

### Screenshots

![The intro](design/019-01-intro.jpg)

![Chapter 1](design/019-02-how-big.jpg)

![Chapter 2, Oracle opened](design/019-03-orders-open.jpg)

![Chapter 7](design/019-04-how-do-we-know.jpg)

![Explore at rest](design/019-05-explore.jpg)

![Explore, Anthropic opened](design/019-06-explore-open.jpg)

On a phone:

![The intro on a phone](design/019-phone-01-intro.jpg)

![Chapter 7 on a phone](design/019-phone-04-how-do-we-know.jpg)

### Open

- The report "All deals", removed in package 024, kept its own rules: it still adds backlogs, guarantees, takeovers and leases into its sums. It sees the corrections, which it reads through the same fields.
- Of the $1.61 trillion, $7.9 bn come from the filings that this project read; the largest deals of its filings are a lease, takeovers and Oracle's sum of several customers, none of which counts.
- The questions of package 018 that change the picture stay open (below, "The story page of package 018", "Open").
- Safari and Firefox are not checked.

## The story page of package 018

Package 019 changed what the total counts, the towers, Explore and the top of the page, and added an intro and chapter 7 (above). Since package 018 the start page tells in six chapters and a free part who pays for the AI boom: 1 How big?, 2 Who gets it? (investments and orders), 3 Who is new?, 4 Who pays?, 5 Who funds them?, 6 Who depends on them?, and Explore. Every company is a tower of coloured blocks in an isometric city, one storey is 20 billion dollars, and the same towers walk from the city into each ranking. Q approved its look, motion, sentences and order on 2026-12-16 as a prototype made in a chat outside this repository, and asked that its code be taken over, not rebuilt. How it looks and moves: [`DESIGN.md`](../DESIGN.md). The spec, because it changes the policy, brings a font file into the site and adds a rule that stops a run: [`specs/018-story.md`](../specs/018-story.md). The report of 2026-12-14 is the page "All deals", `page/site/report.html`, unchanged; Explore links to it.

### The parts

| File | What it does |
|---|---|
| `page/story_data.py` | Builds the data of the page from the tables: the deals that count in the sums (`page/common.py`), their groups, the rankings, the newcomers, the rounds of chapter 5, the orders of chapter 6, the numbers inside the sentences, the companies with their seats, the layers and countries, and the land of the map in Explore |
| `page/story.py` | Writes the page: its markup, its style with the font, its policy, and the data as one block of JSON |
| `page/site/story.js` | Draws the page on one canvas and writes the words around it, in the browser |
| `page/check_story.py` | Counts every number of the data again from the tables, with code of its own; `python -m page.check` prints its lines as "018-8" |
| `page/site/fonts/` | Inter, the Latin letters of version 21 of Google Fonts, with its licence (SIL Open Font License 1.1) |
| `page/geo/countries.json` | The countries of Natural Earth at 1:110 million, as `countries-110m.json` of world-atlas 2.0.2, with its licence: the land of the map in Explore |
| `tests/story/` | The tests of the drawing and the script in Node, on data that do not change |

### The rules of the groups

A deal counts when it is final, names who pays whom, and states dollars. Each stands in one group:

- **Investments**: equity, compute equity, debt, project finance, JV. Cash for the company.
- **Orders**: cloud services, capacity, capacity lease, chip purchase, hardware, other.
- **Not ranked**: a guarantee (it brings no cash), a takeover or purchase (it pays the old owners), one exception by its id (Apollo buys equipment and leases it to SpaceX: no order to SpaceX and no cash for it), and since spec 018 a deal whose kind was not confirmed in its filing.

A kind that has no group stops the build (`UnknownKind`). The daily run then ends as "broke off": it keeps the last good page, shows as failed on GitHub, and the schedule rests until a run is started by hand. The kind "build contract" has no group yet; two deals of a list have it, neither is final.

- **New** means first seen here: the first deal of the company, in any role, lies in the last six calendar months; it is a cloud or data centre company; it got $1 bn or more from investments and orders. It does not mean young.
- **The payer of a deal** is the first name its source gives. So there is no ranking of investors, and every round shows all its names.
- **Chapter 5**: the two largest payers of orders, and up to three companies each that a round of theirs names and that get orders of $1 bn or more from them. A company stands once, beside the one that orders more from it, and neither of the two is shown as a backer of the other.
- **Chapter 6** subtracts the orders of one or both of the two, nothing else. It is no forecast.

### What changed on the way in

The drawing, the motion, the sentences and the rules are the prototype's. What changed, as spec 018 says:

- The data come from the store and are written by every run of the daily run; the prototype read them out of the finished page.
- The rankings, the sums and the numbers inside the sentences come with the data, so that `page.check` can count them again; the script only draws and words them.
- Chapter 5 could freeze the browser when it was reached from chapter 2, 4 or 6: the time stamp of a frame could lie before the click, the camera's progress became negative, and so did the scale, and the loop that draws the storeys of a tower never ended. The progress is now never below 0. On a first visit with reduced motion, the names of the layers on the ground could stay in the font of the device: the ground is drawn again once the font is there.
- "Legal" beside "Sources" opens the links to the legal notice and the privacy notice and the line "Nothing here is investment advice." On narrow windows the word "Checked" before the time of the last run is left out, so that the top fits: below 700 pixels, and between 1181 and 1340 and between 1600 and 1699 pixels, where the prototype's top already touched the steps on some days.
- Explore's card ends with the link "All deals", to the report until package 024.
- A company that receives or pays less than half a million dollars no longer reads "receives $0" or "none": it reads "less than $1 m", and its partner pays "for all of it" or "the largest part". The prototype stopped with an error at these companies.
- Days that the prototype did not know: no newcomer, a company without a floor in a ranking (in grey, without a place in the city, and "not placed on a layer yet" where its layer would stand), a deal without a confirmed kind, a round that names more payers than the sentence ("and others"), fewer than nine towers. None of them stops the page.
- The script makes every element with `createElement` and `textContent`, and sets positions through `element.style`; the page has no `style` attribute, and its policy allows only its own script, its own style block and its own font. Its buttons belong to no form: `page.check` allows a button only on a page with a script and without any of the attributes that send a form.
- The script was rewritten for a reader, as a step of its own: names in words with one meaning each, one statement per line, short functions with names, and comments that say why, also where the order of two lines matters. It grew from 476 to 3,778 lines, most of them comments. What it draws, writes and does stayed the same ("How it was checked").

### How it was checked

- For the tables of 2026-12-16, 18:04 UTC, all fifteen keys of the data equal the prototype's `data.json`, and the rankings, sums and numbers of the sentences equal what the prototype's script computes.
- In Chromium, the same visit of 52 actions and 83 pictures, with the same artificial clock, on the prototype (with the one correction) and on the page: at 1440 by 900, 1200 by 800 and 390 by 844, and at 1440 by 900 with reduced motion, every picture of the canvas is the same pixel for pixel, at rest and on the way between the chapters. The visible text differs only at the top ("Legal", the word "Checked") and in the card of Explore ("All deals"). One run at 1200 by 800 showed a few hundred pixels of the edges of letters that three repeats did not show. No error, no violation of the policy, no request to another address.
- The script as it is now against the script as it was first committed in this package, before it was rewritten: on the same visit of 83 pictures at the four sizes, every picture and every text of the page are the same. On twelve walks through the page of 2,251 and 2,594 steps, at 1440 by 900 and 390 by 844, the canvas, the text of the page, the focus and the state of the script are the same at every step.
- The tests in `tests/story/` draw every chapter at four sizes on a stand-in for the canvas and walk through the page, on data that do not change. 57 small breaks of the script, made on purpose, each make a test fail with a message that names what broke. Both tests take about 35 seconds.
- `page/check_story.py` counts every key of the data again; its tests change single values, one at a time, and see the right line fail.
- `tests/test_story_data.py`, `tests/test_check_story.py`, `tests/test_story.py`, `tests/test_daily.py` and the tests in `tests/story/`.
- After the merge, the run of the daily run that Q started by hand on 2026-12-17 at 15:00 UTC ended as "nothing new", and the published start page was the story page: in Chromium its blocks fell and its counter counted up, with no error in the console (spec 018, criterion 10).

### Screenshots

The prototype on the left, the page on the right:

![Chapter 1](design/018-01-how-big.jpg)

![Chapter 2, a tower opened](design/018-02b-investments-open.jpg)

![Chapter 4](design/018-04-pays.jpg)

![Chapter 5](design/018-05-funds.jpg)

![Chapter 6, without OpenAI](design/018-06b-without-openai.jpg)

![Explore, the city](design/018-07-explore-city.jpg)

![Explore, the world](design/018-07b-explore-world.jpg)

![The window "Legal"](design/018-09-legal.jpg)

On a phone:

![Chapter 1 on a phone](design/018-phone-01-how-big.jpg)

![Chapter 5 on a phone](design/018-phone-05-funds.jpg)

### Open

- Safari and Firefox are not checked.
- Things the prototype does too, which change the picture if they are corrected, so Q decides each:
  - A sentence in Explore, and the line of a co-buyer in chapter 6, ends in two full stops after a name such as "Inc.". With other data, a sentence of chapters 2, 3 and 5 can too.
  - Chapter 1 says "1 final deals add up to" if there is only one deal.
  - The card of Explore has a line for dollars that are agreed but not final ("Another $100 bn is agreed but not final, so it is not in the tower."), and it never shows: the script uses the same key for those dollars and for how far a tower stands apart, and sets it to 0.
  - From chapter 4 to chapter 5 the words show at once while the blocks fly; from other chapters they fade in after the towers.
- The kind "build contract" has no group. A final deal of that kind would stop the daily run until it gets one.
- The word "Checked" is left out at more widths than on phones (above, "What changed on the way in"), also at 1200 pixels.
- Two small breaks that a visitor would see pass the tests in `tests/story/`: the towers that give way to an opened tower drawn in another colour than grey, and the sentence of a ranking moved over the tall towers. Some checks rest on the fixed data of the tests (the seats in the city, the sentence of the city, how far a drag turns Explore); they must be chosen again when those data change.

## The detailed map of package 016

Removed with the report in package 024 (below, "The report of 2026-12-14").

On 2026-12-15 Q asked for a more detailed map without Mapbox, on the first page of the report. The page "Map" now comes first and opens with the page; "Money" is the second. MapLibre GL JS draws OpenStreetMap from a map file that the site serves itself, in the colours of look B, with borders, states, large roads and the names of places, and each company with a seat as one circle at it, larger for more dollars received. Lines appear only for a selection, as before. Without WebGL the flat map of dots below stays. What was built, measured and checked, and the licences: [`docs/map.md`](map.md). The package has a spec, [`specs/016-detailed-map.md`](../specs/016-detailed-map.md), because it brings a library into the page and changes its policy and its privacy notice.

The map, New York close up, and Oracle selected:

![The map](design/016-map.jpg)

![New York close up](design/016-new-york.jpg)

![The map with Oracle selected](design/016-oracle.jpg)

On a phone, and without WebGL:

![The map on a phone](design/016-phone.jpg)

![The map without WebGL](design/016-without-webgl.jpg)

## The report of 2026-12-14

The report and its detailed map were removed in package 024: the published start page did not link to them, and their files took 49 of the 70 MB of the repository. They are in the Git history, last at commit `37adb5b`. At the old address, `report.html`, stands a small page with links to the start page and to "All filings". The parts below describe the report as it was; "Rules that stay" still holds.

On 2026-12-14 Q set spec 015 aside for the design of the page: "Ignoriere die Spec komplett. Beachtet ihr nicht. Es sei denn, es geht um irgendwelche sicherheitskritischen Sachen." He had seen two previews outside the repository, a globe and a first dashboard, and asked for a report like one of Power BI: pages instead of one long page, a flat map instead of a globe, clear words for "filing", "list" and "deal", and an answer to the question which company receives the most money in all. The report is built by `page/dashboard.py`, with its script `page/site/dashboard.js`, written by hand. On the same evening Q decided that it becomes the start page, `page/site/index.html`, and that the explorer of spec 015 goes. The page of all filings, the start page until then, is `page/site/filings.html`, unchanged; the header of every page links to its sections. The details of each floor, company and deal, which the explorer had shown in its panel, are `page/details.py`, and the report opens them in a drawer.

### Rules that stay

These hold for every design, with or without a spec. They come from `CLAUDE.md` or protect privacy and security:

- The page loads nothing from another server and sends nothing. Its Content Security Policy allows only the scripts of the site and its own style block. The story page also loads its font from the site (since package 018), and connects to nothing. The published start page holds its scripts and its font inside, each script named by its checksum (since package 024); `tests/test_portfolio.py` checks that. `page/vendor.csv` pins the font and its licence by their checksums. `python -m page.check` checks the policies, the scripts the pages run, the checksums and the words of their own scripts.
- No name or contact detail of a person, no secret, no full text of a filing.
- Every deal links to its source: a filing at the SEC, or the list it was copied from.
- Every number can be recomputed from the files in `data/`, and a test does it.
- No commit to `main`, and no pull request until Q says so.

### What was built

Five pages, with their tabs at the bottom, and one row of filters on top that holds on every page. On a screen of 1440 by 900 pixels each page fits the window, and only a list scrolls in its card. On a phone the pages flow down and the tabs stay at the bottom of the screen. A click on any bar, band, cell, city or company filters the whole report, and every filter shows as a tag that can be removed.

1. **Money**: three figures with one sentence each (the deals, the dollars of final deals, the companies), the companies that receive the most dollars or, switched, that pay the most, and a flow from the largest payers to the largest receivers.
2. **Map**: a flat map of the world in the Equal Earth projection, drawn as dots from the land of Natural Earth (`page/geo/land.json`), with the companies at their head offices. It moves and zooms with the mouse, two fingers or buttons, and has four views. Close points become one marker with a count; close up, each place names its companies. Beside it the cities, and for a selected city its companies, each with its floor, its deals and its dollars. Lines from who pays to who receives appear only for a selection, wider for more dollars, in amber for a filing and in cream for a list.
3. **Stack**: who pays whom from floor to floor, as a count of deals or as dollars, and the seven floors with their companies.
4. **Deals**: the deals by month, by kind and by status, and the table. A name opens the deal with its quotes and its link to the filing or to the list.
5. **About the data**: what a deal, an SEC filing, a public list, a final deal and the sums are; the way from 3,038 filings read to 52 deals; and what the numbers are not.

The sums of money count a deal only when it is final (binding, definitive, confirmed, or a change to an earlier agreement), names who pays whom, and states dollars. An amount "up to" counts in full and is marked. A deal that is not final stands as a pale end of its bar and is not added. A row of a list that names no payer, such as "Various compute providers and Anthropic" with 900.9 billion dollars, holds single deals that stand beside it, so it is not added either. With the data of the run of 2026-12-13, 13:40 UTC, 73 of the 128 deals count, together 2.2 trillion dollars. SB Energy receives the most (440 billion), then Oracle (365 billion, and 500 billion more in a framework that is not final) and OpenAI (227 billion). Most of these dollars come from the two public lists.

The four kinds of deal have their own colours, which passed the checks of colour blindness and contrast on the dark cards: blue for computing, data centres and power, aqua for shares and loans, violet for chips and equipment, magenta for anything else. Amber stays the colour of a filing, grey the colour of a list.

The page is 666 KB, 109 KB compressed; the script 50 KB, 15 KB compressed.

### How it was checked

- `tests/test_dashboard.py` counts the sums again from the data block of the page and from the facts of the build, checks that every deal of the tables is in the data once, with the amount of its list, that every deal, company and floor has its detail and every deal a link to its source, that every point lies on the map, that the page holds no `style` attribute and no button of its own, and that the check refuses a second block of data.
- `python -m page.check` checks for the start page that the browser runs and fetches nothing but its script (criterion 7), the policy and the words of the script (015-7), that every link to a part of a page finds it, and that the detail of each company names its seat and where it comes from, or says that it is not on the map (015-13).
- In Chromium, at 1440 by 900 and at 390 pixels: no page scrolls on the large screen, none scrolls sideways on the phone, no error, and no request to another address. Clicked through: Oracle in the ranking, its lines on the map, New York in the cities, the zoom, the floors as dollars, a deal and a company in the drawer, and "Show only its deals".

### Screenshots

The page "Money":

![The page Money](design/report-money.jpg)

The map, and the map with Oracle selected:

![The map](design/report-map.jpg)

![The map with Oracle selected](design/report-map-oracle.jpg)

The page "Deals":

![The page Deals](design/report-deals.jpg)

On a phone:

![The page Money on a phone](design/report-phone.jpg)

### Open

- Decided by Q on 2026-12-14: the report is the start page, and the explorer is removed. The privacy notice now says that the start page runs one script of the site.
- Q's view of the report as start page, on 2026-12-14: it shows too much at once, its charts are not good enough, and the first page, three figures and two charts, is dull next to the map of the earlier previews. The next package reworks how the report presents the data.
- The other pages (All filings, Method, Earlier deals) get the same header and look in a package of their own.
- A detailed map, for example MapLibre with tiles served from this site, is the package after that. Places where the money lands, such as data centres, are not in the data yet.
- Not checked: Safari and Firefox.

## Map and design: results of package 013


State on 2026-12-13. Spec: `specs/013-map-and-design.md`, approved by Q on 2026-12-13.

### What was built

The page now looks like Q's mock-up "KI-Geldflüsse: Ergebnisseite (Entwurf)" of 2026-12-05. It shows a map of the money flows above the table of deals. From top to bottom:

1. A header with the name, the links Map, Deals, Largest and Method, and the time of the last run.
2. The question "Who pays whom in the AI boom?" and one sentence on what the page is.
3. Four tiles: the deals in filings since 2026-12-01, the dollars they state, the filings read, and the companies with one name on this site.
4. The map "Who pays whom", and beside it the column "Newest deals".
5. "Largest deals in filings", as bars.
6. The table of deals and their filings, with every label, quote and link, as before.
7. "How an entry gets here", four steps with the numbers of the page. Under it come the counts per filing day and the measurements, each in a card of its own, as before.
8. The footer with the rule, the numbers, the code, the legal notice and the privacy notice.

The page "Earlier deals", the privacy notice and the legal notice have the same header, colours and cards. Each row of "Earlier deals" has an id, so an arrow of the map can lead to it.

The programs:

| File | What it does |
|---|---|
| `page/map.py` | Reads the facts of every deal and draws the map as an SVG in the page |
| `page/overview.py` | Writes the question, the tiles, the newest and largest deals and the steps |
| `page/frame.py` | The colours, cards and header of all pages |
| `page/check_design.py` | Counts the tiles, arrows, newest and largest deals again from the files |
| `tests/test_design.py` | 19 tests of the rule of the map, the sections and the check |

### What was taken from the mock-up

| Part | As in the mock-up |
|---|---|
| Colours | The background #F4F5F7, the text #14171F, white cards with the border #D5D9E0 and corners of 12 px, the muted text #5B6270, links in #1D4ED8 |
| Kinds of deal | Blue #1D4ED8, orange #B4480E and slate #475569. Grey #9AA1AD for "anything else", as the spec decided |
| Pills | Green for a final status, amber for one that is not, grey for the time of the run |
| Layout | Up to 1,360 px wide, 32 px at the sides, 24 px between the cards |
| Header | Name, links to the sections, "Updated …" in a pill |
| Question | "Who pays whom in the AI boom?" at 46 px, a sentence at 18 px below |
| Tiles | Four, a number at 38 px, what it counts, and a small line on where it comes from |
| Map and newest deals | Side by side, the map wider. Boxes 40 px high with round corners, amounts in the colour of their kind, a legend below |
| Largest deals | A name, then a bar 18 px high: filled for a final deal, outlined for one that is not |
| Steps | Four steps of "How an entry gets here" |

### What was left out, and why

Decided in the spec, under "What is left out of the mock-up":

- The sentence "One loop on this map: Nvidia invests in OpenAI, OpenAI buys computing from Oracle, Oracle buys chips from Nvidia." The page does not judge the deals.
- The two fonts from Google. The browser would fetch them from Google and send each visitor's address there. The page uses the fonts of the visitor's device.
- The line "Where sources disagree, both figures are shown" and the statuses "Reported" and "Sources disagree". The page reads filings, not news.
- "A sample is checked by hand each month". It is not true. The page says what was checked, and when.
- The draft notice at the top.
- The tiles of the mock-up, which came from trackers. The tiles count filings.

`python -m page.check` looks for each of the left-out sentences on the page (line "013-1").

### How the map is drawn

The rule is the spec's: the 12 companies with the most stated dollars, counted over the deals in filings and the earlier deals together, and every deal between two of them. Within that rule Claude made these choices:

| Choice | Why |
|---|---|
| The facts of a deal in filings are those of its newest filing that has stored fields | A later filing usually knows more, for example the amount once it is priced |
| A field the page does not show (spec 009) counts as not given | The map shows nothing the table hides |
| In an earlier deal the buyer pays the provider. Without a named buyer, the first financier pays the provider, or the buyer if there is no provider. Each side is the first company its value names | The lists name a buyer, a provider and financiers, not who pays |
| Several deals of the same payer and receiver make one arrow. It takes the colour, the line and the link of its largest deal, and its title gives the number of deals and their sum | One link can lead to one row only |
| Two arrows between the same two companies in opposite directions stand side by side | Otherwise one hides the other |
| The width of an arrow grows with the square root of its dollars, from 1.5 to 6 px | With a linear width, $800 billion would hide everything else |
| An arrow whose deals all come from the lists is drawn at 70 % strength | The spec asks for "lighter". Below 70 % slate and grey look the same |
| An amount stands in the middle of its arrow, or a little to the side, so that no two amounts and no amount and name overlap. On a short arrow it stands beside the line | Readable without a script |
| Companies with equal dollars are ordered by their key | The map does not change by chance |
| "Newest deals" orders the deals by the day of their first filing | A deal that is filed again is not new |
| The tiles say "since 2026-12-01", not "December" | They stay true in January |
| On a phone the map keeps at least 640 px and can be swiped sideways, with a line that says so | Shrunk to 390 px the names would be about 5 px high |

The map today: 20 deals in 13 arrows between OpenAI, Oracle, Anthropic, SB Energy, Nvidia, SpaceX, Amazon, Broadcom, Alphabet, SoftBank, Microsoft and CoreWeave, in the order of their dollars, clockwise from the top. SpaceX stands sixth because its deal with Apollo Global Management in a filing (up to $51.3B) counts too. All 20 arrows come from the public lists. Of the 52 deals in filings, 31 have two named companies and a payer, and none of them is between two of the 12. The line under the map says so, and only that: after the review of 2026-12-13, Q had it no longer say that the deals in filings are between smaller companies, because SpaceX is one of the 12. The largest arrow is OpenAI to Oracle, $800 billion in 2 deals, dashed because its largest deal, the Stargate framework, is not binding.

### How it was checked

| Criterion | Check | Result |
|---|---|---|
| 1 | The sections in the order of the mock-up, its colours, and the left-out parts absent | The screenshots below. Line "013-1" of `page.check`: ok |
| 2 | Every number recomputed from the files | Lines "013-2" of `page.check`: the tiles (52 deals, $67B, 3,038 filings, 162 companies), the 7 newest, the 8 largest, the four steps: ok |
| 3 | Every arrow links to its deal under the rule | Line "013-3 the map": 12 companies, 13 arrows for 20 deals, each with its link, amount, colour, line and strength: ok. Line "013-3 every link to a part of a page finds it": 40 links: ok |
| 4 | Nothing run or fetched | Line "7" for each of the three pages: ok. The check now allows a picture drawn in the page, but not the parts of SVG that fetch or move by themselves (`image`, `use`, `foreignObject`, `feImage`, `animate`, `animateMotion`, `animateTransform`, `set`, an `href` outside a link, an address in `url(…)` in any attribute) |
| 5 | The table keeps everything | The lines "2", "3", "012-6", "007-8" and "009-8" of `page.check`: ok |
| 6 | Nothing cut off on a phone | A browser at 390 and 1,360 px: no element is wider than the screen, except the map, which scrolls on its own |
| 7 | The committed page is what the build writes, and no person is named | `pytest`: 707 passed. Line "9" of `page.check`: ok |
| 8 | No dollars, no requests | The package asked no model and sent no request. `page.check` and `daily.check` end no line in "FAILED" |

The tests also change the committed page on purpose, an arrow's colour, an arrow's line, a bar, a tile, and see the check fail.

### Screenshots

On a computer, 1,360 px wide:

![The top of the page on a computer](design/computer.jpg)

On a phone, 390 px wide:

![The top of the page on a phone](design/phone.jpg)

The table of deals on a phone:

![The table on a phone](design/phone-table.jpg)

### Open

- Q looks at the page in the browser after the merge, on his computer and his phone (criterion 6).
- The map shows only deals from the lists so far. Once a deal in a filing is between two of the 12, its arrow is drawn at full strength.
