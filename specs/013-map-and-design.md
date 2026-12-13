# 013 Map and design

Status: done, criterion 6 not checked: Q's look at the published page on his computer and his phone

## Goal

The page looks like Q's mock-up "KI-Geldflüsse: Ergebnisseite (Entwurf)" of 2026-12-05 and shows a map of money flows: the companies are its points, the deals its arrows from the one who pays to the one who receives. Every number and every arrow can be recomputed from files in this repository.

## Context

Until now the page is plain, as Q decided in spec 005. Package 012 gave every company one key and put the filings into deals, which is what a map needs.

What Claude found in the mock-up and the data (no request):

| Finding | From |
|---|---|
| The mock-up has, from top to bottom: a header with name, links to the sections and the time of the update; the question "Who pays whom in the AI boom?" with one sentence below; four tiles with a number each; the map; a column "Newest deals"; bars "Largest deals"; four steps "How an entry gets here"; a footer with the sources | The mock-up, a design artifact of Q's |
| The mock-up loads two fonts from Google. The page now fetches nothing by itself (spec 005, criterion 7), and a font from Google would send each visitor's address to Google | The mock-up, `page/check.py` |
| The mock-up says "One loop on this map: Nvidia invests in OpenAI, OpenAI buys computing from Oracle, Oracle buys chips from Nvidia". The data rules say the page "does not judge whether the AI boom is a money circle" | The mock-up, `CLAUDE.md` |
| An arrow needs two named companies and who pays. Of the 52 deals in December filings, 31 have both. With the 78 earlier deals, 92 deals have both, between about 109 companies (two deals the list marks "superseded" not counted) | `deals/data/`, `fields/data/`, `earlier/data/deals.csv` |
| 109 points do not fit a readable map. The 12 companies with the most stated dollars (OpenAI, Oracle, Anthropic, SB Energy, Nvidia, SpaceX, Amazon, Broadcom, Alphabet, SoftBank, Microsoft, CoreWeave) have 20 deals among them, 13 arrows when the deals of the same two companies in the same direction share one | the same files |
| None of the 31 deals of December is between two of those 12. The deals in the filings so far are between smaller companies. A map of the 12 largest would show only deals from the public lists | the same files |
| The kinds of deal differ: the fields have capacity, hardware, equity, debt, purchase, other. The lists have cloud services, capacity lease, chip purchase, compute equity, and others | `docs/fields.md`, `earlier/data/deals.csv` |

## In scope

