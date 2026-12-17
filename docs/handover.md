# Handover: package 020, started on 2026-12-17

The state of unfinished work for the next session (`CLAUDE.md`, "Layout"). Delete this file in the last commit of package 020.

## Where it stands

- Branch `claude/020-explore`, local only, not pushed. It starts from `main` at `1b6ad86` (pull request 16, package 019, is merged).
- Committed: `a16e75a`, the spec `specs/020-explore-and-intro.md`, approved by Q on 2026-12-17 ("Ja, so umsetzen"). Read it first: its six points of "In scope" are the work.
- Nothing of the code is changed yet.

## Q's six points and the agreed solution

1. **One look for the towers.** Explore shrinks the towers (`cameraFor` in `page/site/story.js`: `zk = (u * 5) / data.most.vol`, a storey 5 px instead of 13), so the band of glass falls away, and it stacks a pale part "pays" on top (`drawExploreTower`). Agreed: Explore's city uses the scale of chapter 1 (`(u * (phone ? 6.4 : 5.4)) / data.most.rec`, also `z` as in chapter 1) and draws one brick like `drawTower` does in the chapters. A switch "Receives | Pays" (new state `measure`, new markup beside `#views` in `page/story.py`) shows what a company pays instead, in its own scale (`data.most` has no `pay` yet; add it in `prepare`). The maps keep their own scale, based on the shown measure. Remove the pale body and its key lines in `cityLines` ("Full colour", "Light colour", "One line: $100 bn"); the key says "One storey: $20 bn".
2. **Still lines instead of parcels.** `drawLinks`: no cube. Each line stands still, thicker for more dollars, with a small arrow at the receiver and the dollars written near the receiver's end (skip a label that would cover another). `moveExplore` then no longer returns busy for open lines: Explore rests whenever nothing moves.
3. **Explore starts on the world.** In `goTo` for Explore the view stays `city` first (towers arrive in the city as in chapter 1), and about 900 ms later it changes to `world` (`showView`); the camera pulls back and `stepExplore` flies the towers to their head offices. With reduced motion: `world` at once. "City" stays a button: the city sorts by layer, not by place, so it is no level of the map's zoom (Q was told so and agreed).
4. **Zoom and move on the maps.** New state `zoom` (1 = as now) and `pan` (in units of the ground), reset by every view button and on entering Explore. `cameraFor` for `world` and `usa`: `z` times `zoom`, `cx`/`cy` plus `pan`. Wheel (`canvas` `wheel`, not passive, only on the maps), two pointers (pinch) and buttons "+" / "−" (new markup, shown with the class `map` that `card()` sets on the stage). Zoom towards the pointer: `pan += (point - cam) * (1 - 1 / factor)`, where `point` is the ground under the pointer (the inverse of `toScreen`, as in `groundAt`). Limits about 1 to 6. On the maps dragging moves the map (screen delta divided by `scale` and `scale * tilt`, turned back by the angle); in the city dragging still turns it (`turnable`, `limitTurn`). `minName` may shrink with the zoom, so more names show when zoomed in.
5. **The intro explains.** `drawIntro`: the tiles stand in rows by filing day, oldest at the back, the last day at the front and marked, with "1 Dec" at the back and "16 Dec: 335 filings" at the front written beside them. The marked tiles and the deals read from filings sit in the rows of their day (`l.day` of a row of `data.list`). This needs the filings and the marked ones of each day in the data: add `days` (`[day, read, marked]`) to `proof_data` in `page/story_data.py`, count it again in `proof_matches` in `page/check_story.py` (and `KEYS`), and add it to `tests/story/data.json` and the hand-made page of `tests/test_check_story.py`. `writeIntro`: keep the sentence of the motive, then three lines that fade in with the animation (CSS animation delays in `page/story.py`, none with reduced motion): what a filing is ("Companies must report large agreements to the SEC. These reports are filings ..."), which report a deal, and when a deal counts (final, both sides, dollars: so many from these filings, so many more from two public lists), with the six layer colours and their names.
6. **Daily.** `writeHeader`: "Updated every filing day: 17 Dec, 18:31 UTC, …" at full width, "Updated 17 Dec, 12 new" where it is short. Measure the header for overlaps at widths from 1024 to 1920, as for package 019.

## How to work

- Q asked for work without rounds of agents and for modest cost (memory "Keep checks cheap"). Check claims yourself.
- Commits: author and committer `Claude <noreply@anthropic.com>` through environment variables (never change Q's git config), messages start with "020:" and end with the attribution line of the session. On Windows set `core.autocrlf=input` for the session's commands only (`GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0=core.autocrlf`, `GIT_CONFIG_VALUE_0=input`).
- Checks: `.venv/Scripts/python.exe -m pytest` (one test fails only on Windows: `tests/test_database.py::test_the_load_is_checked_at_the_last_commit_that_holds_the_files`), `ruff check .` and `ruff format --check .`, `node tests/story/test_drawing.js`, `node tests/story/test_page.js`. Without a key for the database, build the pages from the copy: `page.build.built_pages(FolderStore(COPY_FOLDER))`, each written with `newline="\n"`, and run the rules of `page.check` with `page.check.checked(FolderStore(COPY_FOLDER))`.
- Tests to change with the code: in `tests/story/test_page.js` the Explore part ("the cubes of an opened company do not travel" becomes "Explore rests with a company opened"), the drag test (it drags in the city), the header text ("Last run 16 Dec, …"), the intro test; in `tests/story/test_drawing.js` the block "Explore at rest" (towers that show received and paid parts) and the lines at rest. Add tests: same height in Explore's city as in chapter 1, zoom and pan within their limits, a drag on the map moves it, the rows of the intro by day.
- For screenshots, drive headless Chrome over its debugging port from Node (no package needed): serve `page/site` with `python -m http.server`, open each place, wait, and capture. Package 019's script for this may still be in the old session's scratchpad (`.../scratchpad/tools/shoot.mjs`); else write it anew.
- Show Q screenshots (intro, chapter 1, Explore city and world, zoomed, with a tower opened; desktop and phone) and wait for his OK before the docs.

## Then

- Docs: `DESIGN.md` (Explore's towers, the lines, zoom, the intro, the header), `docs/design.md` (a section for 020 with screenshots), `docs/roadmap.md` ("Where we stand" and a row for 020), `CLAUDE.md` where needed. The status line of `specs/019-intro-and-proof.md` becomes "done on 2026-12-17 (pull request 16 of `ai-money-wire`)", following spec 016.
- Merge `main` into the branch, rebuild the pages, run every check, check the author and committer of every new commit, push, open the pull request, and before telling Q it can be merged check with `gh api` that no run of "Daily run" is queued or in progress.

## Facts of the day, for the report to Q

- The daily run on 2026-12-17: the run planned for 07:23 UTC started at 14:27 UTC and published 14 new rows; the runs of 15:00 (by hand) and 18:31 UTC found nothing new.
- In December $11.79 of the $15 of the model are spent (`spent_this_month` in `daily/run.py`); Q has not decided on it yet.
- Open since 019: the report "All deals" still adds backlogs, guarantees, takeovers and leases into its sums; Safari and Firefox are not checked.
