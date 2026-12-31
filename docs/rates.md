# Amounts in dollars

The rule that turns an amount in another currency into US dollars (spec 025). Until 2026-12-31 such a deal showed only its own amount, stood below every deal in dollars and counted in no sum.

## The rule

1. **The amount of the filing stays.** The fields record it in the currency of the agreement (`docs/fields.md`, "The amount"). The page shows it in brackets behind the dollars: "≈ $10 billion (13.4 trillion KRW)".
2. **The source is the European Central Bank (ECB).** It publishes one reference rate per currency on every working day, the units of the currency for one euro: [euro foreign exchange reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html). The ECB says that they are for information and not for transactions.
3. **The rate is that of the filing day**, or of the last working day of the ECB before it, never of a later day. So an amount in dollars, once shown, never changes.
4. **The sum:** amount ÷ units of its currency for one euro × dollars for one euro, rounded to a dollar. The page shows three digits, because a converted amount is no more exact than that, and marks it with "≈".
5. **It counts like an amount in dollars**, in the order of the deals, the sums and the rankings. A deal counts in the sums only if it is final and names who pays whom, as before.
6. **Without a rate there are no dollars.** The ECB has no rate for the Taiwan dollar, for example. The page then shows only the amount of the filing. Megawatts have no price and are never converted.

## Where the rates are

The table `exchange_rates`, copied to `data/exchange_rates.csv`, has one row for each filing day and currency that a deal needs: the filing day, the currency, the day of the rate, and the two rates. With it anyone can count an amount again:

| Deal | Amount | Rates of the day | Dollars |
|---|---|---|---|
| SK hynix, filed 2026-12-28 | 13,400,000,000,000 KRW | 1430.08 KRW and 1.0677 USD for one euro | 10,004,461,289, shown as "≈ $10 billion" |

The filing of SK hynix itself says "US$10 billion". That of XMax and kt cloud of 2026-12-16 says "approximately US$8.12 million"; the rule gives $8.02 million. A filing may use the rate of another day, so the two can differ a little.

## How the rates get there

`deals/rates.py` fetches the ECB's file of the last 90 days, at most once in a run and only when a rate is missing. The daily run calls it after the deals and the seats. When the ECB does not answer, or its file is not as expected, nothing is stored, the run goes on, and the next one tries again; the note of the run says so. The rates of a filing day are stored from the next day on, when the ECB's rate of that day is certain to be out.

The browser of a visitor asks the ECB for nothing: the dollars are in the page.

## How it is checked

- `python -m page.check` converts every amount again with code of its own (`page/check_design.py`). Its line "025-3 the exchange rates" says how many rates are stored and which are missing, and fails on a rate of a later day or one more than seven days old.
- `tests/test_rates.py` and the last part of `tests/test_daily.py`: a weekend, a currency without a rate, a file that is not as expected, and an ECB that does not answer.