1. **The look.** Colours, cards, spacing and order of the sections as in the mock-up, on the main page and on the page "Earlier deals". The name is "AI Money Wire". Fonts the visitor's device already has. The page works on a phone.
2. **The header and the top.** The links to the sections, the time of the last run, the question "Who pays whom in the AI boom?" and one sentence on what the page is.
3. **Four tiles**, each with a number from the files: the deals in December filings, the stated dollars of those deals, the filings read, the companies with a key.
4. **The map.** An image drawn when the page is built, with no script. Its points and arrows follow the rule in "Decisions needed". Each arrow shows its amount, its colour says the kind of deal, a dashed line a deal that is not final. Each arrow links to its deal: a deal of December to its row on the page, an earlier deal to its row on the page "Earlier deals". Hovering shows the companies, the amount and the date.
5. **"Newest deals"**: the seven newest deals of December, each with day, kind, status, amount and a link to its row.
6. **"Largest deals"**: the eight deals of December with the most stated dollars, as bars. A filled bar for a final deal, an outlined bar for one that is not.
7. **The table of deals** stays, with every filing, label, quote and link, in the new look.
8. **"How an entry gets here"**: the four steps as the project does them, with the numbers the page shows now (the accuracy, the person's labels).
9. **A results document** `docs/design.md`: what was taken from the mock-up, what was left out and why, and screenshots of the page on a computer and a phone.

## Out of scope

- Any change to the data, the labels, the fields, the deals or the rule
- A script on the page, a map one can drag or zoom, a search or a filter
- Fonts, images or anything else fetched from another server
- The sentence about a loop, and any other judgment of the deals
- New sources such as press releases or trackers, which the mock-up names
- The accuracy of the labels, which Q decided to check after some weeks of running

## Acceptance criteria

1. The page has the sections of the mock-up in its order, except those left out under "Decisions needed", and uses its colours.
2. Every number of the tiles, the map, "Newest deals" and "Largest deals" can be recomputed from the files. `python -m page.check` recomputes each one.
3. Every arrow of the map links to its deal, and every deal it stands for is one of the rule in "Decisions needed". No arrow stands for a deal without two named companies or without a payer.
4. The browser runs nothing and fetches nothing by itself, on both pages: no script, no font, no image from elsewhere.
5. The table keeps every filing with its label, quote and link (spec 012, criterion 6). Nothing that the page shows now is lost, except what "Decisions needed" leaves out.
6. On a screen 390 pixels wide, nothing is cut off and no text overlaps. Claude takes screenshots at 1360 and at 390 pixels and puts them into `docs/design.md`. Q looks at the page in the browser after the merge.
7. A test fails while the committed page differs from what the build writes. The page has no name and no contact detail of a person, except the legal notice as before.
8. The package costs no dollars for the model and sends no request to the SEC. `python -m page.check` and `python -m daily.check` end no line in "FAILED".

## How to check

Claude runs these and shows the output. Q looks at the page in the browser after the merge, on his computer and his phone.

| Criterion | Command | What should appear |
|---|---|---|
| 1 to 5, 7 | `.venv/bin/python -m page.check` and `.venv/bin/pytest` | Every line "ok", all tests pass |
| 6 | The screenshots in `docs/design.md` | The page on a computer and a phone |
| 8 | `.venv/bin/python -m daily.check` | No line ends in "FAILED" |

## Decisions needed

Each decision holds the recommended choice already. One "yes" approves them all.

No new dependency, service or tool. The screenshots use the browser that is in the cloud environment already.

### Which deals the map shows

**Recommended:** the 12 companies with the most stated dollars across the deals of December and the earlier deals, and every deal between two of them. Several deals of the same two companies in the same direction make one arrow, with the sum and the number of deals. A line under the map says that the deals of December are between smaller companies so far, and that the table lists them all. Today the map shows 20 deals in 13 arrows, all from the public lists, drawn lighter than a deal from a filing.

**Alternative:** only the 31 deals of December with two named companies. Every arrow then comes from a filing, but the map is mostly separate pairs of small companies, with none of the large ones.

### Where the points stand

**Recommended:** on a circle, the company with the most dollars at the top, the others clockwise by their dollars. A program places them, so a new company needs no work by hand.

**Alternative:** Claude places each point by hand in a file, as in the mock-up. Looks better, but every change among the 12 needs Claude.

### The colours of the kinds

**Recommended:** four colours, three from the mock-up and grey for the rest.

| Colour | Kinds of the fields | Kinds of the lists |
|---|---|---|
| Blue: money for shares or loans | equity, debt | equity, compute equity, debt, project finance, backstop guarantee |
| Orange: computing, data centres, power | capacity | cloud services, capacity lease, build contract |
| Slate: chips and equipment | hardware | chip purchase |
| Grey: anything else | purchase, other | M&A, JV |

A deal is final if its status is "definitive" or "change to an earlier agreement", in a list "binding" or "confirmed". Any other status is drawn dashed. A deal a list marks "superseded" is not drawn.

**Alternative:** one colour, and only solid and dashed lines.

### What is left out of the mock-up

**Recommended:** the sentence about the loop (the page does not judge), the fonts from Google (a system font instead), the line "Where sources disagree, both figures are shown" and the statuses "Reported" and "Sources disagree" (the page reads filings, not news), and "A sample is checked by hand each month" (not true: the page says what was checked). The draft notice at the top is not needed.

**Alternative:** keep the fonts by storing them in this repository. Then the browser fetches them from the page's own server, and criterion 4 of spec 005 is changed for them.

### Other decisions

| Decision | Recommended | Why | Alternative |
|---|---|---|---|
| The tiles | Deals in December filings, their stated dollars, filings read, companies with a key | Numbers from filings, not from trackers as in the mock-up | The mock-up's tiles, from trackers |
| Amounts in another currency or in megawatts | Shown as they stand, not counted in a sum of dollars and not drawn as a bar | No conversion the filing does not give | Converted at a day's rate |
| The language of the page | English, as now | The mock-up is in English | German |

## Open questions

None.

## New concepts

- **SVG:** a format for drawings made of lines and text, written into the page itself. The browser draws it without a script, and a line can be a link.
