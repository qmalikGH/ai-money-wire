"""The story page: who pays for the AI boom, in six chapters and a free part (spec 018).

It was the start page until 2026-12-19. Since then the published start page is
built by portfolio/build.py, which takes its data and its 3D explorer from the
page written here and from page/site/story.js, and stands in its place on the
web. So both files must stay (spec 024), though no visitor sees this page.

page.build writes it into page/site/index.html. Its look, its motion, its
sentences and the order of its chapters are those of the prototype that Q
approved on 2026-12-16. DESIGN.md describes them.

The page holds its data as one block of JSON (page/story_data.py) and its
style as one block. The script page/site/story.js draws the towers on a canvas
and writes every word that depends on the data. So nothing from the data
stands in the HTML that is written here, only in the block of JSON, in which
"<" is written as \\u003c.

The script sends nothing and stores nothing in the browser: a Content Security
Policy in the page tells the browser so. The page has no helper and no
connection. It may load one font, Inter, from the site itself
(page/vendor.csv).

The markup and the style are those of the prototype, rule by rule and in its
order, because later rules win over earlier ones. What was added to it is
marked: the legal notice and the privacy notice under "Legal", the link to the
report, the text for a visitor without a script, and the one font file. The
report is gone since spec 024; its link leads to the small page at its address,
and the published start page does not carry it (portfolio/explorer.py).
"""

from html import escape

from page.common import json_block, style_hash
from page.frame import (
    FILINGS_PAGE,
    LEGAL_PAGE,
    METHOD,
    NAME,
    PRIVACY_PAGE,
    REPORT_PAGE,
    REPOSITORY,
    SITE,
    link,
)

SCRIPT = "story.js"
# The picture of a shared link and the icon of the tab, files of the site (spec 019)
PREVIEW = "preview.png"
ICON = "icon.svg"
DESCRIPTION = (
    "Every filing day a program reads companies' filings at the SEC and shows who "
    "committed how much money to whom in the AI boom, with a link to each source."
)
DATA_ID = "story-data"
FONT = "fonts/inter-latin.woff2"
HEADING = "who pays for the AI boom?"

# The steps at the top: the place of each chapter in the script (PATH in
# story.js), its number and its question. Chapter 2 has two places, 1 for the
# investments and 2 for the orders; its step leads to the first
STEPS = [
    (0, "1", "How big?"),
    (1, "2", "Who gets it?"),
    (3, "3", "Who is new?"),
    (4, "4", "Who pays?"),
    (5, "5", "Who funds them?"),
    (6, "6", "Who depends on them?"),
    (7, "7", "How do we know?"),
    (8, "", "Explore"),
]
# The three views of Explore
VIEWS = [("city", "City"), ("world", "World"), ("usa", "USA")]
# What the towers of Explore show, and the two buttons that zoom a map (spec 020)
MEASURES = [("rec", "Receives"), ("pay", "Pays")]
ZOOMS = [("in", "+", "Zoom in"), ("out", "\u2212", "Zoom out")]


def policy(style: str) -> str:
    """The Content Security Policy of the start page (spec 018, criterion 5).

    The script, the font and pictures only from the site's own address, the
    one style block of the page, and no form, no base address and no
    connection.
    """
    return "; ".join(
        [
            "default-src 'none'",
            "script-src 'self'",
            f"style-src '{style_hash(style)}'",
            "font-src 'self'",
            "img-src 'self'",
            "base-uri 'none'",
            "form-action 'none'",
        ]
    )


def top_part() -> list[str]:
    """The name, the buttons that open the three dialogs, and the steps. The
    script writes the last run into the first button."""
    steps = [
        f'<button data-go-to="{place}">'
        + (f"<em>{number}</em>" if number else "")
        + f"<span>{question}</span></button>"
        for place, number, question in STEPS
    ]
    return [
        "<header>",
        # Spec 019: the name leads to the intro, the last run to chapter 7, where the
        # sources stand
        f'<button id="home">{escape(NAME)}</button>',
        '<button id="asof"></button>',
        # New: the prototype had no way to the two notices
        '<button id="law">Legal</button>',
        "</header>",
        '<nav id="steps" aria-label="Chapters">',
        *steps,
        "</nav>",
    ]


