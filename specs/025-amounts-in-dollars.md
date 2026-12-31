# 025 Amounts in dollars

Status: approved by Q on 2026-12-31, with all six decisions as recommended. Done, on `main` since 2026-12-31 (pull request 29). Since the correction of XMax and kt cloud on the same day, the converted amounts add no deal to the sums (In scope 6 names that one). Two things differ from the text: the rule stands in `docs/rates.md` and not in `docs/fields.md`, because the instructions to the model hold that file word for word, so a change to it would change what the model is asked; and the table also names the day of the rate, so that a rate that was not found is never replaced by an old one unnoticed

## Goal

A deal whose filing states another currency shows its amount in US dollars too, at the rate of the day it was filed, and takes its place among the dollar amounts of that day.

## Context

Asked for by Q on 2026-12-31, looking at "Latest deals". On 2026-12-28 SK hynix stands fifth with 13,400,000,000,000 KRW, below a deal of 10 million dollars. It is the largest deal of that day, about 10 billion dollars. Q also asked why a deal without an amount is in the list.

What the data say on 2026-12-31, of 118 deals from filings:

- 75 state dollars, 4 another currency (KRW twice, EUR, CNY), 5 only megawatts, and 34 no amount.
- **A deal without an amount is there by the rule.** `docs/ai-deal-rule.md`, "The rule": "There is no minimum size. The amount is recorded." And "The three facts": "the amount: exact, "up to", or none". It asks for money or computing capacity, not for a number. STMicroelectronics and Amazon, or ChronoScale and Together AI, are such deals. They count in no sum and no ranking.
- **The rates.** The European Central Bank (ECB) publishes reference rates on every working day, for 29 currencies, among them KRW, CNY, JPY, HKD, GBP and CAD, but not the Taiwan dollar. They are free, need no key and may be reused if the ECB is named as the source and a change is stated. The file of the last 90 days answered from a cloud session on 2026-12-31.
- **A trial with them:** SK hynix comes to 10.00 billion dollars, and the filing itself says "US$10 billion". XMax and kt cloud come to 8.02 million, and the filing says "approximately US$8.12 million".

Q offered his own MCP server. Its tool asks `api.frankfurter.dev` for the newest rate. A model would have to call it, which costs money and can go wrong, and it gives no rate of an earlier day. A conversion is one multiplication, so a program does it.

## In scope

1. **Rates.** A program fetches the ECB's file of the last 90 days, at most once in a run and only when a deal needs a rate that is not stored. It checks what it receives and stores the rates it needs in a new table `exchange_rates`: the day, the currency and its units for one euro, and the same for the US dollar. The copy in `data/` holds the table too, so anyone can recompute every converted amount.
2. **The day of the rate** is the filing day, or the last working day of the ECB before it.
3. **The daily run** does this after the fields. If the ECB does not answer, or a currency has no rate, the run goes on, the deal shows only its own amount, and the next run tries again.
4. **What is shown.** The converted amount with "≈" in front, and the amount of the filing beside it: "≈ $10 billion (13.4 trillion KRW)". This holds on the start page, in "All filings" and in the story page's data. A large number in another currency is written in words, like the dollars.
5. **Order.** Within a day a deal stands where its dollars put it. After the amounts come the megawatts, then the deals without an amount.
6. **Sums and rankings.** A deal that is final and names who pays whom counts with its converted dollars. Today this adds one deal, XMax and kt cloud, with 8 million dollars. The note under the rankings says that such amounts are converted.
7. **Deals without an amount.** The four deals under the headline are the newest four that state an amount. The window with all deals gets a switch "Only with an amount". It is off at first.
8. **Checks.** `page.check` converts each amount again with code of its own, from the stored rates. The tests cover a weekend, a currency without a rate, and an ECB that does not answer.
9. **Documents.** `docs/fields.md` says how an amount is converted, and the page names the ECB as the source, with a link.

## Out of scope

- The rule for an AI deal. A deal without an amount stays a deal.
- The fields as the model records them: the amount stays in the currency of the filing, and the dollars that a filing adds itself are not recorded (`docs/fields.md`).
- The amounts of the two public lists, which are in dollars already.
- Megawatts. They have no price.
- The comparison with the stock market.

## Acceptance criteria

1. Every deal from a filing in a currency with an ECB rate shows dollars with "≈" and its own amount, and its dollars equal amount × dollar rate ÷ currency rate from `data/exchange_rates.csv`.
2. SK hynix stands first among the deals of 2026-12-28.
3. A filing of a day without a rate uses the last rate before it, never a later one.
4. With an ECB that does not answer, a replay of the daily run ends as "published", and the amount stands in its own currency.
5. A second run fetches nothing when no rate is missing.
6. The four deals under the headline state an amount, and the switch hides exactly the deals without one.
7. The numbers of deals without another currency are unchanged.
8. The published page still loads nothing from another address. The rates are fetched by the run, never by the visitor.
9. The tests and the linter pass.

## How to check

- 1, 2, 7: `.venv/bin/python -m page.check`, and a list of the converted deals before and after in the summary.
- 3, 5, 9: `.venv/bin/pytest` and `.venv/bin/ruff check . && .venv/bin/ruff format --check .`
- 4: Claude runs the replay and shows its result.
- 6, 8: the browser test `python -m portfolio.smoke`, and `tests/test_portfolio.py`.

## Decisions needed

| # | Decision | Recommended | Note |
|---|---|---|---|
| 1 | Where do the rates come from? | The ECB's own file | A new source. The alternative is Frankfurter, which Q's MCP server uses: one more service in between, not run by the ECB |
| 2 | Who converts? | A program | **Differs from Q's suggestion** of a model with his MCP server. Exact, free and checked again by the tests |
| 3 | Which day's rate? | The filing day | It then never changes. With today's rate, old deals would change every day |
| 4 | Do converted deals count in sums and rankings? | Yes, if they are final | **Goes against spec 009**, which left out "Amounts converted between currencies". Without it, a large deal in another currency would be missing from the rankings |
| 5 | What about deals without an amount? | Not under the headline, but in the full list, with a switch | Taking them out would hide deals such as STMicroelectronics and Amazon. The alternative is to leave them out of the list everywhere |
| 6 | Where are the rates stored? | A new table in the database, with its copy in `data/` | As all data of the daily run since spec 014 |

## Open questions

None. The order of work: part B of spec 024 comes first, because it moves the functions that this package changes.
