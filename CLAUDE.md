# AI Money Map (working title)

A pipeline that reads companies' mandatory SEC filings on every filing day, uses a language model to extract who commits how much money to whom in the AI boom, measures its own accuracy, and publishes every entry with a link to its source.

The owner, Q, is building this as a portfolio project. Claude writes the specs, the code and the tests. Q's part is the review: he approves every spec, reads every change and makes every decision. Work in a way that makes that review easy.

Status of this file: draft, not yet approved by Q.

## How we work

1. Every change starts from a spec in `specs/`. If there is no spec, or the spec is unclear, ask before doing anything.
2. Plan first. Name the files you will touch, the approach, and how the result will be checked. Wait for approval before editing.
3. One work package = one branch = one small change. If the diff grows beyond what a person can read in about 20 minutes, stop and propose a split.
4. Build only what the spec asks for. Put other ideas in the summary of the change, not in the code.
5. Prefer the simplest solution that meets the acceptance criteria. Readability beats cleverness: Q must be able to follow every line when he reviews it.
6. Ask before adding a dependency, a service or a tool. Give the reason and one alternative.
7. Every package ends with a check Q can run himself (a test or a command), and you show its output.
8. Never commit secrets or contact details. Keys and the SEC contact string live in `.env` locally and in GitHub Secrets. Keep `.env.example` up to date.

## Who does what

- Claude drafts specs, writes code and tests, runs the checks, and reports the results, including the ones that failed.
- Q approves specs, reviews changes, and makes every choice listed under "Decisions needed" in a spec. Nothing listed there gets decided by writing code.
- Q labels filings for the test set himself, or labels a sample without seeing Claude's labels. A published accuracy number needs reference values that a person has checked. Otherwise a language model would be grading a language model.
- Every change comes with a short summary: what was built, how it was checked, and open questions.

## Git

- Never commit to `main`.
- One branch per package. A cloud session is given its branch name. The package number then goes at the start of each commit message, for example `001: count November filings`.
- Small commits with messages that say what changed and why.
- How a package reaches `main` (pull request, or review of the branch) is an open decision. See `specs/000-setup.md`.

## Data rules

- Every published row links to the filing it came from.
- Every extracted value comes with a quote. A program checks that the quote appears word for word in the filing text.
- Every number shown on the page can be recomputed from files in this repository.
- A filing is not a deal. One deal can appear in several filings. The data keeps the two apart.
- The page shows what the filings say. It does not judge whether the AI boom is a money circle. The rules that decide what counts as an AI deal are written down and public.

## Talking to the SEC

- Send the contact string from the environment variable `SEC_USER_AGENT` with every request. It is never written to a file or a log.
- At most one request per second, counted across all SEC hosts together. The SEC allows ten.
- Cache what was fetched. Never fetch the same document twice in one run.
- On a 403 or 429 from the SEC: stop, wait ten minutes, continue at half speed. On a second one, end the run.

## Stack

- Python for collecting, extracting and measuring
- Schedules and checks: GitHub Actions
- Storage, web hosting and the language model are not decided yet. See "Open decisions" in `docs/roadmap.md`

## Layout

A folder appears with its first file.

- `specs/` one file per work package
- `docs/` roadmap and results
- `tests/`

## Conventions

- Code, comments, commits and docs are in English.
- Every collector validates what it receives, is safe to run twice, and writes one log entry per run.

## Commands

Package 000 fills this section.
