# Map and design: results of package 013

State on 2026-12-13. Spec: `specs/013-map-and-design.md`, approved by Q on 2026-12-13.

## What was built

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

## What was taken from the mock-up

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

## What was left out, and why

Decided in the spec, under "What is left out of the mock-up":

- The sentence "One loop on this map: Nvidia invests in OpenAI, OpenAI buys computing from Oracle, Oracle buys chips from Nvidia." The page does not judge the deals.
- The two fonts from Google. The browser would fetch them from Google and send each visitor's address there. The page uses the fonts of the visitor's device.
- The line "Where sources disagree, both figures are shown" and the statuses "Reported" and "Sources disagree". The page reads filings, not news.
- "A sample is checked by hand each month". It is not true. The page says what was checked, and when.
- The draft notice at the top.
- The tiles of the mock-up, which came from trackers. The tiles count filings.

`python -m page.check` looks for each of the left-out sentences on the page (line "013-1").

## How the map is drawn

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

## How it was checked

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

## Screenshots

On a computer, 1,360 px wide:

![The top of the page on a computer](design/computer.jpg)

On a phone, 390 px wide:

![The top of the page on a phone](design/phone.jpg)

The table of deals on a phone:

![The table on a phone](design/phone-table.jpg)

## Open

- Q looks at the page in the browser after the merge, on his computer and his phone (criterion 6).
- The map shows only deals from the lists so far. Once a deal in a filing is between two of the 12, its arrow is drawn at full strength.
