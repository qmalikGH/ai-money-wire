# The detailed map: results of package 016

**This map was removed in package 024** ([`specs/024-clean-up.md`](../specs/024-clean-up.md)), with the report it belonged to. The published start page has its own world map and did not link to the report, and the map took most of the 49 MB that both used. The files are in the Git history, last at commit `37adb5b`. This document stays as the record of package 016.

Spec: [`specs/016-detailed-map.md`](../specs/016-detailed-map.md). Built on 2026-12-15.

The start page opens on the page "Map". MapLibre GL JS draws a map of the world from OpenStreetMap data that the site serves itself, and the companies stand at their head offices. The visitor's browser asks no other server for anything.

## What the map shows

- **The basemap**: land, water, coasts, borders of countries (disputed ones dashed), borders of states from zoom 3, motorways and other large roads as far as the file holds them, and the names of seas, countries, states and cities. The colours are those of look B (`page/mapstyle.py`). Names show in English, or as written where they are in the Latin script.
- **The companies**: 152 of the 178 companies in the deals have a seat with a point today (`docs/seats.md`), and each is one circle at it. The area of a circle grows with the dollars that the company receives in the final deals of the selection, the deals that count in the sums. The largest circle has a radius of 24 pixels, the smallest one of 3.5, and a company that receives nothing has the smallest one. On a screen so narrow that the whole world needs less than zoom 1, the circles shrink by up to half.
- **The names of the companies**: the ten that receive the most from the start, the forty that receive the most from zoom 3, all from zoom 5. With a selection of at most 25 companies, all of them.
- **The lines**: none while nothing is selected. With a city, a company or a deal selected, one line for each pair of payer and receiver on the map, and one more where the same pair also has deals of the other source. It is wider for more dollars, amber for a filing and pale grey for a list, with an arrow towards who receives. A line between Asia and America runs across the map, not over the Pacific, so it stays within the view of the world.
- **The sources**: "© OpenStreetMap contributors", linked to OpenStreetMap's copyright page, and "Protomaps", at the bottom left of the map.
- **Without WebGL**, the script draws the flat map of dots of package 015 in its place, and the sources line is hidden, because that map holds no data of OpenStreetMap.

## The map file

`page/site/map/world.pmtiles` is the basemap of Protomaps, cut for this site.

| | |
|---|---|
| Source | `https://build.protomaps.com/20261215.pmtiles`: 140,430,886,525 bytes, basemap version 4.15.2, built with Planetiler 0.10.2 from OpenStreetMap as of 2026-12-15, 04:00 UTC |
| Tool | `go-pmtiles` 1.31.2 (BSD-3), fetched through the Go proxy, which checks it against the checksum database `sum.golang.org`. It is not part of the project |
| Command | `go-pmtiles extract https://build.protomaps.com/20261215.pmtiles world.pmtiles --maxzoom=6` |
| Result | 45,193,337 bytes; 5,461 squares of the map in 2,894 different tiles, compressed with gzip |
| SHA-256 | `375198e5568b70ff781d1164049772640cb790d6e46d59941f3830a6f02c0e97` |

The rule of decision 2, set before the measurement: the deepest zoom at which the file is at most 90 MB. `go-pmtiles extract --dry-run` reported, for the whole world:

| Deepest zoom | Size of the file |
|---|---|
| 5 | 15 MB |
| 6 | 45 MB |
| 7 | 191 MB |
| 8 | 566 MB |

So the file ends at zoom 6: countries, states, cities and large roads, no streets inside a city. Closer in, MapLibre enlarges zoom 6, up to zoom 10. The file is below the 50 MB above which GitHub warns. Each new version of it stays in the history of git, so it is replaced rarely and never by the daily run.

The file holds eight layers: `boundaries`, `earth`, `landcover`, `landuse`, `places`, `pois`, `roads` and `water`. The style draws six of them; `landuse` and `pois` (places of interest, such as parks and stations) stay undrawn. Its texts are the names of places, roads, waters and the like, in many languages, and the metadata of the file. Some places and roads are named after people; they are names of places, not data about people. `python -m page.check` reads the 67,843 texts out of the tiles and finds no e-mail address, no telephone number and no key (below, "How it was checked").

## The library

| File in `page/site/vendor/` | From | Licence |
|---|---|---|
| `maplibre-gl-csp.js`, `maplibre-gl-csp-worker.js` | the npm package `maplibre-gl` 5.24.2, `dist/` | BSD-3-Clause |
| `pmtiles.js` | the npm package `pmtiles` 4.5.0, `dist/` | BSD-3-Clause; it holds fflate 0.8.2, under MIT |

