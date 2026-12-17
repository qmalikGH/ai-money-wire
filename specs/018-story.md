# 018 The story page

Status: done on 2026-12-17 (pull request 14 of `ai-money-wire`), criterion 10 met: the run of the daily run that Q started by hand on 2026-12-17 at 15:00 UTC ended as "nothing new", and the published start page was the story page. Safari and Firefox not checked. Approved by Q on 2026-12-16 ("Ja, alles so"), with its decisions and the plan

## Goal

The start page tells in six chapters and a free part who pays for the AI boom, with the look, the motion, the sentences and the order of the prototype that Q approved on 2026-12-16. It is written by every run of the daily run from the store, and every number on it is counted again by a check with code of its own.

## Context

On 2026-12-15 Q asked for a package that reworks what the report presents and how. The work of package 017 (`claude/017-design`) was discarded on 2026-12-16 and its branch deleted; nothing of it is used here. In a chat outside this repository Q and Claude made a finished page, the prototype, with a brief and a description of its look. Q approved its look, motion, sentences and the order of its chapters. This package takes its code over and connects it to the data of the project.

The design needs no spec since 2026-12-14 (`CLAUDE.md`, "How we work"). This package has one because it changes the Content Security Policy of the start page, brings a file from outside into the site, changes the privacy notice, and adds a rule by which the daily run can stop.

What Claude found on 2026-12-16, before the plan:

| Finding | From |
|---|---|
| The prototype's `data.json` holds the data of `main` at `ad64e96`, key by key | its `data.py`, run again on that commit |
| Chapter 5 could freeze the browser when it was reached from chapter 2, 4 or 6. The camera's progress was the time since the click, divided by 1 ms; the time stamp of a frame can lie before the click, the progress became negative, the scale too, and the loop that draws the storeys never ended | Chromium, stopped in the loop |
| The prototype has no link to the legal notice and the privacy notice. The report has them in its footer | its markup |
| With the prototype's rules a deal whose kind was not confirmed, or a company that Claude has not placed on a floor yet, would have stopped the daily run. 3 of 80 stored fields have no kind | `data/fields.csv`, and both cases tried out |
| The workflow of the daily run runs only on `main` | `.github/workflows/daily.yml` |
| `page/geo/land.json` holds the coast lines without the countries, so it cannot colour a country | the file |

## In scope

1. **The report moves** from `index.html` to `report.html`, with its content, its script and its policy unchanged. The last part of the start page, Explore, links to it as "All deals".
2. **The data** of the start page come from the store, in `page/story_data.py`, with the contract of the prototype's `NOTES.md`. For the run of 2026-12-16, 18:04 UTC, they equal the prototype's `data.json`.
3. **The page** (`page/story.py`) carries its data as one block of JSON and its style as one block with its hash, and runs one script of its own, `page/site/story.js`. The drawing, the motion, the sentences and the rules of the groups are those of the prototype. The script passes the word check of spec 015, criterion 7.
4. **The font** Inter as one file of the site, `page/site/fonts/`, with its licence and its rows in `page/vendor.csv`: the file that the prototype loaded from Google. The policy of the start page allows fonts from the site's own address, and no connection and no helper, which only the map of the report needs.
5. **The one correction** in the motion: the camera's progress is never below 0.
6. **The legal notice and the privacy notice** are linked from the top of the page, under "Legal", beside "Sources". Without a script, the page names the report and both notices.
7. **The rules of the groups meet every deal of the daily run:**
   - A deal whose kind was not confirmed counts in the total, is not ranked, and stands under "not ranked" with that reason.
   - A company of the rankings without a floor of the six layers stands in them in grey. It has no place in the city.
   - A kind that the rules do not know stops the build. The run then keeps the last good page, shows as failed on GitHub, and the schedule rests until a run is started by hand, as after every run that broke off (spec 008).
8. **The checks.** `page.check` counts every number of the page again from the tables, with code of its own. The tests of the drawing run in Node, in the workflow "Checks" only, on data that do not change.
9. **The script is readable**: clear names, one statement per line, comments that say why, with no change to the picture.
10. **Documents**: the privacy notice, `DESIGN.md` in the root, `docs/design.md`, the roadmap, the README, `CLAUDE.md`.

