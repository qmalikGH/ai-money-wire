# 016 Detailed map

Status: done on 2026-12-15 (pull request 13 of `ai-money-wire`), criterion 12 met for a range request as a browser sends it; Q's look on his phone not done: on 2026-12-15 he said that the view on the iPhone does not interest him. The published map file answers a range request without `Accept-Encoding` or with `identity`, as a browser asks, with 206, uncompressed and with the bytes of the file; asked with `gzip`, GitHub compresses it, and the range is one of the compressed file. The map loads on the published page in Chromium, and Q looked at it in Opera. Safari and Firefox not checked. Details in `docs/map.md`, "After the merge". Approved by Q on 2026-12-15, with its eight decisions and the plan, and with the changes A to C of the same day ("Open questions")

## Goal

The start page opens on a detailed map of the world that one can zoom and pan smoothly, with each company at its seat, drawn from OpenStreetMap data that the site serves itself. The visitor's browser still connects to no other server.

## Context

Since package 015 the report is the start page (`page/dashboard.py`). Its map is a grid of dots drawn from the land of Natural Earth at 1:110 million: no borders, no cities, no names. On 2026-12-14 Q asked for a more detailed map without Mapbox, and on 2026-12-15 for this map on the first page, before the package that reworks what the report shows. He chose to build the map first, with the seats of the companies that the data holds (145 of 162 companies, `docs/seats.md`). The sites of data centres, where much of the money lands, are not in the data: neither copied list has a column for a place. They get a package and a spec of their own.

Design needs no spec since 2026-12-14 (`CLAUDE.md`, "How we work"). This package has one because it touches security and licences: it brings a library from outside into the page, changes the Content Security Policy of the start page, puts data under the Open Database Licence into the repository, and changes the privacy notice.

What Claude found on 2026-12-15:

| Finding | From |
|---|---|
| MapLibre GL JS draws vector maps with WebGL in the browser and needs no service. It is under the 3-clause BSD licence. Version 6 (6.22.0) ships only ES modules; version 5 (5.24.2, released 2026-12-14) still ships a classic script | the npm registry |
| Protomaps builds a basemap of the whole world from OpenStreetMap as one PMTiles file. A browser reads the parts it needs from that file with HTTP range requests, through the library pmtiles (BSD-3, 4.5.0). The whole planet is far too large for the repository; the file can be cut to a lower zoom, and each zoom level roughly doubles its size | Protomaps' documentation, the npm registry |
| GitHub refuses a file of 100 MB or more, and warns above 50 MB | GitHub's documentation |
| GitHub Pages answers a range request with 206 and the asked part: `curl -r 0-99` on the published `dashboard.js` returned `content-range: bytes 0-99/49811`. For a type it compresses, the range is of the compressed file | a request to the published site on 2026-12-15 |
| Map labels in MapLibre need glyph files (signed distance fields), not the fonts of the device. Protomaps publishes Noto Sans as such files under the SIL Open Font License | `protomaps/basemaps-assets` |
| Data of OpenStreetMap is under the Open Database Licence 1.0: a copy must name OpenStreetMap and its contributors and stay under the same licence | OpenStreetMap's copyright page |
| This session's network does not reach `build.protomaps.com`. npm and GitHub are reachable | the session's network settings |

## In scope