MapLibre 6 ships only ES modules, which the rules of the script forbid (`import`), so the page uses version 5, which is still maintained. The CSP build of MapLibre runs its helper (a web worker) from a file of the site, so the policy needs no `blob:` and no `unsafe-eval`. The npm packages were checked against the checksums that the npm registry lists for them, and every file in `page/site/vendor/` and `page/site/map/` is byte for byte its source, except two: `map/world.pmtiles` is the cut of the basemap described above, and `map/NOTICE.txt` was written for this site. `page/vendor.csv` lists each with its source, version, licence and SHA-256.

## The letters of the names

MapLibre draws the names on the map from glyph files, not from the fonts of the device. The site serves Noto Sans Regular (seas, states, cities) and Noto Sans Medium (countries and the companies) from the repository `protomaps/basemaps-assets`, commit `028c18f`, under the SIL Open Font License, in five ranges of 256 characters:

| Range | Needed for, among the names on the map |
|---|---|
| 0–255 | the Latin letters, digits and signs, and é, ü and the like |
| 256–511 | letters such as ā, č, ł, ş (Latvian, Czech, Polish, Turkish) |
| 512–767 | ș and ț (Romanian) |
| 7680–7935 | letters such as ạ, ế (Vietnamese) |
| 8192–8447 | the dash – and the apostrophe ’ |

They were found by reading every name that the style can show out of the map file: 4,248 different names of the layers `places` and `water`, and each in capitals. Without any one of the five ranges, letters are missing (`tests/test_map.py`). The names of the companies need only the first range today.

A name with a letter outside these ranges still shows. Tried on 2026-12-15 with a Cyrillic name: MapLibre asks the site once for the missing range, gets "not found", writes a warning in the console and draws those letters with a font of the device. Chinese, Japanese and Korean letters it always draws with a font of the device. So no check stops the daily run for the name of a new company.

## The policy

The Content Security Policy of the start page is:

`default-src 'none'; script-src 'self'; worker-src 'self'; connect-src 'self'; style-src '<hash of its style>'; img-src 'self'; base-uri 'none'; form-action 'none'`

Package 016 adds `worker-src 'self'`, for the helper of MapLibre, and `connect-src 'self'`, for the parts of the map file and the glyph files, both from the site's own address. Chromium showed no other missing part: no violation of the policy while the page loads, zooms into New York and moves. Nothing else was added.

The page runs three scripts of the site, in this order: `vendor/maplibre-gl-csp.js`, `vendor/pmtiles.js` and its own `dashboard.js`. `python -m page.check` allows these and no other, checks the policy, keeps the word check of spec 015 for `dashboard.js` (no `fetch`, no `import`, no address and the rest), and pins the two scripts of the library by their checksums. The style hands MapLibre two addresses, both relative: `pmtiles://map/world.pmtiles`, which pmtiles reads from the site, and `map/fonts/{fontstack}/{range}.pbf`. The first is the one address in the data block of the page, and a test allows it and nothing else.

## Privacy

When the map opens, and while one moves or zooms it, the browser asks the site for parts of `world.pmtiles` (range requests, answered with 206) and for glyph files. GitHub sees these requests like any other request for a page of the site. The privacy notice says so since 2026-12-15 (`page/privacy.py`).

The search of the repository for e-mail addresses, telephone numbers and keys (`extraction/check.py`, used by several check programs) read the map file as text and found four "e-mail addresses" of seven letters in its compressed bytes. The tiles, opened, hold none: they are chance patterns in compressed data. Since package 016 that search leaves out this one file, and says so in its line, and `page.check` searches the texts in its tiles instead, with `page/maptiles.py`, a reader of PMTiles and vector tiles with Python's standard library. Every other file is searched as before.

## What it costs a visitor

Measured in Chromium against the site served on this machine, which does not compress:

| | Screen of 1440 by 900 | Phone, 390 by 844 |
|---|---|---|
| The page, its script and the library, as files | 2.3 MB | 2.3 MB |
| The same, compressed with gzip as GitHub Pages sends such files | 0.52 MB | 0.52 MB |
| Parts of the map file at the start | 0.23 MB | 0.08 MB |
| Glyph files at the start | 0.15 MB | 0.15 MB |
| More on a zoom into New York | 1.2 MB | 0.7 MB |

## How it was checked