## Out of scope

- Reading the two public lists again. They are copies of 2026-12-13, and most dollars come from them. A package of its own.
- Any change to the look, the motion or the sentences beyond In scope 5, 6 and 7.
- Cards with a claim to open, and private rounds of young companies (SEC Form D).
- A group for the kind "build contract". Two deals of a list have it, neither is final. If one becomes final, the build stops, and Q decides.

## Acceptance criteria

1. `page/site/report.html` is the former start page: its body, its data block, its script and its policy are those that the build wrote into `index.html` before.
2. For the copy of the tables at `ad64e96`, every key of the data of the start page equals the prototype's `data.json`.
3. The three groups add up to the total, and the total is the sum of the deals that count in the sums of the report. A kind without a group raises an error, and a test of the daily run shows that such a run ends as "broke off", puts the pages and the tables back and leaves the schedule resting.
4. A deal without a confirmed kind and a company without a floor do not stop the build, and the page shows them as In scope 7 says. A month without a newcomer stops neither the build nor the script.
5. The policy of the start page is `default-src 'none'; script-src 'self'; style-src '<hash of its style>'; font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'`. In Chromium, at 1440 by 900, 1200 by 800 and 390 pixels, with and without reduced motion, through all chapters and the three views of Explore: no error, no violation of the policy, no request to another address.
6. In Chromium, with the same clock, the same data and the same font, the canvas of the page equals the canvas of the prototype (with In scope 5) pixel for pixel, at rest in every chapter and on the way between them. The text differs only where In scope 6 and the link "All deals" say so.
7. Chapter 5 can be reached from every chapter without a freeze.
8. `page.check` counts again: the total, the three groups, both rankings, the newcomers, the payers, the rounds of chapter 5, what is left in chapter 6, the shares and the numbers inside the sentences.
9. The tests, the linter and `page.check` pass, and the committed pages are what the build writes from the copy in `data/`. The package costs no dollars for the model and sends no request to the SEC.
10. After the merge, Q starts one run of the daily run by hand, and it ends as published or nothing new.

## How to check

- `.venv/bin/pytest`, `.venv/bin/ruff check . && .venv/bin/ruff format --check .`
- `node tests/story/test_drawing.js` and `node tests/story/test_page.js`
- `.venv/bin/python -m page.check`
- Chromium against `page/site/` served on localhost, beside the prototype. The screenshots are in `docs/design/`.

## Decisions needed

Decided by Q on 2026-12-16 with one "yes" to the plan.

| No. | Question | Decision | Differs from |
|---|---|---|---|
| 1 | The present start page with its five tabs | It moves to `report.html`, unchanged, linked from Explore as "All deals". An old link to one of its parts, such as `index.html#deals`, then opens the new start page | – |
| 2 | The font | Inter as a file of the site, exactly the one the prototype loads: 48 KB, from Google Fonts, under the SIL Open Font License 1.1 | `docs/design.md`, "Map and design": the fonts of the visitor's device |
| 3 | Node for the tests of the drawing | In the workflow "Checks" only, on data that do not change. The daily run does not start "Checks"; `page.check` checks its numbers | – |
| 4 | A run meets an unknown kind of deal | The last good page stays, the run shows as failed, the schedule rests until a run is started by hand. An unconfirmed kind and a company without a floor are not unknown (In scope 7) | – |
| 5 | Chapter 5 can freeze | The one line is corrected. The picture stays | – |
| 6 | No link to the legal notice and the privacy notice | "Legal" beside "Sources" | the approved picture |
| 7 | "One run by hand on the branch" (`BRIEF.md`, "Order of work") | Not possible. The build and the checks run on the copy of the tables; the first real run comes after the merge, started by Q | the brief |
| 8 | Two commits of package 016 that `main` lacks | Taken over: they bring `docs/map.md`, the roadmap and the spec of 016 up to date | – |

## Open questions

- Safari and Firefox are not checked.