def chapter_part() -> list[str]:
    """The places into which the script writes the words of the chapters."""
    return [
        '<div id="switch" role="group" aria-label="What to rank">',
        '<button data-g="inv"></button>',
        '<button data-g="ord"></button>',
        "</div>",
        '<div id="cut" role="group" aria-label="Switch a payer off"></div>',
        '<section id="tale">',
        (
            '<button id="shut" hidden aria-label="Back to the ranking" '
            'title="Back to the ranking">&#215;</button>'
        ),
        '<h1 id="say" aria-live="polite"></h1>',
        '<div id="under"></div>',
        # Chapter 7 shows these ways on (spec 019). They stand here, because the
        # script may hold no address
        (
            '<p id="ways" hidden>'
            f"{link(METHOD, 'How the filings are read')} "
            f"{link(REPOSITORY, 'The code')} "
            f"{link(REPORT_PAGE, 'All deals')}</p>"
        ),
        "</section>",
    ]


def explore_part() -> list[str]:
    """The views, the switch of what the towers show, the zoom of a map, the
    legend and the card of Explore. The script fills the legend, the hint and
    the card; the card ends with the link to the report."""
    return [
        '<nav id="views" aria-label="View">',
        *(f'<button data-view="{view}">{name}</button>' for view, name in VIEWS),
        "</nav>",
        # Spec 020: the towers show what a company receives or what it pays, and a
        # map zooms; the class "map" of the stage shows the zoom
        '<div id="tools">',
        '<div id="measure" role="group" aria-label="What the towers show">',
        *(f'<button data-measure="{key}">{name}</button>' for key, name in MEASURES),
        "</div>",
        '<div id="zoom" role="group" aria-label="Zoom">',
        *(
            f'<button data-zoom="{key}" aria-label="{label}">{sign}</button>'
            for key, sign, label in ZOOMS
        ),
        "</div>",
        "</div>",
        '<div class="legend" id="legend"></div>',
        '<div class="foot"><p id="hint"></p></div>',
        '<aside id="card"></aside>',
    ]


def ranking_part() -> list[str]:
    """The buttons over the towers, the lists of what is not shown, and the
    button that leads on."""
    return [
        '<ol id="rank" aria-label="The ranking"></ol>',
        '<div id="more"><button id="rest"></button><button id="off"></button></div>',
        '<button id="next"></button>',
    ]


def dialogs_part() -> list[str]:
    """The newest deals, and the two notices. The sources stand in chapter 7
    since spec 019."""
    return [
        '<dialog id="news" aria-label="Newest deals">',
        "<h2>Newest deals</h2>",
        (
            "<p>New filings are checked twice a day. The towers count a deal once "
            "it is final, names both sides and states dollars.</p>"
        ),
        '<ul id="newest"></ul>',
        '<button class="done">Close</button>',
        "</dialog>",
        # New: the prototype had no way to the two notices
        '<dialog id="legal" aria-label="Legal">',
        "<h2>Legal</h2>",
        "<ul>",
        f"<li>{link(LEGAL_PAGE, 'Legal notice')}</li>",
        f"<li>{link(PRIVACY_PAGE, 'Privacy notice')}</li>",
        "</ul>",
        "<p>Nothing here is investment advice.</p>",
        '<button class="done">Close</button>',
        "</dialog>",
    ]


def without_script() -> str:
    """What a visitor reads whose browser runs no script. The report needs one
    too, so the text also names the page of all filings, which does not."""
    return (
        "<noscript><p>This page and the report of "
        f"{link(REPORT_PAGE, 'all deals')} are drawn by a script, which your "
        "browser does not run. Without one you can read "
        f"{link(FILINGS_PAGE, 'all filings')}, the "
        f"{link(LEGAL_PAGE, 'legal notice')} and the "
        f"{link(PRIVACY_PAGE, 'privacy notice')}.</p></noscript>"
    )


