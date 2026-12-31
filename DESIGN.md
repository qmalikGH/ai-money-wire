---
version: alpha
name: AI Money Wire
description: A white page on which money is a thing you can count. Every company is a tower of coloured blocks in an isometric city, one storey is 20 billion dollars, and the same towers walk from the city into a ranking and back. One sentence per chapter, one number per tower, no legend.
colors:
  canvas: "#ffffff"
  ink: "#17131f"
  muted: "#6d6a76"
  muted-large: "#85828e"
  hairline: "#e1e2e8"
  underline: "#b9bcc8"
  hover: "#f3f4f7"
  ground: "#f3f4f7"
  ground-strong: "#e6e8ee"
  tower-off: "#c9ccd4"
  step: "#ff5a36"
  focus: "#2b66ff"
  button: "#17131f"
  button-hover: "#3a3547"
  on-button: "#ffffff"
  layer-models: "#ff5a36"
  layer-cloud: "#2b66ff"
  layer-data-centres: "#00b489"
  layer-money: "#ffbf1f"
  layer-chips: "#7b3ff2"
  layer-power: "#e0489b"
  layer-other: "#8d93a3"
  text-models: "#ca4a31"
  text-cloud: "#2755d2"
  text-data-centres: "#078469"
  text-money: "#926e1f"
  text-chips: "#6736c8"
  text-power: "#b83d82"
  text-other: "#717483"
typography:
  number-hero: { fontFamily: Inter, fontSize: 128px, fontWeight: 700, lineHeight: 0.98, letterSpacing: -0.065em }
  sentence: { fontFamily: Inter, fontSize: 56px, fontWeight: 400, lineHeight: 1.04, letterSpacing: -0.04em }
  card-title: { fontFamily: Inter, fontSize: 34px, fontWeight: 400, lineHeight: 1.12, letterSpacing: -0.04em }
  tower-number: { fontFamily: Inter, fontSize: 26px, fontWeight: 700, lineHeight: 1 }
  small-line: { fontFamily: Inter, fontSize: 17px, fontWeight: 400, lineHeight: 1.45 }
  body: { fontFamily: Inter, fontSize: 15px, fontWeight: 400, lineHeight: 1.45 }
  tower-name: { fontFamily: Inter, fontSize: 14px, fontWeight: 600, lineHeight: 1.2 }
  caption: { fontFamily: Inter, fontSize: 13px, fontWeight: 400, lineHeight: 1.45 }
rounded:
  none: 0px
spacing:
  page-x: 44px
  page-x-phone: 16px
  card: 20px
  gap: 24px
  control: 44px
components:
  button-next: { backgroundColor: "{colors.button}", textColor: "{colors.on-button}", typography: "{typography.body}", rounded: "{rounded.none}", height: 48px, padding: 24px }
  button-next-hover: { backgroundColor: "{colors.button-hover}", textColor: "{colors.on-button}" }
  switch: { backgroundColor: "{colors.canvas}", textColor: "{colors.ink}", rounded: "{rounded.none}", height: 44px, padding: 18px }
  switch-on: { backgroundColor: "{colors.ink}", textColor: "{colors.on-button}" }
  step: { textColor: "{colors.muted}", typography: "{typography.body}", height: 40px }
  step-on: { textColor: "{colors.ink}" }
  card: { backgroundColor: "{colors.canvas}", textColor: "{colors.ink}", rounded: "{rounded.none}", padding: "{spacing.card}" }
---

# AI Money Wire: how it looks and moves

This file is ours. It describes the story page, the start page from 2026-12-17 to 12-19. Since then a visitor sees the start page of `portfolio/`, which shows the "Explore" of this page in a frame, with colours and changes of its own (`portfolio/explorer.py`); so the code described here stays in use. Q approved the story page as a prototype on 2026-12-16 (spec 018). The file describes it and the code that draws it: `page/story.py` writes the page and its style, `page/story_data.py` its data, and `page/site/story.js` draws it. Where this file and the code differ, the code is right: say so and correct this file. The report of the earlier start page, `page/site/report.html`, keeps its own look (`docs/design.md`).

## Overview

The page answers one question in six chapters: who pays for the AI boom? An intro before them says what the project does, and a seventh chapter how its numbers were made (spec 019). It should feel like a model on a white table. It is bright, crisp and three-dimensional, and it is quiet as soon as there is something to compare.

Three ideas carry it:

1. **Money is blocks.** A tower is a company, its height is dollars, one storey is 20 billion dollars.
2. **The objects stay the same.** The towers of the city become the bars of the ranking. Nothing fades out to be replaced by a chart.
3. **Movement when something changes, stillness when you compare.**

It is not a dashboard. It has no panels side by side, no tiles with figures, no grid of charts.

## Colors

- The ground is always white. There is no dark mode and no coloured background.
- Six layer colours carry all meaning: models, cloud, data centres, money, chips, power. A company keeps the colour of its layer in every chapter. Never use these colours for anything else, with two exceptions: `step` marks the current chapter, `focus` marks the keyboard focus.
- The right face of a block is a deeper tone of its own colour, the left face lies between, the top is lighter. A wall never turns brown or grey, and there is no gradient.
- What is not meant turns `tower-off` grey. What was taken away stays as a pale outline in its layer colour. In Explore a tower shows what its company receives, or with the switch "Pays" what it pays, never both in one tower (spec 020).
- Text never uses a layer colour directly. The `text-*` tones reach 4.5:1 on white. `muted-large` is only for text of 24px and more.

## Typography

