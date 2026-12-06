# Handover

The state of unfinished work, for the next session. Read it after `CLAUDE.md` and before the spec it names. It changes when a session ends with work left over, and it is deleted when that work is merged.

State on 2026-12-06, 21:53 UTC, after the copy.

## Where things stand

- **Packages 001 to 005** are on `main` of the private repository `AI-Money-Map` (pull requests 7, 10, 11, 12 and 13), which stays as the archive.
- **The copy** is `main` of `ai-money-wire`. Q created the repository public, so it was public from the first push. Before the push, `page.history` found every line ok: 146 commits, the address replaced in 19, the 18 old ones and the merge of pull request 13. Steps 1 to 4 below are done.
- **The first run of "Page"**, started by the push of the copy, stopped where it should: the secret `LEGAL_NOTICE` is empty, so nothing was published.
- **What is left:** steps 5 to 8. Step 5 is on the branch `claude/amazing-hypatia-ebxpme` of `ai-money-wire`. Making the repository public in step 6 is no longer needed.

## Next

1. **Review:** Q reads the package, and its pull request goes to `main`.
2. **Q in GitHub**, one step per message: switch on "Keep my email addresses private" (Settings, Emails). Create the private repository `ai-money-wire`, empty: no README, no licence, no `.gitignore`. Give the Claude GitHub App access to it. Then Claude attaches it to the session with `add_repo` (owner `qmalikGH`, repository `ai-money-wire`, access `push`).
3. **The copy**, in a folder next to the working copy, never inside it. `OLD_ADDRESS` is the address of Q's account, read from the merge of pull request 12, which Q made in the browser. Never print it.

   ```bash
   cd /home/user
   git clone -q --single-branch --branch main https://github.com/qmalikGH/AI-Money-Map.git ai-money-wire
   cd ai-money-wire
   git remote rename origin archive
   OLD_ADDRESS="$(git log -1 --format=%ae c9b8fa0)"
   NEW_ADDRESS="$(gh api repos/qmalikGH/ai-money-wire --jq '"\(.owner.id)+\(.owner.login)@users.noreply.github.com"')"
   export OLD_ADDRESS NEW_ADDRESS
   FILTER_BRANCH_SQUELCH_WARNING=1 git -c commit.gpgsign=false filter-branch --env-filter '
   if [ "$GIT_AUTHOR_EMAIL" = "$OLD_ADDRESS" ]; then GIT_AUTHOR_EMAIL="$NEW_ADDRESS"; fi
   if [ "$GIT_COMMITTER_EMAIL" = "$OLD_ADDRESS" ]; then GIT_COMMITTER_EMAIL="$NEW_ADDRESS"; fi
   ' -- main > /dev/null 2>&1
   git update-ref -d refs/original/refs/heads/main
   /home/user/AI-Money-Map/.venv/bin/python -m page.history
   ```

   Every line must end in `ok`, and the last one must say that the address was replaced in 18 commits, or 19 if Q merged package 005 before he switched on "Keep my email addresses private". If a line fails, stop and tell Q. A cloud session may only ask GitHub about its own repositories, so the account's number comes from the owner of `ai-money-wire`. A first try with `users/qmalikGH` was refused, the new address came out empty, and `page.history` failed, as it should.
4. **Push the copy** as `main` of `ai-money-wire`. Spec 005 asks for this push to `main` (item 6 of "In scope"). Ask Q right before it, then: `git remote add origin https://github.com/qmalikGH/ai-money-wire.git && git push -u origin main`.
5. **The commit numbers:** the copy gives every commit a new number, because every original carries a signature that the copy drops. Seven old numbers are named in two files. On the branch `claude/amazing-hypatia-ebxpme` of `ai-money-wire`:

   ```bash
   git switch -c claude/amazing-hypatia-ebxpme
   for old in eb99f3c e99382c 1cdf882 06ba0b9 1c286dd e02a9ca 4d8272e; do
     key="$(git log -1 --format='%ad %cd %s' --date=raw "$old")"
     new="$(git log main --format='%h %ad %cd %s' --date=raw | grep -F " $key" | cut -d' ' -f1)"
     echo "$old -> $new"
     sed -i "s/\b$old\b/$new/g" docs/source-check.md source_check/data/probe_schedule.csv
   done
   ```

   Each old number must get exactly one new one. Then `git grep` finds none of the old numbers. Run the tests and the lint from the folder of the copy, with the tools of the working copy: `/home/user/AI-Money-Map/.venv/bin/pytest`, and the lint command with the same path. Commit with `005: the commit numbers of the copy`, push the branch, and ask Q to merge it. Then `git switch main && git pull --ff-only origin main` and run `page.history` again: every line ok.
6. **Q in GitHub**, one step per message: make `ai-money-wire` public. Settings, Pages: source "GitHub Actions". Settings, Secrets and variables, Actions: the secret `LEGAL_NOTICE`, his text. Then start the workflow "Page" by hand (tab "Actions", "Run workflow"), or Claude starts it: `gh api -X POST repos/qmalikGH/ai-money-wire/actions/workflows/page.yml/dispatches -f ref=main`.
7. **Check** criteria 12 to 14 as "How to check" in the spec says. Criterion 12: `curl -s https://qmalikgh.github.io/ai-money-wire/ | cmp - page/site/index.html` prints nothing. The legal notice answers 200 without printing it: `curl -s -o /dev/null -w '%{http_code}\n' https://qmalikgh.github.io/ai-money-wire/legal.html`, the privacy notice too. Criterion 13: Q runs the `grep` for his street in both repositories. Criterion 14: `gh api 'repos/qmalikGH/ai-money-wire/actions/workflows/page.yml/runs?per_page=1' --jq '.workflow_runs[0] | [.event, .conclusion]'`.
8. **Close**, on the same branch of `ai-money-wire`: "Where we stand" in `docs/roadmap.md` (package 005 done, the page's address, and that pull requests 1 to 12 and the one of package 005 are in the private repository `AI-Money-Map`). In `CLAUDE.md`, the places where "this repository" now means `ai-money-wire`, such as the schedule of package 001 under "Git". Delete this file. Q merges. The push to `main` publishes the page again, and its run must be green.

## What helps

- **How Q wants messages:** German, "du", a few short sentences, at most one decision per message. Quote the passage and name the file and its heading; never line numbers. No talk about working rules. Say clearly when nothing is needed from him.
- **Never print** the address of Q's account, `SEC_USER_AGENT` or the legal notice. To see that a variable is set: `test -n "$OLD_ADDRESS" && echo set`. No file may hold an e-mail address: criterion 9 checks every file, and a no-reply address counts too.
- **filter-branch** prints a line for every commit, so its output goes to `/dev/null`. The cloud session signs commits by default (`commit.gpgsign=true`). The copy runs with `-c commit.gpgsign=false`, so no copied commit gets a signature of Claude's.
- **`page.history`**, the tests and the lint read the folder they run in. So they run from the folder of the copy, with the tools of the working copy's `.venv`.
- **The archive** is `archive/main` in the copy. Nothing more goes to the `main` of `AI-Money-Map` after the copy, or criterion 11 fails.
- **Git:** `gh api` works for GitHub's REST interface; `gh pr` and GraphQL are refused. Check every new commit for a personal e-mail address before pushing.
- **The network** of the cloud session may refuse `qmalikgh.github.io`. Then Q runs the `curl` of criterion 12 on his machine.
