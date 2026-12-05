# 000 Setup

Status: approved

## Goal

After a fresh clone, one command sets the project up, one runs the tests and one runs the linter, and GitHub runs the last two on every push. The repository has a branch `main` that only receives reviewed packages.

## Context

Every later package ends with a check Q can run (rule 7 in `CLAUDE.md`). That needs a working test command first. The "Commands" section of `CLAUDE.md` is waiting for this package. There is no project code yet, so this is the cheapest moment to set the tools up.

The setup follows package 000 of `barrel-to-pump`, which Q approved on 2026-12-04. Three things are different here, and each is a decision below:

1. Claude writes and runs the code in cloud sessions. They have Python 3.13. Q's machine has 3.14.
2. Q reviews a branch and not always a pull request. Checks that only run on pull requests would then never run.
3. The repository started empty. There is no `main` yet, and the first push made the branch of the first session the default branch.

One known risk: GitHub may refuse a workflow file that is pushed from a cloud session, because changing workflows needs its own permission. If that happens, Claude gives Q the text of the file and Q adds it in GitHub's web editor. The acceptance criteria stay the same.

## In scope

- A Python environment that is created with one documented command
- One file that lists the project's dependencies with fixed versions
- One first test, so the test command has something to run
- Configuration for the linter and the formatter
- A GitHub Actions workflow that runs the linter and the tests
- `.env.example`, without values, with a comment that says what the file is for
- `.gitignore` entries for `.env`, the environment folder and the tool caches
- The "Commands" section in `CLAUDE.md`: setup, test, lint
- The branch `main` as the default branch
- The "Git" section in `CLAUDE.md` and the wording in `specs/README.md`, brought in line with the way to `main` that Q decides below

## Out of scope

- Any collector, extraction, storage or web code
- Empty folders for later packages. A folder appears with its first file
- Accounts or keys for any service. The secret `SEC_USER_AGENT` comes with package 001
- Scheduled workflows. The first one comes with package 001
- Rules on GitHub that protect `main` from direct pushes
- README text

## Acceptance criteria

1. On a fresh clone, the setup command finishes without errors.
2. Every dependency in the dependency file has one exact version.
3. The test command reports at least one passed test and no failed test.
4. The lint command checks the style rules and the formatting, and reports no findings.
5. A push starts the workflow, and the workflow finishes green.
6. For a commit that breaks one test on purpose, the workflow finishes red. For the commit that undoes the break, it finishes green.
7. Git ignores a file named `.env`.
8. After the setup, test and lint commands have run, git shows no new untracked files.
9. `.env.example` exists and contains no value.
10. `CLAUDE.md` lists the three commands, and each works exactly as written.
11. `main` exists on GitHub, is the default branch, and contains this package.
12. `CLAUDE.md` and `specs/README.md` describe the way to `main` that Q decided, and no other way.
13. The package adds nothing that is listed under "Out of scope".

## How to check

The three commands, if Q decides for the recommended tools:

- Setup: `python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt`
- Test: `.venv/bin/pytest`
- Lint: `.venv/bin/ruff check . && .venv/bin/ruff format --check .`

Claude runs every step in a cloud session and shows the output. Q can repeat steps 1 to 4, 7 to 10, 12 and 13 on his machine. Steps 5, 6 and 11 are on GitHub.

`main` exists since 2026-12-05 (see the decision below), so the package has something to be compared with.

