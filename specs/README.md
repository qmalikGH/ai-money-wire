# Specs

One file per work package, named `NNN-short-name.md`. The number stands at the start of every commit message of the package.

## What a spec is

A spec says what must be true when a package is finished, and how anyone can check it. It is written and approved before any code.

A spec is not a plan:

| | Spec | Plan |
|---|---|---|
| Answers | What, and why | How |
| Contains | Goal, scope, acceptance criteria | Files to touch, approach, who writes which file |
| Lives | In `specs/`, stays in the repo | In the conversation, before editing starts |
| Changes | Rarely, and only with Q's approval | Whenever a better way shows up |

Why keep them apart: the "what" should stay fixed, so the result can be judged against it. The "how" should stay free, so a better way can be taken without asking whether the goal changed.

## Life of a spec

The status is the first line under the title.

1. **draft**: proposed, open for questions and changes.
2. **approved**: Q agreed, work can start. From here on, changing the spec is its own decision and never a side effect of coding.
3. **done**: every acceptance criterion was checked and the pull request is merged.

A package can be merged while a criterion is open. Then the status names it, so nobody reads "done" as "everything was checked": "Status: done, criterion 12 and 13 not checked", or "Status: done, criterion 7 not met:" and the reason. When the criterion is checked later, the status line is changed. Decided by Q in spec 006.

## The sections, and why each one exists

### Goal

What: one or two sentences. What is true after this package that is not true now?

Why: if the goal does not fit in two sentences, the package is too big or not understood yet.

### Context

What: why this package, why now, and what it makes possible next.

Why: someone reading the spec in three months should understand the reason without the conversation that led to it.

### In scope

What: a list of the things this package delivers.

Why: this is what the pull request is compared against. Anything in the pull request that is not on this list is a question.

### Out of scope

What: concrete things this package does not do, especially things a reader might expect.

Why: most packages grow because of "while we are here". Writing down what is left out makes it easy to say no later.

### Acceptance criteria

What: numbered statements that are either true or false. Each one can be checked with a command or by looking at something.

Why: this is the definition of "done". Without it, done means "it feels finished". Words like "works well", "clean" or "fast" are not criteria, because two people can disagree about them.

### How to check

What: the exact commands Q runs, and what should appear. One check for each acceptance criterion.

Why: Q must be able to verify the work without trusting anyone's word, including the author's.

### Decisions needed

What: every new dependency, service or tool, with the recommended choice, the reason, and one alternative. Also any other choice that is Q's to make. Since 2026-12-12 the draft holds the recommended choice for each decision already. Q approves them all with one "yes", or names the ones he wants otherwise, and that same "yes" approves the plan.

Why: each tool is something Q has to understand and maintain. The choice is made on purpose, before the code makes it for us.

### Open questions

What: what is still unknown. Must be empty, or each question answered, before the status becomes "approved".

Why: an open question in an approved spec becomes a guess in the code.

### New concepts

What: a short list of terms in this package that are new to Q, each with one sentence.

Why: Q wants to understand every part. Naming the new ideas first makes the pull request easier to read.

## Checklist for reviewing a spec

- [ ] I can say the goal in my own words without looking.
- [ ] Every acceptance criterion is true or false. None needs an opinion.
- [ ] "How to check" has a check for every criterion, with the expected result.
- [ ] Everything under "In scope" is covered by at least one criterion.
- [ ] "Out of scope" names concrete things, not just "everything else".
- [ ] Every new dependency, service or tool is under "Decisions needed", with a reason and an alternative.
- [ ] "Open questions" is empty, or every question has an answer.
- [ ] I understand every term, or it is listed under "New concepts".
- [ ] The pull request for this package will come with a reading order.

## Template

Copy this into a new file `specs/NNN-short-name.md`.

```markdown
# NNN Title

Status: draft

## Goal

## Context

## In scope

## Out of scope

## Acceptance criteria

## How to check

## Decisions needed

## Open questions

## New concepts
```
