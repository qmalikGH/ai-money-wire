# Brief for spec 015: the explorer

State on 2026-12-13. Written with Q in a chat outside this repository. This file is input for the rewrite of `specs/015-design-second-round.md`. It decides nothing: every point under "Proposed decisions" goes into "Decisions needed" of the spec, and Q approves it there.

## What Q wants

Q looked at the example of spec 015 (the stack, four levels as pages of their own). He likes the content: the floors, the four levels, the way down to the filing. He does not like the look: it reads like a trading terminal (typewriter labels everywhere, a ticker, many bordered cards, everything equally loud). He wants a page that impresses at first sight. It goes into his portfolio for job applications.

He could not picture the final product, so the direction below was worked out from screenshots of other pages he had collected. They gave the structure, which this brief now says in words. They are not style references: they came from three different pages with three different looks. Q attaches one of them, for the look only (see "The look"). It is another company's page: copy nothing from it, and do not commit it to this public repository.

## The direction: one screen, a tool, not a story

The start page becomes an explorer. The visitor selects, the page answers. No long scroll page and no scroll-driven story.

| Part | What it is | The pattern |
|---|---|---|
| Centre | The stack of seven floors drawn in space: each floor a plane, each company a dot on it, each deal a wire between floors. A click on a floor lifts it out and shows its companies. A click on a company lights only its wires | A layered diagram seen from above at an angle |
| Right | One detail panel that always shows what is selected: floor, company or deal, down to the quote and the link to the filing at the SEC | Bars made of dots, one dot per deal or company |
| Bottom | The newest deals of filings as tiles, by day and kind. A click on a tile selects its deal in the stack | A grid of tiles |
| Switch | The same data as stack or as map. The map is a second view and a later package | A map of points |

## The look: one direction, chosen before anything is built

All parts share one look. What Q's collection has in common, and what he attaches one screenshot for:

- A dark ground and one accent colour, used sparingly
- One statement and one focus per screen, much empty space
- A large, calm heading; a typewriter font only for small labels and numbers
- Almost no borders: depth through light, not through lines
- Calm motion that explains something, and none on a device set to reduce motion
- Detail on click, not everything at once

Before the start screen is built, Claude shows Q three variants of the look on the same small piece of the page (one floor with its dots and a wire, the detail panel, two tiles): each with its ground, accent colour, fonts of the device and spacing, as a screenshot. Q picks one. The pick is written into `docs/design.md` as the colours, sizes and spacing every page uses.

## Proposed decisions

Each of these goes against a rule that is in force. The spec says so in the row of the decision, as `CLAUDE.md` asks ("Who does what").

| Decision | Proposed | Goes against | Why it is safe |
|---|---|---|---|
| A script on the start page | Allowed, written by us, committed in `page/site/` | Spec 005, criterion 7; spec 013, criterion 4 | A script served from the page's own server sends no visitor data anywhere |
| Motion | Allowed, off under "reduce motion" | Spec 013 (`page/check.py` refuses moving parts of a picture) | No effect on data or privacy |
| Selecting, filtering, a picture that reacts | Allowed | "Out of scope" of specs 013 and 015 | The explorer is this |
| The privacy notice | The sentence "runs no script" is rewritten | `page/privacy.py` | It stays true that nothing is loaded from another address |

Rules that stay, and why:

- **Nothing is fetched from another server.** No Mapbox, no CDN, no web fonts. Otherwise each visitor's address goes to a third party and the privacy notice needs a section for it.
- **Every number can be recomputed**, and `page.check` recomputes each one with code of its own.
- **The page does not judge the deals.** Every row keeps its quote and its link to the filing.
- **The database is not reachable from the browser.** The build writes the data the script needs into the page or into a file next to it.
- **Nothing is cut off at 390 pixels.**
- **Nothing that the page of package 013 shows is lost.** The table of every filing and the measurements move to pages of their own, as the draft of 015 already recommends.

## Open, for Claude to recommend in the spec

1. **How the stack is drawn.** Option A: an isometric picture in SVG at a fixed angle, with a small script of our own for selecting. No dependency, every line reviewable. Option B: real 3D with a library such as three.js, committed as a file. It can be turned, but it is a dependency (`CLAUDE.md`, "How we work", rule 6) and much harder to review. The chat recommends A for the first version.
2. **How the data reach the script.** A JSON block in the page or a JSON file in `page/site/`, written by the build from the tables, and how `page.check` recomputes it.
3. **Without a script.** What a visitor sees whose browser runs none: the recommendation is the stack as a still picture with links, as the draft of 015 describes it.
4. **The phone.** What the explorer does at 390 pixels.
5. **The map.** The table `companies` holds a name and a key, no place. A map needs a step of its own that finds each company's seat. A company's seat is not where the money lands (the data centres stand elsewhere), and the page has to say so. Proposed: a package of its own after this one.
## Order of work

1. Rewrite `specs/015-design-second-round.md` from this brief, on the branch of the draft. Show Q the plan and all decisions in one list.
2. After Q's "yes": the three variants of the look, as screenshots. Q picks one.
3. Only the start screen in that look, with the real data, as a working page on the branch. Screenshots at 1440 and 390 pixels, looked at and corrected before Q sees them.
4. Q looks at it. Then the other levels, the checks and `docs/design.md`.
