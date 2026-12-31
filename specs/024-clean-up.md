# 024 Clean up after the new start page

Status: approved by Q on 2026-12-31, with all seven decisions as recommended. Part A is on `main` since 2026-12-31 (pull request 26). Part B is on `main` since 2026-12-31 (pull request 28), and the published pages are the built ones. Open: the next scheduled run (criterion 12), and the old branches (criterion 13), which GitHub did not let a cloud session delete, so Q deletes them

## Goal

The published start page is tested, protected and described like every other page. After that the old report goes, with its map and its library, and nothing that the start page or the daily run needs is lost.

## Context

Since 2026-12-19 the workflow "Page" builds the start page with `portfolio/build.py` and writes it over `page/site/index.html` in what it publishes. The committed `page/site/index.html`, the story page of spec 018, is no longer what a visitor sees. On 2026-12-31 Claude proposed a design on the old page, because no document names the new one. Q then asked whether the project can be cleaned up, without deleting anything that could break it.

What was found on 2026-12-31, on a copy of `main` at `3fc458d`:

- **The old start page is a part of the new one.** `portfolio/build.py` reads the data and the 3D explorer from `page/site/index.html` and `page/site/story.js`, and the font from `page/site/fonts/`. Without any one of these files the build stops.
- **The old report is not.** Without `report.html`, `dashboard.js`, `map/` and `vendor/` the build writes the same start page, byte for byte. These files take about 49 of the 70 MB of the repository's files. The new start page does not link to the report.
- **The report is still tied in elsewhere.** `page.build` writes it, `page.check` and the tests read it, and the daily run runs both. The story page takes functions from `page/dashboard.py`. So the files cannot just be deleted.
- **No automatic check covers the new start page.** Its own browser test, `portfolio/smoke.py`, is run by hand and expects fixed numbers of 2026-12-19, for example 49 orders where the page now shows 56.
- **It has no Content Security Policy**, which "Rules that stay" in `docs/design.md` asks of every design. A trial with a policy worked in Chromium: no violation, no request to another address, and the 3D explorer could be used.
- **The privacy notice, `README.md` and `CLAUDE.md` describe the old start page.**

## In scope

### Part A: secure the start page

1. **Tests.** Tests in `tests/` build the start page from the committed files and count its numbers again from its sources: the orders, the financing, the deals from filings, the matched filings, and the newest deals in their order. They expect no fixed number of a day, so new data does not break them. They need no browser and run in "Checks" and in the daily run.
2. **The browser test** `portfolio/smoke.py` takes its expected numbers from the built page. It stays a program that is run by hand.
3. **Policy.** `portfolio/build.py` writes a Content Security Policy into the start page. It allows only the page's own scripts and style blocks, each by its checksum, and the font and pictures inside the page. It allows no connection to any address. Styles in the attribute `style` are allowed, because the bars of the rankings take their width from them. A test checks the policy.
4. **Privacy notice.** The paragraph on the start page describes the new one, in the words below, and the date is set.
5. **Links.** The foot of the start page links to "All filings" and "Earlier deals", so a visitor finds the quotes, the accuracy and the public lists.
6. **Documents.** `CLAUDE.md`, `README.md`, `DESIGN.md`, `docs/design.md` and `portfolio/README.md` say which file is the published start page, how it is built, and that the story page is its source and must stay. A comment at the top of `page/story.py` and in the committed `index.html` says the same.
7. **T12.** The measurement of GitHub's schedule, 6 of 7 days, stands only on the branch `claude/funny-planck-lah1q7`. It comes into `docs/schedule.md`, with the status of spec 008 and the line in the roadmap. The status of spec 023 becomes "done".

### Part B: remove the old report

8. **Files.** `page/site/report.html`, `page/site/dashboard.js`, `page/site/map/` and `page/site/vendor/` go, with the programs, tests and lines of `page/vendor.csv` that only they need (among them `page/mapstyle.py` and `page/maptiles.py`). Functions that the story page also uses move to a module of their own, unchanged.
9. **Checks.** A check that read a fact of the data through the report reads it from the tables or from a page that stays. This holds for the seats and floors of the companies. A check of the report itself goes. The summary of the change lists every check that went, with the reason.
10. **The old address.** `report.html` becomes a small page without a script that says the report is gone and links to the start page and to "All filings".
11. **Documents.** The privacy notice loses its paragraph on the report and its map. `README.md`, `LICENSE` where it names them, `CLAUDE.md` and `docs/design.md` no longer describe the report as part of the site. `docs/map.md` stays as the record of package 016 and says at its top that the map was removed, and why.
12. **Branches.** After the merge, the old branches on GitHub are deleted: those that are wholly on `main`, and the three that are not, once item 7 is on `main` and the summary names what else they hold. The summary lists each branch with its last commit, so it can be brought back.