1. Clone the repository into a new folder and run the setup command from `CLAUDE.md`. Expected: it ends without an error.
2. Open the dependency file. Expected: every dependency has one exact version, not a range.
3. Run the test command. Expected: a line that reports at least 1 passed and 0 failed.
4. Run the lint command. Expected: a message that nothing was found, for the style rules and for the formatting.
5. Open the "Actions" tab on GitHub. Expected: the run for the newest commit of the package has a green tick.
6. In the same list, find the run for the commit named `000: break a test on purpose`. Expected: a red cross. The run for the next commit, which undoes it, has a green tick.
7. Run `touch .env` and then `git status --short`. Expected: `.env` is not in the output.
8. After steps 1, 3, 4 and 7, run `git status --short`. Expected: no output at all.
9. Open `.env.example`. Expected: comments only, no values.
10. Compare the three commands used in steps 1, 3 and 4 with the "Commands" section in `CLAUDE.md`. Expected: they are identical.
11. Open the repository's start page on GitHub. Expected: the branch menu shows `main`, marked as default, and the files of this package are listed.
12. Read the "Git" section of `CLAUDE.md`, then run `git grep -n -i "pull request" -- CLAUDE.md specs/README.md`. Expected: the section and every line found fit the decision in the last row of the table below.
13. On the package branch, before it goes to `main`, run `git diff --stat origin/main...HEAD`. Expected: only files from the "In scope" list.

## Decisions needed

The recommended choice comes first. Q decides. The first three rows repeat what Q decided for `barrel-to-pump`.

| Decision | Recommended | Reason | Alternative |
|---|---|---|---|
| Environment and installing | `venv` and `pip` with a `requirements.txt` | Same as in `barrel-to-pump`, so both projects work the same way. Every step is visible | `uv`: faster, one tool for everything, installed on Q's machine and in cloud sessions. It hides steps |
| Test runner | `pytest` | Same as in `barrel-to-pump`. Tests are short and readable | `unittest`: built into Python, no dependency, more code per test |
| Linter and formatter | `ruff` | Same as in `barrel-to-pump`. One tool does both jobs, with one configuration | `flake8` and `black`: two tools, two configurations |
| Python version | At least 3.13. The workflow on GitHub uses 3.14 | Cloud sessions have 3.13. Q's machine and the later scheduled run have 3.14. The code is then checked on both: on 3.13 by Claude in the session, on 3.14 by the workflow | Exactly 3.14 everywhere, as in `barrel-to-pump`. Every cloud session then has to install 3.14 first. That needs a setup script for the cloud environment, which is one more thing to maintain |
| When the checks run | On every push, on every branch | Q reviews branches. A pull request shows the checks of its newest commit, so pull requests are covered as well | Only on pull requests, as in `barrel-to-pump`. A branch without a pull request is then never checked |
| How `main` comes into being | Q creates `main` on GitHub from the branch with the reviewed drafts and makes it the default branch | Claude never writes to `main`, from the first commit on. About four clicks | Q tells Claude once to push `main`. Q then only switches the default branch in the settings |
| How a package reaches `main` | Pull request. Claude pushes the branch. Q reads the files or the changes, then opens and merges the pull request, or tells Claude to open it | One page shows the changes, the result of the checks and the button to merge. Q can write a comment next to any line. Q knows this way from `barrel-to-pump` | Q merges on his own machine with `git merge` and `git push`. No extra page, but two commands for each package and no place for comments on a line |

Decided by Q on 2026-12-05: the recommended choice in every row, with one exception. For "How `main` comes into being" Q chose the alternative and asked Claude to create `main`. Claude pushed it once, on the same day, from the branch with the drafts. Q made it the default branch.

## Open questions

1. What does the first test check? There is no project code yet. Proposal: it checks that the running Python version is at least the agreed one. In `barrel-to-pump` the first test checks for exactly 3.14. That check would fail in a cloud session if Q decides for the recommended Python version.

   Answered by Q on 2026-12-05: as proposed. The first test checks that the running Python version is at least 3.13.

## New concepts

The terms from package 000 of `barrel-to-pump` (virtual environment, fixed versions, linter, formatter, continuous integration, exit code) apply here as well. New in this package:

- **Default branch**: the branch GitHub shows first. Scheduled workflows run only from this branch.
- **Trigger**: the event that starts a workflow, for example a push, a pull request or a time.
- **Minimum version**: the oldest Python version the code promises to run on. Newer versions are allowed.
- **Undoing a commit (revert)**: a new commit that takes back the changes of an earlier one. Both stay visible in the history.