One typeface, Inter, with tight letter spacing in large sizes. The font comes from a file of the site, never from another server.

- One sentence per chapter in `sentence`. Company names in it are bold and in the text tone of their layer.
- The sizes above are the largest ones. They shrink with the width and the height of the window (`clamp` in the style of `page/story.py`).
- Numbers on towers are always exact and always at the tower: "$161.2 bn". No axis, no grid lines.
- Sentence case everywhere. No uppercase labels, no monospaced font.

## Layout

- One screen, no scrolling in the chapters. Only a list inside a card scrolls.
- Top: the name, which leads to the intro, the steps, the last run with the new deals of its day, which leads to chapter 7, and "Legal" with the legal notice and the privacy notice. The last run says that the data grow: "Updated every filing day: 17 Dec, 18:31 UTC, 335 filings read, 12 new" from 1760 pixels (from 1890 on a day with nothing new, whose line is longer), "Updated 17 Dec, 12 new" below (spec 020). Bottom right: the one dark button that leads on.
- Nine towers in a row on a wide screen, five on a phone; the rest is one line of text that opens a list.
- The sentence stands where no tower is tall.
- The intro explains, as the chapters do not (spec 020). Under the question and its sentence come three short lines, each with its swatch: what a filing is, which of them report a deal, and when a deal counts, with the six layers and their colours. Its picture stands right of them on a wide window and below them on a phone. Its tiles lie in one row for each filing day, the oldest at the back; the first day is written beside its row, the last one with its filings ("16 Dec: 335 filings") and framed.
- Explore is the free part after the story. It is the only place with a side card, a legend of the layers, a switch "Receives | Pays", and on its maps the two buttons "+" and "−". The card ends with the link "All deals", which led to the report until it was removed (spec 024).

## Elevation & Depth

Depth comes from the isometric drawing alone: three faces, a slab under each tower, a flat shadow on the ground that stays when a tower rises. No `box-shadow`, no blur, no glass on the interface.

- City: seen at 45 degrees, tilt 0.5. Ranking: still 45 degrees, tilt 0.3, with the row where x + y is constant, so that all towers share one baseline. Never turn a ranking to a flat front.
- It is a parallel projection. Equal dollars are equal pixels within one chapter, at every place. Explore's city has the scale of chapter 1, so its towers are the same; "Pays" gives the largest payer the height of the largest receiver. The maps have a smaller scale of their own (spec 020).

## Shapes

Square corners everywhere, lines of 1px in ink around cards and switches. Every tower has the same plain facade, whatever its layer: a band of glass along each storey and a plain roof, a field behind a narrow edge. The layer is told by its colour alone. The facade is drawn only where it is large enough to be read; where a storey is lower than 9 pixels, a line marks every $100 bn instead of every $20 bn, so that the walls do not turn into stripes. The ground has plain slabs, no tiles at random (spec 019).

## Components

- **Steps:** text with a 3px line below. The current step is bold and its line is `step`. Below 1440 pixels the other steps show only their number.
- **Next:** the only filled button. It names where it leads: "Next: Who pays?". In the intro it reads "Start".
- **Switch:** two or more square buttons side by side, the chosen one is ink with white text.
- **Card:** opens on a click on a tower or on a line of text, white with a 1px ink line and a cross to close it. One title, then one row per deal: amount, all names, date, link to the source.
- **Opened tower:** rises with a spring and comes apart into its deals, with the amounts beside it. The others turn grey.
- **Lines of money (Explore):** only those of a tower that is pointed at or opened, or of an opened layer or country, the eight largest. Each is an arc from roof to roof in the payer's colour that stands still, thicker for more dollars, with an arrow on the receiver's roof and its dollars written near there where they cover no name (spec 020).

## Motion

- Flight from the city to a ranking: about 1.35 s, ease in and out. Numbers and sentence appear only after landing.
- Blocks that fall or fly are the size of their dollars. A block never appears as decoration.
- The intro plays once, about four seconds, and then stands still.
- The loop stops when everything has landed, in Explore too, also with a tower opened. Nothing idles, blinks or pulses.
- Explore begins in the city as chapter 1 shows it; after 0.9 s the camera pulls back and the towers fly to their head offices on the world map. "City" leads back; the city sorts by layer, not by place, so it is no level of the map's zoom (spec 020).
- A drag turns the city. On a map it moves the map, and the wheel, two fingers and "+" and "−" zoom it, from 1 to 6 times, the wheel and the fingers towards the point between them. Zoomed in, a tower grows by the root of the zoom only, so it stays slender, and more names show. Every view button sets the zoom and the move back (spec 020).
- The three lines of the intro come one after the other with its picture: with the tiles, when the marked ones turn dark, when the deals rise.
- With `prefers-reduced-motion` everything jumps to its end state.

## Do's and Don'ts

- Do say one thing per chapter, as a fact that the data carries. Don't judge and don't forecast.
- Do let sentences and numbers follow from the data of the day. Don't write a name or a number into the code.
- Do say what is missing in one short line ("What their own customers pay them is not in this data").
- Do show all names of an investment round. Don't rank investors: the data gives a round to its first name only.
- Don't add a legend, an explaining box, a tooltip with prose or a second sentence to a chapter. The intro explains, and Explore has its legend.
- Don't write "live": the data is checked twice a day. Say "Updated every filing day" with the last run instead.
- Don't use gradients, rounded cards, shadows on the interface, emojis or stock icons.
- Don't compare heights across chapters: each has its own zoom, only the storey stays 20 billion dollars.
