# 026 Tickers on the page, share prices in private

Status: draft

## Goal

A deal on the start page shows the ticker of each of its listed companies, with a link to its share price on another website and a note that a price does not show what a deal caused. In private, the daily run collects the daily prices of these companies, which nobody but Q can read.

## Context

Asked for by Q on 2026-12-31: to lay the stock market beside our data, to collect it over time, and to analyse it later. The page says nothing about an effect. Only months of data could, and that is a later decision.

What was checked on 2026-12-31:

- **Who is listed.** Of the 118 deals from filings, 109 were filed by a company on a US exchange, 7 by one that is traded only over the counter (OTC), 2 by one for which no ticker was found. These are 97, 7 and 2 of the 106 companies. The count used a copy of the SEC's list from a Python package of 2026-12-25 and the symbol lists of the exchanges of 2026-12-31, not the SEC's list itself.
- **Tickers change.** For 3 of the 97 companies, the ticker in that copy was no longer listed on 2026-12-31. The SEC's list gives only the current state, so this project keeps the changes itself.
- **Prices may not be published.** The terms of Tiingo, EODHD, Massive, Twelve Data and Alpaca forbid to show their prices to others without a contract of its own. So the page shows a link and no price, and the prices stay out of this repository, which is public.
- **Alpaca** offers a paper trading account at no cost, and daily prices since 2016. Its documentation contradicts itself on what such an account gets: one page says prices of all US exchanges, if they are older than 15 minutes, another says only those of the exchange IEX. Part A tries it.

The prices prepare the next package: one paper trading account in which a model decides which deals to buy. What it would have made to buy every deal can be computed later from the stored prices, without a second account.

## In scope

The package has two parts, each with its own pull request. Part B starts only when the trial of part A meets the threshold.

### Part A: tickers, links and the trial

1. **Tickers.** The daily run fetches the SEC's list of companies with ticker and exchange, `company_tickers_exchange.json`, at most once a day, with one request. Each company with the SEC's number gets one ticker: the first the list gives for it on a US exchange, otherwise the first it gives.
2. **The table `company_tickers`**, copied to `data/` as every public table: the key of the company, the ticker, the exchange, who set it (`SEC` or `Claude`), the day it was first seen, and the day it ended, empty while it holds. When the list names another ticker, or none, the old row gets its end and stays. A row by Claude stands where the list is wrong or lacks a listed company, and only Claude changes it.
3. **On the start page**, in the list of deals and in the window of a company: the ticker of each listed company, as a link to its price at Yahoo Finance. A company without a ticker shows nothing. The site loads nothing from Yahoo; only a click leads there.
4. **The note**, wherever tickers stand: "A share price that moves after a deal does not show that the deal moved it. This is not investment advice." The privacy notice names Yahoo Finance among the linked websites.
5. **The trial.** A program asks Alpaca for the daily prices from 2026-12-01 to 2026-12-30 of every company with a ticker on a US exchange that filed a deal. It prints only counts: how many companies, how many have prices, on how many trading days. It stores nothing. The result stands in `docs/prices.md`.
6. **The threshold**, decided before the trial: at least 90 % of these companies have a closing price of all US exchanges together, not of IEX alone, on at least 90 % of the trading days. A company listed during the month counts from its first day. If it is missed, part B does not start and Q decides between another source and an end.

### Part B: the private prices

7. **The table `daily_prices`**: the key of the company, the day, the ticker, open, high, low, close, volume, the split factor of the day (1 without a split), the source, and when it was fetched. One row per company and day. Prices are stored as traded, without adjustment.
8. **What is collected.** Every company of the page with a ticker on a US exchange, and two funds for comparison: SPY for the large US companies and IWM for the small ones. From 2026-09-01 on, so there are three months before the first deal. A new company is loaded back to that day.
9. **When.** At the end of the daily run, after its checks. A day is fetched only when it is over in New York. The last ten days are read again, because a split can be reported late. If Alpaca does not answer, the run goes on, says so in its note, and the next one fetches what is missing.
10. **Private means:**
    - `daily_prices` has Row Level Security and no policy, as every table.
    - It is marked as private in `database/tables.py`, and `database.export` never writes it.
    - No program prints a price: the logs of GitHub are public here. Logs hold counts only.
    - No program of the page reads it.