def story_page(data: dict) -> str:
    """The whole page. "data" is what page.story_data makes of the store."""
    lines = [
        "<!DOCTYPE html>",
        # Said in the file itself, since it looks like the start page (spec 024)
        (
            "<!-- Not the published start page, but its source: portfolio/build.py "
            "reads the data and the explorer from here -->"
        ),
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<meta http-equiv="Content-Security-Policy" content="{escape(policy(STYLE), quote=False)}">',
        f"<title>{escape(NAME)}: {escape(HEADING)}</title>",
        # What a shared link shows, and the icon of the tab (spec 019). The picture
        # holds no number, so it never goes out of date
        f'<meta name="description" content="{escape(DESCRIPTION)}">',
        f'<meta property="og:title" content="{escape(NAME)}: {escape(HEADING)}">',
        f'<meta property="og:description" content="{escape(DESCRIPTION)}">',
        f'<meta property="og:image" content="{SITE}{PREVIEW}">',
        '<meta property="og:type" content="website">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<link rel="icon" href="{ICON}" type="image/svg+xml">',
        f"<style>{STYLE}</style>",
        "</head>",
        "<body>",
        '<main id="stage" class="story c1">',
        (
            '<canvas id="city" tabindex="0" role="img" aria-label="Each tower is '
            'a company, as tall as the dollars in its final deals."></canvas>'
        ),
        *top_part(),
        *chapter_part(),
        *explore_part(),
        *ranking_part(),
        *dialogs_part(),
        without_script(),
        "</main>",
        f'<script type="application/json" id="{DATA_ID}">{json_block(data)}</script>',
        f'<script src="{SCRIPT}"></script>',
        "</body>",
        "</html>",
    ]
    return "\n".join(lines) + "\n"


