# 020 One look for the towers, a map to zoom, and an intro that explains

Status: done on 2026-12-17 (pull request 17 of `ai-money-wire`). Approved by Q on 2026-12-17 ("Ja, so umsetzen"), as Claude's answer to his six points

## Goal

The towers of Explore look like those of chapter 1, money flows as still lines, the map of Explore can be zoomed and moved, and the intro says what a filing and a deal are, what the colours mean, and that the data grow every filing day.

## Context

After package 019 Q looked at the published page on 2026-12-17 and named six points. Claude agreed with each and proposed how to solve it; Q said "Ja, so umsetzen".

| Q's point | What Claude found |
|---|---|
| The towers of Explore look different from those of "How big?" | Explore shrinks every tower so that the tallest fits with what it pays: a storey is 5 pixels high instead of 13, the band of glass falls away, and the pale part "pays" stands on top |
| The parcels that float between the towers disturb | The cubes of the lines of an opened tower travel without end |
| On the world map one cannot zoom | Dragging turns the map; there is no zoom |
| Explore should start on the world, zooming out of the city | It starts in the city |
| It is unclear what filings and deals are, and what the colours mean | The intro names numbers without saying what they are |
| It should be clearer that the data are daily | Only "Last run" at the top says so |

## In scope

1. **One look.** In Explore the towers of the city have the scale and the look of chapter 1 and show what a company receives. A switch "Receives | Pays" shows instead what it pays, in its own scale. On the maps the same holds, in their scale.
2. **Still lines.** The lines of a pointed or opened tower stand still: thicker for more dollars, with an arrow at the receiver and the dollars written near it. No cube travels. Explore rests whenever nothing moves.
3. **Explore starts on the world.** It begins with the city as chapter 1 shows it; then the camera pulls back and the towers fly to their head offices on the world map. "City" leads back.
4. **Zoom and move.** On the maps the mouse wheel and two fingers zoom, two buttons "+" and "−" too, and dragging moves the map. "World" and "USA" set the view back. The city turns as before.
5. **The intro explains.** The tiles of the filings stand in rows by filing day, with their days written beside them; the last day is marked. Three short lines appear with the animation: what a filing is, which of them report a deal, and when a deal counts, with the six colours of the layers.
6. **Daily.** The top says "Updated every filing day" with the time of the last run.

## Out of scope

- The rules of what counts, which package 019 set.
- The report "All deals".

## Acceptance criteria

1. In Explore's city the height and the look of a tower equal those of chapter 1 at the same size of window.
2. With a tower opened, Explore draws its lines, no cube, and its loop stops.
3. Entering Explore ends on the world map; with reduced motion at once.
4. On the world map the wheel, two fingers and the buttons zoom within limits, and dragging moves the map; in the city dragging still turns it.
5. The intro shows a row of tiles for each filing day, and its lines say what a filing and a deal are and what the colours mean. `page.check` counts the filings of each day again.
6. The tests, the linter and `page.check` pass, and the committed pages are what the build writes from the copy in `data/`. No dollars for the model, no request to the SEC.

## How to check

- `.venv/bin/pytest`, `.venv/bin/ruff check . && .venv/bin/ruff format --check .`
- `node tests/story/test_drawing.js` and `node tests/story/test_page.js`
- `.venv/bin/python -m page.check`
- A walk through the page in Chromium at three sizes and with reduced motion, with screenshots for Q

## Decisions needed

None: Q approved Claude's proposal for each point on 2026-12-17. One point of it differs from his words: the city is not a level of the map's zoom, because it sorts the companies by layer and not by place; "City" stays a button, and the change looks like a zoom.
