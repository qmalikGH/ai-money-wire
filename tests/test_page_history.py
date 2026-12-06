"""Tests for the history check of package 005 (criteria 10 and 11).

Each test makes small git repositories in a temporary folder. None of them
sends a request.
"""

import os
import subprocess

from page import history

# Built from parts, so this file holds no address that the check of criterion 9
# would find
CLAUDE = "noreply" + "@anthropic.com"
PERSONAL = "someone" + "@mail.test"
NO_REPLY = "1+someone" + "@users.noreply.github.com"

# The copy as spec 005 makes it: git's own filter-branch replaces one address
ENV_FILTER = """
if [ "$GIT_AUTHOR_EMAIL" = "$OLD_ADDRESS" ]; then GIT_AUTHOR_EMAIL="$NEW_ADDRESS"; fi
if [ "$GIT_COMMITTER_EMAIL" = "$OLD_ADDRESS" ]; then GIT_COMMITTER_EMAIL="$NEW_ADDRESS"; fi
"""


def git(root, *args, env=None):
    """Runs git in root, without signing a commit."""
    return subprocess.run(
        ["git", "-c", "commit.gpgsign=false", *args],
        cwd=root,
        env=os.environ | (env or {}),
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def new_repository(root):
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    return root


def commit(root, message, address=CLAUDE, files=None, day=1):
    """A commit of the files given (None takes a file out), by the address."""
    for path, text in (files or {}).items():
        if text is None:
            (root / path).unlink()
        else:
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text)
    git(root, "add", "-A")
    date = f"2026-12-0{day}T12:00:00+01:00"
    people = {
        "GIT_AUTHOR_NAME": "Someone",
        "GIT_AUTHOR_EMAIL": address,
        "GIT_AUTHOR_DATE": date,
        "GIT_COMMITTER_NAME": "Someone",
        "GIT_COMMITTER_EMAIL": address,
        "GIT_COMMITTER_DATE": date,
    }
    git(root, "commit", "-q", "--allow-empty", "-m", message, env=people)


def test_a_commit_with_another_address_than_a_no_reply_one_is_found(tmp_path):
    root = new_repository(tmp_path / "repository")
    commit(root, "001: first", files={"a.md": "a\n"})
    commit(root, "001: second", address=PERSONAL, files={"a.md": "b\n"})
    ok, detail = history.addresses_are_no_reply(history.read_commits(root, "main"))
    assert not ok and detail.startswith("2 commits. 1 carry another address")
    assert PERSONAL not in detail

    commits = history.read_commits(root, "main~1")
    assert history.addresses_are_no_reply(commits) == (True, "1 commits")


def test_an_address_in_a_message_is_found_and_a_no_reply_one_passes(tmp_path):
    root = new_repository(tmp_path / "repository")
    commit(root, f"001: first\n\nCo-Authored-By: Claude <{CLAUDE}>")
    assert history.messages_hold_no_address(history.read_commits(root, "main"))[0]

    commit(root, f"001: second\n\nWrite to {PERSONAL}")
    ok, detail = history.messages_hold_no_address(history.read_commits(root, "main"))
    assert not ok and detail.endswith("line 3")
    assert PERSONAL not in detail


def test_an_address_in_an_old_version_of_a_file_is_found(tmp_path):
    root = new_repository(tmp_path / "repository")
    commit(
        root, "001: notes", files={"notes.md": "Notes\nWrite to ir" + "@company.com\n"}
    )
    commit(root, "001: no notes", files={"notes.md": None})
    ok, detail = history.files_hold_no_contact_details(root, "main")
    assert not ok and "notes.md line 2 (version" in detail
    assert "company" not in detail


def test_the_made_up_number_passes_only_in_the_old_test_of_the_detector(tmp_path):
    root = new_repository(tmp_path / "repository")
    line = f'assert check.contact_detail_in("Call {history.MADE_UP_NUMBER}")\n'
    commit(root, "004: tests", files={"tests/test_extraction.py": line})
    assert history.files_hold_no_contact_details(root, "main") == (
        True,
        "1 versions of files",
    )

    commit(root, "004: elsewhere", files={"other.py": line})
    ok, detail = history.files_hold_no_contact_details(root, "main")
    assert not ok and "other.py line 1" in detail


def make_copy(original, copy):
    """Copies the main of the original as spec 005 does, and fetches the
    original as archive/main."""
    git(copy.parent, "clone", "-q", str(original), copy.name)
    rewrite = {
        "FILTER_BRANCH_SQUELCH_WARNING": "1",
        "OLD_ADDRESS": PERSONAL,
        "NEW_ADDRESS": NO_REPLY,
    }
    git(copy, "filter-branch", "--env-filter", ENV_FILTER, "--", "main", env=rewrite)
    git(copy, "update-ref", "-d", "refs/original/refs/heads/main")
    git(copy, "remote", "add", "archive", str(original))
    git(copy, "fetch", "-q", "archive", "main")


def compare(copy):
    originals = history.read_commits(copy, "archive/main")
    tip = git(copy, "rev-parse", "archive/main").strip()
    return history.compare_with_archive(
        history.read_commits(copy, "main"), originals, tip
    )


def test_a_copy_made_with_filter_branch_passes_criteria_10_and_11(tmp_path):
    original = new_repository(tmp_path / "original")
    commit(original, "001: first", files={"a.md": "a\n"}, day=1)
    git(original, "switch", "-q", "-c", "side")
    commit(original, "001: on the side", files={"b.md": "b\n"}, day=2)
    git(original, "switch", "-q", "main")
    commit(original, "001: second", address=PERSONAL, files={"a.md": "c\n"}, day=3)
    # A merge as GitHub makes it when a pull request is merged in the browser
    merge = {
        "GIT_AUTHOR_NAME": "Someone",
        "GIT_AUTHOR_EMAIL": PERSONAL,
        "GIT_AUTHOR_DATE": "2026-12-04T12:00:00+01:00",
        "GIT_COMMITTER_NAME": "GitHub",
        "GIT_COMMITTER_EMAIL": "noreply" + "@github.com",
        "GIT_COMMITTER_DATE": "2026-12-04T12:00:00+01:00",
    }
    git(original, "merge", "-q", "--no-ff", "-m", "Merge side", "side", env=merge)

    copy = tmp_path / "copy"
    make_copy(original, copy)
    assert history.addresses_are_no_reply(history.read_commits(copy, "main"))[0]
    assert compare(copy) == (
        True,
        "4 commits of the archive compared with their copies, the address replaced in 2",
    )


def test_a_copy_with_another_message_fails_criterion_11(tmp_path):
    original = new_repository(tmp_path / "original")
    commit(original, "001: first", day=1)
    commit(original, "001: second", address=PERSONAL, day=2)
    copy = tmp_path / "copy"
    make_copy(original, copy)
    change = {"FILTER_BRANCH_SQUELCH_WARNING": "1"}
    git(copy, "filter-branch", "-f", "--msg-filter", "sed s/first/First/", env=change)

    ok, detail = compare(copy)
    assert not ok and "is not a copy of" in detail


def test_without_the_archive_the_check_names_the_command_to_fetch_it(
    tmp_path, monkeypatch, capsys
):
    root = new_repository(tmp_path / "repository")
    commit(root, "001: first", files={"a.md": "a\n"})
    monkeypatch.setattr(history, "ROOT", root)
    assert history.main() == 1
    lines = capsys.readouterr().out.splitlines()
    assert [line.endswith("... ok") for line in lines] == [True, True, True, False]
    assert lines[3].endswith("git fetch archive main ... FAILED")