# The look, from the prototype. One rule per line, in the order of the
# prototype: a later rule wins over an earlier one of the same weight. The font
# comes first, from a file of the site, and the last part holds what was added
STYLE = """
/* The font, one file of the site for every weight */
@font-face { font-family: Inter; font-style: normal; font-weight: 400 700; font-display: swap; src: url(fonts/inter-latin.woff2) format("woff2"); }

/* The colours, the text and the focus of the whole page */
:root { color-scheme: light; --ink: #17131f; --mute: #6d6a76; --line: #e1e2e8; }
* { box-sizing: border-box; min-width: 0; }
body { margin: 0; background: #fff; color: var(--ink); font: 15px/1.45 Inter, system-ui, sans-serif; overflow-x: clip; }
button, select { font: inherit; color: inherit; }
:focus-visible { outline: 3px solid #2b66ff; outline-offset: 2px; }

/* The stage: one screen, the canvas behind everything, the header over it */
#stage { position: relative; height: 100vh; min-height: 560px; overflow: hidden; }
canvas { position: absolute; inset: 0; width: 100%; height: 100%; cursor: grab; touch-action: pan-y; }
canvas.drag { cursor: grabbing; }
canvas.hot { cursor: pointer; }
header { position: absolute; left: clamp(16px, 3vw, 44px); right: clamp(16px, 3vw, 44px); top: 0; height: 72px; display: flex; align-items: center; gap: 14px; z-index: 3; white-space: nowrap; }
header #home { font-weight: 700; margin-right: auto; font-size: 15px; text-decoration: none; color: var(--ink); }
header .near2 { display: none; }
header button { background: none; border: 0; padding: 8px 0; font-size: 13px; cursor: pointer; text-decoration: underline; text-decoration-color: #b9bcc8; text-underline-offset: 3px; }

/* The steps: the chapters at the top */
#steps { position: absolute; left: calc(clamp(16px, 3vw, 44px) + 122px); top: 16px; display: flex; z-index: 4; }
#steps em { font-style: normal; margin-right: .35em; }
#steps button { border: 0; border-bottom: 3px solid var(--line); background: none; height: 40px; padding: 0 clamp(6px, .62vw, 14px); font-size: clamp(14px, 1.04vw, 15px); cursor: pointer; color: var(--mute); white-space: nowrap; }
#steps button:hover { color: var(--ink); }
#steps [aria-current=step] { color: var(--ink); font-weight: 700; border-color: #ff5a36; }
#steps .done { border-color: #ff5a36; }

/* The three views of Explore */
#views { position: absolute; right: clamp(16px, 3vw, 44px); top: 72px; display: flex; border: 1px solid var(--ink); background: #fff; z-index: 3; }
#views button { border: 0; background: none; height: 40px; padding: 0 16px; cursor: pointer; }
#views button + button { border-left: 1px solid var(--ink); }
#views button:hover { background: #f3f4f7; }
#views [aria-pressed=true], #views [aria-pressed=true]:hover { background: var(--ink); color: #fff; }

/* The sentence of a chapter, and the small line under it */
#tale { position: absolute; left: clamp(16px, 3vw, 44px); right: 24px; top: 72px; pointer-events: none; z-index: 2; }
#tale button, #tale a, #tale ul { pointer-events: auto; }
.map #tale { background: linear-gradient(#fff 80%, #fff0); left: 0; right: 0; padding-left: clamp(16px, 3vw, 44px); top: 0; padding-top: 72px; }
h1 { font-weight: 400; font-size: clamp(30px, min(4vw, 6.2vh), 58px); line-height: 1.04; letter-spacing: -.04em; margin: 8px 0 0; text-wrap: balance; }
h1 i { display: block; font-style: normal; color: #85828e; }
h1 b { font-weight: 600; }
.c2 h1 { font-size: clamp(26px, min(3.7vw, 6.2vh), 56px); margin-top: 20px; }
.c2 h1.mid { font-size: clamp(22px, min(2.3vw, 4.2vh), 34px); margin-top: 14px; line-height: 1.12; }
h1.one span:first-child { display: block; font-size: clamp(20px, min(2.4vw, 4vh), 34px); letter-spacing: -.03em; }
h1.one strong { display: block; font-size: clamp(50px, min(8.4vw, 14vh), 128px); letter-spacing: -.065em; line-height: .98; font-variant-numeric: tabular-nums; margin-left: -.04em; }

/* The words come after the towers have landed */
@media (prefers-reduced-motion: no-preference) {
  .fresh #cut { animation: fresh .5s 1.5s both; }
  .arrive #tale, .arrive #switch, .arrive #more { animation: arrive .5s 1.45s both; }
  .late #tale, .late #more { animation: late .5s 3s both; }
  .fresh #tale, .fresh #more { animation: fresh .5s 1.5s both; }
}
@keyframes arrive {
  from { opacity: 0; transform: translateY(8px); }
}
@keyframes late {
  from { opacity: 0; transform: translateY(8px); }
}
@keyframes fresh {
  from { opacity: 0; transform: translateY(8px); }
}
#under p { margin: 10px 0 0; color: var(--mute); font-size: 17px; }

/* The intro and chapter 7 (spec 019): the question large, then a few short lines; in chapter 7 the
   lines keep to the left, where its three towers leave room. Spec 020: the three lines of the intro
   come with its picture, one after the other, and the last names the colours of the six layers */
h1.intro { font-size: clamp(34px, min(5vw, 8vh), 72px); }
.c7 #under, #ways { pointer-events: auto; }
.c0 #under .line { display: grid; grid-template-columns: 20px 1fr; gap: 8px; align-items: start; margin: 8px 0 0; font-size: 15px; color: var(--ink); max-width: 34em; }
.c0 .line .sw { margin-top: 5px; }
.c0 .layers { display: flex; flex-wrap: wrap; gap: 4px 14px; margin: 6px 0 0 28px; font-size: 13px; max-width: 34em; }
.c0 .layers span { display: flex; gap: 6px; align-items: center; }
@media (prefers-reduced-motion: no-preference) {
  .c0 .l1 { animation: arrive .5s .3s both; }
  .c0 .l2 { animation: arrive .5s 1.5s both; }
  .c0 .l3 { animation: arrive .5s 2.4s both; }
}
.c7 #under, .c7 h1 { max-width: min(44em, 40vw); }
.c7 #under p { font-size: 15px; }
.c7 #under .credits { font-size: 13px; }
.c7 #under button { background: none; border: 0; padding: 0; font: inherit; color: var(--ink); cursor: pointer; text-decoration: underline; text-decoration-color: #b9bcc8; text-underline-offset: 3px; }
#ways { margin: 14px 0 0; display: flex; gap: 18px; font-size: 15px; }
#ways[hidden] { display: none; }
#ways a, #under a { color: var(--ink); text-decoration-color: #b9bcc8; text-underline-offset: 3px; }

/* Chapter 2: investments or orders */
#switch { display: none; position: absolute; top: 72px; left: 44px; z-index: 3; }
.c2 #switch { display: inline-flex; border: 1px solid var(--ink); background: #fff; }
#switch button { border: 0; background: none; height: 44px; padding: 0 18px; cursor: pointer; font-weight: 600; }
#switch button span { font-weight: 400; margin-left: 6px; }
#switch button:hover { background: #f3f4f7; }
#switch [aria-pressed=true], #switch [aria-pressed=true]:hover { background: var(--ink); color: #fff; }

/* The card of an opened tower or of a list, with one row per deal */
.c2 #tale { top: 118px; display: flex; flex-direction: column; align-items: flex-start; }
.open #tale { top: 124px; background: #fff; border: 1px solid var(--ink); padding: 0 20px; pointer-events: auto; z-index: 4; }
.open h1 { padding-right: 36px; }
.c2 #under { min-height: 0; width: 100%; display: flex; flex-direction: column; align-items: flex-start; }
#under ul { width: 100%; overflow: hidden auto; margin: 12px 0 8px; border-top: 1px solid var(--line); }
#under li:last-child { border-bottom: 0; }
#under li { display: grid; grid-template-columns: minmax(110px, max-content) 1fr auto; gap: 2px 16px; align-items: baseline; padding: 7px 0; border-bottom: 1px solid var(--line); }
#under li small { color: var(--mute); white-space: nowrap; }
#under li b { white-space: nowrap; }
#under li a { color: inherit; }
#under .off { color: var(--mute); }
#under .off b { font-weight: 400; }
#under .cols { columns: 3 220px; column-gap: 24px; border: 0; }
#under .cols li { display: block; padding: 0; break-inside: avoid; }
#under .cols button { min-height: 32px; border: 0; }
.cols button span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.cols button b { margin-left: auto; }

/* The buttons: close, what is not shown, next */
#shut { position: absolute; right: 0; top: 0; width: 44px; height: 44px; border: 0; background: none; font-size: 26px; line-height: 1; cursor: pointer; }
#shut[hidden] { display: none; }
#shut:hover, .done:hover { background: #f3f4f7; }
.done { height: 40px; padding: 0 16px; border: 1px solid var(--ink); background: #fff; cursor: pointer; }
#more { display: none; position: absolute; left: clamp(16px, 3vw, 44px); bottom: 26px; gap: 24px; z-index: 2; }
.c2 #more { display: flex; }
#more button { background: none; border: 0; padding: 10px 0; cursor: pointer; color: var(--mute); text-decoration: underline; text-decoration-color: #b9bcc8; text-underline-offset: 4px; text-align: left; }
#more button:hover { color: var(--ink); }
#next { position: absolute; right: clamp(16px, 3vw, 44px); bottom: 24px; height: 48px; padding: 0 24px; border: 0; background: var(--ink); color: #fff; font-weight: 600; cursor: pointer; z-index: 2; }
#next:hover { background: #3a3547; }
#next[hidden] { display: none; }

/* What a chapter leaves out, and the real buttons over the towers */
.story #views, .story .legend, .story .foot, .story #card, .x #under { display: none; }
.story canvas { cursor: default; }
.c1 canvas { cursor: grab; }
.story canvas.hot { cursor: pointer; }
#rank { display: none; margin: 0; padding: 0; list-style: none; }
.c2 #rank { display: block; }
#rank button { position: absolute; z-index: 1; border: 0; background: none; padding: 0; cursor: pointer; }

/* Chapter 6: the switches that take a payer out */
#cut { display: none; position: absolute; top: 72px; left: 44px; z-index: 3; gap: 8px; }
.g-dep #cut { display: flex; }
#cut button { height: 44px; padding: 0 18px; border: 1px solid var(--ink); background: #fff; font-weight: 600; cursor: pointer; }
#cut button:hover { background: #f3f4f7; }
#cut [aria-pressed=true], #cut [aria-pressed=true]:hover { background: var(--ink); color: #fff; }
#under .lost { color: #8b8e99; text-decoration: line-through; }

/* Text for screen readers only */
.vh { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }

/* The dialogs: sources, newest deals, legal */
dialog { border: 1px solid var(--ink); padding: 24px; width: min(460px, calc(100vw - 32px)); color: inherit; }
dialog::backdrop { background: #17131f66; }
dialog h2 { margin: 0 0 8px; font-size: 22px; letter-spacing: -.02em; }
#news { width: min(640px, calc(100vw - 32px)); }
#news li { display: grid; grid-template-columns: 88px 1fr auto; gap: 4px 14px; align-items: baseline; }
#news b { white-space: nowrap; }
#news small { color: var(--mute); }

/* Chapters 3 to 6 have no switch, so their sentence starts higher */
.g-new #switch, .g-pay #switch, .g-fund #switch, .g-dep #switch { display: none !important; }
.g-new #tale, .g-pay #tale, .g-fund #tale { top: 72px !important; }
.g-new.open #tale, .g-pay.open #tale, .g-fund.open #tale { top: 84px !important; }
#more button[hidden] { display: none; }

/* The lists in the dialogs */
dialog li { padding: 8px 0; border-bottom: 1px solid var(--line); }
dialog li span { display: block; color: var(--mute); font-size: 13px; }
dialog a { color: inherit; }
dialog p { margin: 0 0 12px; }

/* The card of Explore */
aside { position: absolute; left: clamp(16px, 3vw, 44px); bottom: 24px; width: 300px; background: #fff; border: 1px solid var(--ink); padding: 16px; }
aside p { margin: 0 0 10px; }
aside .big { font-size: 30px; letter-spacing: -.03em; line-height: 1.1; margin: 0 0 4px; }
aside small { color: var(--mute); font-size: 13px; display: block; }
.row { display: flex; gap: 24px; margin-bottom: 8px; }
ul { list-style: none; margin: 8px 0 12px; padding: 0; border-top: 1px solid var(--line); }
li button { display: flex; gap: 8px; align-items: center; width: 100%; min-height: 36px; background: none; border: 0; border-bottom: 1px solid var(--line); padding: 4px 0; cursor: pointer; text-align: left; }
li button:hover { background: #f3f4f7; }
li em { margin-left: auto; font-style: normal; font-weight: 600; white-space: nowrap; }
.sw { flex: none; width: 12px; height: 12px; }
.key { display: grid; grid-template-columns: 20px 1fr; gap: 6px 8px; align-items: center; font-size: 13px; margin: 10px 0 12px; }
select, .back { width: 100%; height: 40px; border: 1px solid var(--ink); background: #fff; padding: 0 10px; border-radius: 0; cursor: pointer; }
.back { background: var(--ink); color: #fff; margin-top: 8px; }

/* The hint and the legend of Explore */
.foot { position: absolute; right: 24px; bottom: 24px; font-size: 13px; color: var(--mute); pointer-events: none; display: grid; justify-items: end; gap: 6px; }
.foot p { margin: 0; }
.legend { position: absolute; right: 24px; bottom: 50px; display: grid; gap: 4px; font-size: 13px; pointer-events: none; }
.map .legend { top: auto; bottom: 50px; display: flex; gap: 14px; }
.legend span { display: flex; gap: 6px; align-items: center; }

/* The tables of the card */
table { width: 100%; border-collapse: collapse; margin: 10px 0 12px; font-size: 14px; }
th { font-weight: 400; font-size: 13px; color: var(--mute); text-align: right; padding: 0 0 4px; }
th:first-child { text-align: left; }
td { border-top: 1px solid var(--line); text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
td:first-child { text-align: left; }
td button { background: none; border: 0; padding: 0; min-height: 30px; width: 100%; text-align: left; cursor: pointer; text-decoration: underline; text-decoration-color: #b9bcc8; text-underline-offset: 3px; }
td button:hover { text-decoration-color: currentColor; }

/* Narrower windows. Spec 020: the last run at full length, which says that the data grow every filing day, needs 1760 pixels */
@media (max-width: 1759px) {
  header .far { display: none; }
  header .near2 { display: inline; }
}
@media (max-width: 1889px) {
  header .quiet .far { display: none; }
  header .quiet .near2 { display: inline; }
}
@media (max-width: 1300px) {
  #steps button { font-size: 13px; }
}
/* Spec 019: with chapter 7 the names of the other steps have no room below 1440 pixels */
@media (max-width: 1439px) {
  #steps button { padding: 0 14px; }
  #steps button:not([aria-current=step]):not(:last-child) span { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
}

/* Tablets: the steps get a line of their own, Explore scrolls */
@media (max-width: 980px) {
  header { height: 48px; }
  #steps { top: 48px; left: 16px; right: 16px; }
  .g-new #tale, .g-pay #tale, .g-fund #tale, .g-new.open #tale, .g-pay.open #tale, .g-fund.open #tale { top: 104px !important; }
  #cut { top: 104px; }
  #steps button { flex: 1; padding: 0 4px; }
  #tale { top: 104px; right: 16px; }
  #switch { top: 104px; }
  .c2 #tale { top: 150px; }
  .c2 h1 { margin-top: 12px; }
  .x#stage { height: auto; min-height: 0; display: flex; flex-direction: column; }
  .x canvas { position: static; height: clamp(430px, 64vh, 640px); order: 4; }
  .x header, .x #steps, .x #tale, .x.map #tale { position: static; padding: 0 16px; }
  .x #steps { order: 1; padding: 0; margin: 0 16px; }
  .x #tale { order: 2; margin: 8px 0 10px; background: none; }
  .x #views { position: static; order: 3; margin: 0 16px 8px; }
  .x #views button { flex: 1; }
  aside { position: static; width: auto; margin: 0 16px 20px; order: 6; }
  .foot { position: static; order: 5; padding: 0 16px 12px; justify-items: start; }
  .legend, .map .legend { position: static; order: 5; display: flex; flex-wrap: wrap; gap: 4px 14px; padding: 0 16px 8px; }
}

/* Phones */
@media (max-width: 699px) {
  #steps button { flex: 0 1 auto; padding: 0 8px; font-size: 14px; }
  #steps [aria-current=step] { flex: 1; }
  #cut { left: 16px; right: 16px; }
  #cut button { flex: 1; padding: 0 4px; }
  .open #cut { display: none; }
  #news li { grid-template-columns: 1fr auto; }
  #news a { grid-column: 1/-1; grid-row: 2; }
  .story#stage { height: 100dvh; }
  #switch { top: 104px; left: 16px; right: 16px; }
  .c2 #tale { top: 152px; }
  .open #tale { top: 104px; left: 8px; right: 8px; padding: 0 12px; }
  .long #tale { max-height: calc(100% - 180px); }
  #switch button { flex: 1; padding: 0 6px; }
  .open #switch { display: none; }
  .c2 h1 { font-size: 23px; }
  #more, .c2 #more { bottom: 70px; gap: 0; flex-direction: column; }
  #more button { padding: 4px 0; font-size: 13px; max-width: calc(100vw - 32px); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  #next { left: 16px; bottom: 16px; }
  #under li { grid-template-columns: auto 1fr; }
  #under li span { grid-column: 1/-1; grid-row: 2; }
  #under li small { text-align: right; }
  h1.one strong { font-size: 16vw; }
}
@media (max-width: 699px) {
  #steps button { flex: 1 0 auto; padding: 0 5px; font-size: 14px; }
  #steps [aria-current=step] { flex: 2 0 auto; font-size: 13px; padding: 0 7px; }
}

/* Added to the prototype, under what is there so that nothing else changes */

/* The link to the report, the last line of the card of Explore. The card grows upwards by it, so the line is low: in a window of 1280 by 720 the card stays clear of the sentence */
aside .all { margin: 6px 0 -6px; font-size: 13px; }
aside .all a { color: inherit; text-decoration-color: #b9bcc8; text-underline-offset: 3px; }

/* A sum that the data round to 0 is written as "less than $1 m". That is longer than a number: so it is smaller at the top of the card, where two of them fit side by side in one line each, stays in one piece in its list, and the sentence that holds it ends before the buttons of the views */
aside .less { font-size: 17px; line-height: 33px; }
li .less { flex: none; font-size: inherit; line-height: inherit; }
@media (min-width: 981px) {
  h1.less, .x #say { margin-right: 230px; }
}

/* "Legal" needs room in the header. So the word "Updated" before the last run (spec 020; "Last run" before, as wide) is only for screen readers on a phone and from 1181 to 1340 pixels: with it the last run would touch the steps there, at 1200 pixels by 10 on a usual day and by 50 on a day with nothing new */
@media (max-width: 699px) {
  .c7 #under, .c7 h1 { max-width: none; }
  /* Spec 020: the intro's words smaller on a phone, so that its picture has room below them */
  .c0 #under p { font-size: 15px; }
  .c0 #under .line { font-size: 13px; margin-top: 6px; }
  .c0 .layers { font-size: 12px; gap: 2px 12px; }
}
@media (max-width: 699px), (min-width: 1181px) and (max-width: 1340px) {
  header { gap: 10px; }
  header .word { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
}
@media (max-width: 699px) {
  header { gap: 8px; }
}
@media (max-width: 374px) {
  header button { font-size: 12px; }
}
/* Spec 020: from 1440 to 1495 pixels, where all steps have their names, the last run touched them, by up to 7 pixels on a usual day and by 21 on a day with nothing new. So the steps have a little less room there, and on such a day the word "Updated" is only for screen readers */
@media (min-width: 1440px) and (max-width: 1495px) {
  #steps button { padding: 0 8px; }
  header .quiet .word { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
}

/* Spec 020: under the views of Explore the switch of what the towers show, and on a map the two buttons that zoom it. A map takes every touch, so that a finger moves it and two zoom it */
#tools { position: absolute; right: clamp(16px, 3vw, 44px); top: 124px; display: flex; flex-direction: column; align-items: flex-end; gap: 8px; z-index: 3; }
.story #tools, #zoom { display: none; }
#measure, .map #zoom { display: flex; border: 1px solid var(--ink); background: #fff; }
#zoom { flex-direction: column; }
#tools button { border: 0; background: none; height: 40px; padding: 0 16px; cursor: pointer; }
#measure button + button { border-left: 1px solid var(--ink); }
#zoom button { width: 40px; padding: 0; font-size: 20px; line-height: 1; }
#zoom button + button { border-top: 1px solid var(--ink); }
#tools button:hover { background: #f3f4f7; }
#measure [aria-pressed=true], #measure [aria-pressed=true]:hover { background: var(--ink); color: #fff; }
.map canvas { touch-action: none; }
@media (max-width: 980px) {
  .x #tools { position: static; order: 3; margin: 0 16px 8px; flex-direction: row; }
  .x #measure { flex: 1; }
  .x #measure button { flex: 1; }
  .x #zoom { flex-direction: row; }
  .x #zoom button + button { border-top: 0; border-left: 1px solid var(--ink); }
}

/* Without a script: the text, and no empty button */
noscript p { position: absolute; left: clamp(16px, 3vw, 44px); right: 24px; top: 120px; max-width: 640px; margin: 0; font-size: 17px; }
noscript a { color: inherit; }
#next:empty { display: none; }
"""