1. **The map file.** One file, `page/site/map/world.pmtiles`, cut from a build of the Protomaps basemap with the command-line tool `pmtiles extract`, for the whole world, to the deepest zoom at which the file is at most 90 MB (Decision 2). The tool is used once in a cloud session and is not part of the project. `docs/map.md` names the build, the command, the zoom, the size and the SHA-256. The daily run never changes the file.
2. **The library.** MapLibre GL JS 5.24.2 and pmtiles 4.5.0 as files in `page/site/vendor/`, with their licences. No npm and no build step in the project. `page/vendor.csv` lists every file of `page/site/vendor/` and `page/site/map/` with its source, version, licence and SHA-256.
3. **The labels.** The glyphs of Noto Sans Regular and Medium for Latin script, from `protomaps/basemaps-assets`, in `page/site/map/fonts/`, with the SIL Open Font License.
4. **The style.** `page/mapstyle.py` writes the style of the map in look B: land, water, borders, large roads and the names of places and countries, in the colours of the report. Every address in it is relative to the page. The map names its sources: "© OpenStreetMap contributors", linked to OpenStreetMap's copyright page, and Protomaps.
5. **The start page.** The page "Map" of the report comes first and opens when the page opens. MapLibre draws the map. Each company with a point stands at its seat as one circle whose area grows with the dollars it receives in the sums (`counts_in_sums` in `page/dashboard.py`). Lines from who pays to who receives appear only while a selection is set. The list of places, the filters, the selection of a place or a company and the drawer stay as they are. "Money" becomes the second page.
6. **Without WebGL** the script draws the flat map of dots of package 015 in its place.
7. **The policy.** The Content Security Policy of the start page adds `connect-src 'self'` and `worker-src 'self'`, and only what Chromium shows to be missing beyond that, each addition named in `docs/map.md`. Never another address, `unsafe-inline` or `unsafe-eval`. The other pages keep their rules.
8. **The privacy notice** says that the map loads parts of the map from the same address while one moves it, and that GitHub sees these requests like any other.
9. **The checks.** `page/check.py` and the tests check the policy, the files of `page/vendor.csv`, the scripts the start page runs, the sources named on the map, and the size of the map file. The search of the repository for contact details and keys (`extraction/check.py`) leaves out the map file, whose compressed bytes gave four false e-mail addresses, and `page.check` searches the texts in its tiles instead (change C).
10. **Documents.** `docs/map.md`; "Rules that stay" in `docs/design.md`; the licences in the README and in `CLAUDE.md`; the roadmap.

## Out of scope

- The sites of data centres or any other new place in the data (a package of its own, with a spec).
- Changes to what the report shows beyond the order of its pages and the map (package 017).
- Streets inside a city: the zoom of the file does not reach them (Decision 2).
- Map files from another server, a font of the device for map labels, a library in another version, a Mapbox service.
- A turning globe or 3D.

## Acceptance criteria

1. The start page opens on the page "Map". In Chromium, MapLibre draws the map from `page/site/map/`, and every company whose seat has a point (145 today) stands at it as one circle.
2. A circle's area is proportional to the dollars the company receives in the sums of the selection, down to a smallest circle: a company that receives less than about 2 % of the largest receiver, or none, has the smallest circle (change A). A test recomputes the dollars from the data block.
3. No line is drawn while no selection is set. With a company selected, each pair of payer and receiver on the map is one line, one for its deals from filings and one for its deals from lists, wider for more dollars (change B).
4. `page/site/map/world.pmtiles` is at most 90 MB. Every file of `page/site/vendor/` and `page/site/map/` is listed in `page/vendor.csv` with its SHA-256, and a test fails when a file differs from its line or has no line.
5. The policy of the start page is `default-src 'none'; script-src 'self'; worker-src 'self'; connect-src 'self'; style-src '<hash of its style>'; img-src 'self'; base-uri 'none'; form-action 'none'`, plus only the additions that `docs/map.md` names. `page.check` checks it.
6. The start page runs its own script and the scripts of `page/site/vendor/`, and no other. Its own script passes the word check of spec 015, criterion 7. The style and every address the script hands to MapLibre are relative to the page.
7. In Chromium, while the start page loads, zooms in on New York and pans, it sends no request to another address, and the console shows no violation of the policy and no error.
8. The map shows "© OpenStreetMap contributors" and Protomaps as its sources. The ODbL lies beside the map file, the OFL beside the fonts, the BSD licences beside the libraries, and the README and `CLAUDE.md` name these exceptions to the MIT licence.
9. With WebGL switched off, the page "Map" shows the flat map of dots, and no error.
10. The privacy notice holds the sentence of In scope 8.
11. The tests and the linter pass, the committed pages are what the build writes from the copy in `data/`, and `page.check`, `database.check` and `daily.check` end no line in "FAILED". The package costs no dollars for the model and sends no request to the SEC.
12. After the merge, the published `world.pmtiles` answers a range request with 206 and without `content-encoding`, the map loads on the published page, and Q looks at it on his computer and his phone.

## How to check

- `.venv/bin/pytest`, `.venv/bin/ruff check . && .venv/bin/ruff format --check .`
- `.venv/bin/python -m page.check`, `.venv/bin/python -m database.check`, `.venv/bin/python -m daily.check`
- Playwright in Chromium against `page/site/` served on localhost: the requests, the console, the count of circles, a zoom on New York, and the page with WebGL switched off. The screenshots go into `docs/design/`.
- After the merge: `curl -sS -D - -o /dev/null -r 0-99 -H "Accept-Encoding: gzip" https://qmalikgh.github.io/ai-money-wire/map/world.pmtiles`

## Decisions needed

Decided by Q on 2026-12-15 with one "yes" to the plan.

