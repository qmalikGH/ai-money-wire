# 019 Intro, proof and the corrections of the review

Status: done on 2026-12-17 (pull request 16 of `ai-money-wire`). Approved by Q on 2026-12-17, as the plan "Paket 019" with its five decisions

## Goal

A visitor understands within ten seconds what the project is, and finds at the end how the numbers were made. Every number of the start page follows rules that a reader in finance would accept, Explore is calm, and the towers look plain and modern.

## Context

On 2026-12-17, after package 018 was merged, Q asked for an assessment of the whole project. Seven reviewers, each from another field, looked at the published page, the code and the data. Claude checked the weightiest of their findings again:

| Finding | Checked by |
|---|---|
| Two clicks on "Next" less than about half a second apart leave a ranking with towers far too low. A tower that was still fading out never fades in again, and its height is drawn times its share of being shown | Chrome, clicks 350 ms apart; `planChapter` in `page/site/story.js` |
| SB Energy's $439 bn is a backlog: the ledger marks the row `value_basis = total_backlog`, and its own page does not add it up | `earlier/data/ledger.csv` |
| The $42 bn of Oracle's filing 0001193125-26-495937 stands as paid by Alphabet; its quote says "signed with Google, Meta and several other customers" | `data/fields.csv` |
| Explore counts Nvidia's guarantee of $105 bn as money that OpenAI receives; chapter 2 says of it "It brings no cash. Not counted" | the page |
| On 2026-12-17 the run of 14:27 UTC found 12 new deals and the run of 15:01 UTC nothing; the top of the page said "nothing new" | `data/daily_runs.csv` |
| Explore shows 12 lines and 37 moving cubes at rest, and never stops drawing | Chrome |
| The page does not say what the project is, that a model reads filings, or how good it is | the page |

Q added on the same day: an intro at the start with the motive and the purpose, little text, perhaps animated; the sources and the last run at the end.

## In scope

1. **The quick clicks.** A tower that was fading out when a ranking begins fades in again.
2. **A backlog is not ranked.** A deal of the ledger whose `value_basis` is `total_backlog`, `order_intake` or `program_envelope` is all the orders of a company at a time, not one deal. It stands in the group "not ranked", with the words "A backlog of orders from ... It adds up all the orders the company has, not one deal."
3. **The total counts investments and orders only.** The big number of chapter 1, the number of deals before it, what each company receives and pays, the links and the towers of Explore, and the shares of the sources count only the two ranked groups. A deal that is not ranked stands in its list, as before.
4. **Corrections of stored fields.** `page/corrections.csv` names a filing, a field, the value the pages show instead, and why; `page/corrections.py` applies it wherever the pages and their checks read the table `fields`. The table stays as the model wrote it. The first correction: the field "who pays" of Oracle's filing becomes "not stated".
5. **The last run.** The top of the page says the filings read and the new deals of all runs of the day of the last run, and when the last one started.
6. **Explore at rest** draws no line and no cube and stops its loop. Pointing at a tower or opening it draws its lines, at most eight, with one cube each.
7. **The towers.** Plain walls in a deeper tone of their own colour, one band of glass for each storey, a plain roof. No sign on the roof, no window lit at random, no tiles at random on the ground. Where a storey is lower than 9 pixels, a line marks every $100 bn instead of every $20 bn. What a company pays is a pale body with a fine edge.
8. **The intro** is the first place of the page: the question, two sentences on the motive and the purpose, and a short animation of what the project does, from the filings read to the deals that count. It plays once and then stands still; with reduced motion it stands still at once. "Start" leads to chapter 1.
9. **Chapter 7, "How do we know?"**, after chapter 6: where the dollars come from, as three towers (the two lists and the filings), how often the model and a person agreed, how many deals of the lists agreed with a filing, the last run, and the links to the method, the code and all deals. The top of the page keeps "Last run" (it leads to chapter 7) and "Legal".
10. **Small additions.** The term of a deal where the ledger states one ("over 5 years"); a description, a preview picture without numbers and an icon for shared links; the name in the report leads to the start page.

## Out of scope

- Q's name on the page: it stands only in the legal notice.
- The budget of the model for December.
- The sums of the report "All deals": its rules stay. It sees the corrections of In scope 4, which it reads through the same fields, but it still adds up backlogs, guarantees, takeovers and leases.

## Acceptance criteria

1. In Chromium, two clicks on "Next" 150, 250 and 350 ms apart end in a ranking whose towers are as tall as their dollars. A test in Node checks it.
2. No deal whose ledger row is a backlog stands in a ranking or in the total. A test with a ledger copy checks it, in `page/story_data.py` and in `page/check_story.py`.
3. The total, the deals before it, each company's dollars, the links and the shares of the sources count only investments and orders, and `page.check` counts them again so.
4. The Oracle filing shows "Who pays: not stated" on the page of all filings, and its deal is in no sum.
5. On a day with a run that found deals and a later one that found none, the top of the page names the deals of the day.
6. Explore at rest draws nothing that moves, and its loop stops. A test in Node checks it.
7. The intro and chapter 7 work at 1440, 1200 and 390 pixels, with and without reduced motion, without an error, a violation of the policy or a request to another address, and no text covers a control.
8. The tests, the linter and `page.check` pass, and the committed pages are what the build writes from the copy in `data/`. The package costs no dollars for the model and sends no request to the SEC.

## How to check

- `.venv/bin/pytest`, `.venv/bin/ruff check . && .venv/bin/ruff format --check .`
- `node tests/story/test_drawing.js` and `node tests/story/test_page.js`
- `.venv/bin/python -m page.check`
- A walk through every place of the page in Chromium at three sizes and with reduced motion, with screenshots, which Q looks at before the docs are written

## Decisions needed

Decided by Q on 2026-12-17 with the plan:

| # | Question | Decision | What follows |
|---|---|---|---|
| 1 | Does the backlog of SB Energy count? | No, it is not ranked | Oracle leads the orders of chapter 2 |
| 2 | What does the big number count? | Investments and orders only | It falls from $2.29 trillion to about $1.6 trillion. This changes the rule of spec 018, in which all three groups make the total |
| 3 | What does Explore count? | The same two groups | Nvidia's guarantee is no money that OpenAI receives |
| 4 | Who pays Oracle the $42 bn? | "Google, Meta and others", as the filing says | No single company pays it. By the rule that a deal counts when it names who pays whom, it counts in no sum, Oracle's included |
| 5 | What does the top say after a second run of the day without news? | The new deals of the day and the time of the last run | Never "nothing new" on a day with news |

## Open questions

- Decision 4 also takes the $42 bn from Oracle, because no single company pays them. The plan had kept them with Oracle; Claude chose the project's own rule instead and says so in the summary of the change.
