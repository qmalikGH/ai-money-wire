# 021 A budget of 20 dollars a month for the model

Status: approved by Q on 2026-12-17 ("Du kannst das Budget erhöhen auf 20 €. Oder Dollar, je nachdem, wie du rechnest.")

## Goal

The daily run may spend 20 dollars a month on the model instead of 15, so that it keeps reading the filings to the end of December.

## Context

Spec 008 set the budget at 15 dollars per calendar month: once the run logs of a month add up to that, the run sends nothing more to the model and ends as "stopped: budget". On 2026-12-17 December had cost 11.79 dollars. The run of that day read the 335 filings of 2026-12-16 for 0.91 dollars, so the rest would have lasted about three filing days; then the page would have stopped growing until January, while its top says "Updated every filing day" (spec 020). Q raised the budget to 20 on 2026-12-17. The project counts in dollars, as Anthropic bills, so the budget is 20 dollars.

## In scope

1. `MONTHLY_BUDGET` in `extraction/files.py` is 20. The daily run reads it there.
2. The numbers file `docs/extraction-numbers.md` and the table of outcomes in `docs/schedule.md` name 20 dollars.
3. The tests of the budget use the constant, and a new one shows that a month that has cost 15 dollars still sends its batches.

## Out of scope

- The budget of the measurement of package 009 (`MONTHLY_BUDGET` in `fields/check.py`): the check of a closed package, against the 15 dollars of its time.
- The limit in Anthropic's console, which only Q can set (below).

## Acceptance criteria

1. When the month has cost 20 dollars or more, the run sends nothing to the model and ends as "stopped: budget"; at 15 dollars it goes on.
2. The tests and the linter pass, and the committed numbers file is what `extraction.report` writes from the copy in `data/`.

## How to check

- `.venv/bin/pytest tests/test_daily.py tests/test_extraction.py`
- `.venv/bin/pytest` and `.venv/bin/ruff check . && .venv/bin/ruff format --check .`

## Decisions needed

| Decision | Recommended | Note |
|---|---|---|
| The limit in Anthropic's console | Q raises it to 30 dollars a month, or checks that it is at least that | Goes against a plan of spec 008, "The budget": "The limit in Anthropic's console, 20 dollars, is the second lock, outside the code." With a budget of 20 that lock no longer lies above the budget. The console counts what the account spends on the model in a month, also for the measurement of a package, so at 20 it could stop the run with a refusal of the model before the budget does |