| No. | Question | Decision | Differs from |
|---|---|---|---|
| 1 | The map data | The Protomaps basemap from OpenStreetMap. The file is under the ODbL 1.0, the map names "© OpenStreetMap contributors", and the licence lies beside the file: an exception to the MIT licence, like the copies under CC BY 4.0. The alternative was Natural Earth at 1:10 million, in the public domain, without roads or the names of smaller places | – |
| 2 | How detailed | The whole world to the deepest zoom at which the file is at most 90 MB, decided before the measurement. Zoom 6 or 7 is expected: countries, states and cities with names, no streets inside a city. Deeper, the last level is enlarged. The file is replaced rarely and never by the daily run, because every version stays in git's history | Q's picture of streets: there are only large roads |
| 3 | The library | MapLibre GL JS 5.24.2 and pmtiles 4.5.0, both BSD-3, as files with their licences and SHA-256. Version 5, because version 6 ships only ES modules, which the rules of the script forbid. The alternative (`CLAUDE.md`, rule 6) was a map of our own from Natural Earth at 1:10 million, without a library and WebGL, and without smooth zoom or roads | spec 015 left out any library; "Rules that stay" allowed only the site's own script |
| 4 | The policy of the start page | Only `connect-src 'self'` and `worker-src 'self'` are added, and what Chromium shows to be missing, each named. Never another address, `unsafe-inline` or `unsafe-eval`. Our own script keeps the word check; the files of the library are exempt from it and pinned by their SHA-256 | "Rules that stay" in `docs/design.md` and criterion 7 of spec 015 change |
| 5 | The labels of the map | Noto Sans under the SIL Open Font License, as glyph files from `protomaps/basemaps-assets`, Latin script only, served by the site. The texts of the report keep the fonts of the device. The alternative was a map without names | look B and the brief of spec 015: "only the fonts of the device, no web fonts" |
| 6 | Without WebGL | The flat map of dots of package 015 stays as the fallback | – |
| 7 | The privacy notice | One sentence: while one moves the map, the browser loads parts of it from the same address, and GitHub sees these requests like any other. Q reads it | – |
| 8 | Tool and network for the build | The command-line tool `pmtiles` (Go, BSD-3, from GitHub's releases, checked by its checksum) cuts the file once and is not part of the project. The session needs `build.protomaps.com` once, which Q allows in the settings of the environment | – |

## Open questions

- Whether GitHub Pages serves the map file uncompressed, so that a range of it is a range of the file. Checked after the merge (criterion 12).
- How the map behaves in Safari, Firefox and on phones with weak WebGL. Not checked in a cloud session.

Three changes to this spec that the build showed to be needed. Proposed by Claude on 2026-12-15 and approved by Q the same day ("Nee, passt so."); the text above holds them:

| No. | Where | Change | Why |
|---|---|---|---|
| A | Criterion 2 | "A circle's area is proportional to the dollars the company receives in the sums of the selection, down to a smallest circle: a company that receives less than about 2 % of the largest receiver, or none, has the smallest circle." | Below that share a circle would have a radius of less than 3.5 pixels, too small to see or to click. On a phone, where the circles shrink to show the whole world, the share is higher, up to about 8 %. The selection counts, as in the rest of the report |
| B | Criterion 3 | "With a company selected, each pair of payer and receiver on the map is one line, one for its deals from filings and one for its deals from lists, wider for more dollars." | It is the rule of the map of 2026-12-14. Several deals between the same two companies would otherwise lie on one curve, one on top of the other |
| C | In scope 9 | "The search of the repository for contact details and keys (`extraction/check.py`) leaves out the map file, whose compressed bytes gave four false e-mail addresses, and `page.check` searches the texts in its tiles instead." | Every other file is searched as before, and the texts of the map are searched opened, which finds what the file really holds |

Criterion 1 names 145 companies with a point, the count on 2026-12-15 before the daily run of that day; on the evening of 2026-12-15 there are 152 of 178.

## New concepts

- **Vector tiles**: the map cut into squares per zoom level, each holding lines and shapes, not pictures. The browser draws them, so the map stays sharp at any zoom.
- **PMTiles**: one file that holds all tiles and an index, read in parts with range requests, so no server program is needed.
- **WebGL**: the browser's interface to the graphics chip, which MapLibre needs to draw.
- **Glyphs**: the letters of a font prepared for WebGL, one file per font and range of characters.
- **ODbL**: the Open Database Licence of OpenStreetMap: free to use and share, with attribution, and copies of the data under the same licence.