- `tests/test_map.py`: the reader of the map file on small hand-made tiles; the map file ends at zoom 6, names OpenStreetMap in its metadata and holds every layer that the style draws; every address of the style is a file of the site; the letters of every name are in the five ranges; the scripts that the page runs are those that the check allows and `page/vendor.csv` lists; every company with a point has its place on both maps; and the checks below find a changed, unlisted, missing or misplaced file, a map file that is too large, a page or a notice without the source, and a contact detail or a key in the texts of the map, without saying what they found.
- `tests/test_dashboard.py`: the policy exactly, the order of the scripts, a script of the library that is moved, doubled or replaced, and the one address of the data block.
- `python -m page.check`, new or changed lines: `015-7` the scripts and the policy of the start page (016-5, 016-6); `016-4` the 20 files of `page/vendor.csv` and the size of the map file; `016-8` the link to OpenStreetMap on the page, the licence in `map/NOTICE.txt` and its text in `map/ODbL-1.0.txt`; `9` no e-mail address, telephone number or key in the 67,843 texts of the map file.
- In Chromium (Playwright) at 1440 by 900: the page opens on "Map", MapLibre draws it, 54 requests and none to another address, no error and no violation of the policy. Four requests for parts of the map file were cancelled by MapLibre itself while the map moved, as it does with parts it no longer needs. New York through the list of cities, Oracle through its detail and "Show only its deals". At 390 by 844 the whole world fits. With WebGL switched off: the flat map of dots, four requests, no error.

## After the merge

Pull request 13 of `ai-money-wire` was merged on 2026-12-15 at 20:50 UTC, and the workflow "Page" published it.

- A range request for the first 100 bytes of the published `world.pmtiles`, without `Accept-Encoding` or with `identity`, answers with 206, uncompressed, with the length of the file (45,193,337 bytes) and the bytes of the committed file; so does a range in the middle of the file. Asked with `Accept-Encoding: gzip`, GitHub compresses the file (`content-encoding: gzip`, `vary: Accept-Encoding`), and the range is one of the compressed file, 45,189,341 bytes long, whose bytes are not those of the map file. A browser asks for a range with `identity`, as the Fetch standard requires; pmtiles would fail on compressed bytes.
- In Chromium (Playwright), at 1440 by 900 and as a phone at 390 by 844: the published start page opens on the map, MapLibre draws it, no request goes to another address, and every part of the map file comes with 206 and uncompressed; Chromium asked for each with `Accept-Encoding: identity`. A click on New York zooms in and draws its lines. The console showed no error; on the computer it showed four warnings of the graphics driver of a browser without a screen ("GPU stall due to ReadPixels"), which a local copy of the site shows as well.
- Q looked at the published map in Opera, a browser built on Chromium, on 2026-12-15 and found it good. He did not look on his phone: the view on the iPhone, he said, does not interest him.

## Screenshots

[`docs/design/016-map.jpg`](design/016-map.jpg), [`016-new-york.jpg`](design/016-new-york.jpg), [`016-oracle.jpg`](design/016-oracle.jpg), [`016-phone.jpg`](design/016-phone.jpg) and [`016-without-webgl.jpg`](design/016-without-webgl.jpg), shown in [`docs/design.md`](design.md).

## Licences

| Files | Licence | Where it lies |
|---|---|---|
| `page/site/map/world.pmtiles` | Open Database License 1.0 (OpenStreetMap); Natural Earth, at the smallest zooms, is in the public domain | `page/site/map/ODbL-1.0.txt`, from the SPDX licence list (`spdx/license-list-data`), because this session's network does not reach opendatacommons.org; `page/site/map/NOTICE.txt` names both |
| `page/site/map/fonts/` | SIL Open Font License 1.1 | `page/site/map/fonts/OFL.txt` |
| `page/site/vendor/` | BSD-3-Clause (MapLibre, pmtiles), MIT (fflate) | the three licence files beside them |

These are exceptions to the MIT licence of the project, like the copies under CC BY 4.0 (`README.md`, "Licence").

## Open

- Safari, Firefox and phones with weak WebGL are not checked in a cloud session. A browser that asked for a range of the map file with `gzip` would get compressed bytes from GitHub, and the map would show the circles without the land ("After the merge").
- Where names are close, as in New York and Boston, the names of companies and of places can overlap a little. A matter for package 017.
- The layers `landuse` and `pois` are in the file but not drawn. Without them it would be smaller; leaving them out needs another tool, such as tippecanoe, and Q's yes.
- On a phone, the circles of the American West Coast lie on each other in the view of the world, and a name at the edge of the map can be cut. Zooming in separates them.