11. **Documents.** `docs/prices.md` holds the rule for tickers, what is collected, the terms it is kept under and when it must be deleted. `CLAUDE.md`, `docs/database.md` and `.env.example` follow.

## Out of scope

- The paper trading account and every decision of a model to buy or sell (next package). This package places no order.
- Any price, change in percent or chart on the page.
- Any statement or analysis of an effect of deals on prices.
- Prices of companies traded only over the counter or only outside the United States. They can have a ticker and a link.
- Prices during the day, dividends, and prices from before 2026-09-01. Alpaca offers them back to 2016, so they can be fetched later.
- The hour at which the SEC accepted a filing. It stays readable at the SEC, and an analysis that needs it can fetch it then.

## Acceptance criteria

Part A:

1. Every current SEC row in `data/company_tickers.csv` equals the SEC's list of that day under the rule of scope 1, and no company has two current rows.
2. A replay with a changed list ends the old row and adds the new one. A second run on the same day sends no request for the list.
3. Every deal on the start page with a listed company shows its ticker and link, and no company without a current row shows one.
4. The note stands wherever a ticker is shown.
5. The published page loads nothing from another address.
6. The trial has run, its counts stand in `docs/prices.md`, and the threshold is marked as met or missed.

Part B:

7. For every company collected, each trading day from 2026-09-01 or its first trading day has a row, or `docs/prices.md` names the gap.
8. A second run on the same day adds no row and changes no price.
9. `data/` has no file `daily_prices.csv`, and a test fails if the export would write one.
10. A test with made-up prices finds none of them in the output of the run, in `data/`, or in the built pages.
11. With an Alpaca that does not answer, a replay of the daily run ends as "published", and its note says that prices are missing.
12. A publishable key reads no row of `daily_prices`.
13. No key stands in the repository or in a log.

Both parts:

14. The tests and the linter pass.

## How to check

- 1, 3, 4: `.venv/bin/python -m page.check`, with a new line for the tickers. Q opens five links in the preview.
- 2, 8 to 11, 14: `.venv/bin/pytest` and `.venv/bin/ruff check . && .venv/bin/ruff format --check .`
- 5: `python -m portfolio.smoke`, and `tests/test_portfolio.py`.
- 6: `python -m deals.prices trial`, run by Claude with the output in the summary.
- 7: `python -m deals.prices`, which prints counts and gaps, no price.
- 12: `python -m database.check`, and Supabase's security advisor.
- 13: Claude searches the changes and the log of the first run on GitHub.

## Decisions needed

| # | Decision | Recommended | Note |
|---|---|---|---|
| 1 | Where do the prices come from? | Alpaca, with a paper trading account of Q | A new service with a key. It costs nothing, and the next package needs the account anyway. The alternative is Tiingo for 30 dollars a month |
| 2 | May one table have no public copy? | Yes, only `daily_prices` | **Goes against the rule** in `CLAUDE.md`, "Data rules": "`data/` holds a copy of every table". No number on the page comes from it. It has no backup, but can be fetched again |
| 3 | Where does the link lead? | Yahoo Finance | It needs only the ticker. The alternative is the website of Nasdaq |
| 4 | When is Alpaca good enough? | 90 % of the companies on 90 % of the days, from all US exchanges | Decided before the trial |
| 5 | Since when? | 2026-09-01 | Three months before the first deal. More can be fetched later |
| 6 | What to compare with? | The funds SPY and IWM | Many of our companies are small, and SPY alone would mislead |

## Open questions

None for the start. Two things to know:

- **Order.** Package 025 changes the same files (`daily/run.py`, `database/tables.py`). The code of this package starts when 025 is on `main`.
- **Alpaca's terms** allow an individual to use the data for personal, non-commercial purposes, and ask to delete it when the agreement ends. They do not mention paper accounts. Whether the result of such an account may be shown in public is asked in writing before the package that would show it, not here.

## New concepts

- **Ticker**: the short code of a share on an exchange, for example ORCL for Oracle.
- **OTC (over the counter)**: trading outside an exchange, often in very small companies.
- **Split**: a company turns one share into several, or several into one. The price jumps although nothing was gained or lost.
- **Paper trading**: buying and selling with play money at real prices.
- **SPY and IWM**: two funds that hold the shares of about 500 large and about 2,000 small US companies. Their price stands for the market.