### The words of the privacy notice (item 4)

> The start page runs scripts that are part of the page itself. They draw its charts and its map in your browser from the data in the page. The font, Inter, is part of the page too. The scripts store nothing in your browser and send no data about you: the page tells your browser not to let them connect to any address.

## Out of scope

- The list "Latest deals" near the top of the start page. It is design and needs no spec. It is built between part A and part B.
- Deleting or moving the story page, `story.js` or its programs. A later package could build the start page straight from the data. That is a rebuild, not a clean-up.
- "All filings" and "Earlier deals", their content and their look.
- The Git history. The map stays in it, so a clone does not get smaller. Making it smaller would mean rewriting `main`.
- The data, the database, the daily run's order of steps, and the budget.
- The screenshots in `docs/design/` (11 MB). They record what Q decided from.
- A new preview picture and icon for shared links.

## Acceptance criteria

Part A:

1. A test fails when `portfolio/build.py` cannot build the start page, and when one of the numbers of item 1 differs from its sources.
2. The same tests pass with one more filing day in the data, without a change to a test.
3. `portfolio/smoke.py` passes at its four widths.
4. The built start page holds the policy of item 3. In Chromium it reports no violation and sends no request to another address, and the 3D explorer, a ranking, the orders and the filings can be opened.
5. Apart from the policy, the new links and the data, the start page looks as before: screenshots at 1440 and 390 pixels, before and after.
6. The privacy notice holds the words above, and no document of item 6 calls the story page the published start page.
7. `docs/schedule.md` holds the result of T12.

Part B:

8. The start page built before and after part B is the same, byte for byte, from the same data.
9. None of the files of item 8 is left except the small page `report.html`, and no page of the site links to one that is gone.
10. "All filings" and "Earlier deals" are unchanged, byte for byte, from the same data, except for links to the report.
11. A replay of the daily run on a copy, without the SEC, the model or the database, ends with every test and check program passing.
12. After the merge the workflow "Page" is green, the published start page is the built one, and the next scheduled run ends as "published" or "nothing new".
13. The branches of item 12 are gone, and no commit that is only on one of them was lost without being named.

Both parts: the tests and the linter pass.

## How to check

- 1 to 3: `.venv/bin/pytest`, and `python portfolio/smoke.py` where Playwright for Python is installed. Claude runs it and shows the output.
- 4, 5: a script in Chromium. Claude shows its output and the screenshots.
- 6, 7: read the files.
- 8, 10: the summary shows the checksums before and after.
- 9: `python -m page.check` and a search with `git grep`.
- 11: Claude runs the replay and shows the result of each check.
- 12, 13: in the browser, in the tab "Actions" and in the list of branches.

## Decisions needed

| # | Decision | Recommended | Note |
|---|---|---|---|
| 1 | Does the old report go, with its detailed map? | Yes | **Goes against an earlier wish of Q:** he asked for this map on 2026-12-14 (package 016). The world map in the 3D explorer stays. The alternative keeps 49 MB and a page that the start page does not link to. It can be brought back from Git |
| 2 | How is it delivered? | Two pull requests, part A first | If part B causes trouble, it can be taken back alone. The alternative is one pull request: fewer clicks, harder to review |
| 3 | Where does the old start page stay? | Where it is, clearly marked | Moving it out of `page/site/` would be tidier, but touches the daily run, the checks and the build at once |
| 4 | Do the new tests also run in the daily run? | Yes | A start page that cannot be built then stops the run, and it shows as failed. Without them the run would go on and only "Page" would fail, with the old page staying online. They hold no fixed numbers, so new data alone does not stop a run |
| 5 | A browser test on every push? | No | It would need Playwright as a new dependency. The tests of item 1 find a page that does not build or counts wrong, but not a broken layout. The alternative is to add Playwright to "Checks" |
| 6 | What does the old address `report.html` show? | A small page with two links | Someone may have saved or shared the address. The alternative is GitHub's page "404" |
| 7 | Are the old branches deleted? | Yes, after part B | Claude deletes them if GitHub allows it from a cloud session, otherwise Q clicks |

## Open questions

None.
