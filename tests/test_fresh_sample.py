"""Tests for package 007: the draw of the fresh sample, Q's list, his labels
the numbers file, the walkthrough and the check program.

None of them sends a request. A table answers in place of the SEC.
"""

import re
from pathlib import Path

import pytest
from conftest import CONTACT_STRING, FakeClock
from test_extraction import COPY, TableSec, submission
from test_page_history import commit, git, new_repository

from fresh_sample import check, draw, label, report, second_look
from fresh_sample.files import (
    CUT_COLUMNS,
    CUT_PATH,
    DRAW_COLUMNS,
    LABELS_Q_PATH,
    LIST_PATH,
    SAMPLE_COLUMNS,
    SAMPLE_PATH,
    read_rows,
    write_rows,
)
from source_check.filings import submission_address
from source_check.sec_client import SecClient

ROOT = Path(__file__).parent.parent
TEXT_WITH_AI_WORD = "The company signed a lease for a data center."
TEXT_WITHOUT = "The board met and declared a dividend."


def accession(number: int) -> str:
    return f"{number:010d}-26-{number:06d}"


def filing(number: int) -> dict:
    return {
        "accession": accession(number),
        "cik": str(number),
        "day": "2026-12-01",
        "company": f"Company {number}",
        "form": "8-K",
    }


def looks(with_word: set[int]):
    """A stand-in for looking at a filing, and the list of what it looked at."""
    looked_at = []

    def look_at(name: str) -> dict:
        looked_at.append(name)
        has_word = int(name.split("-")[2]) in with_word
        return {"ai_word": "yes" if has_word else "no", "documents": "8-K=main.htm"}

    return look_at, looked_at


@pytest.fixture
def small_groups(monkeypatch):
    """Two "no" with an AI word and one without, so a test needs few filings."""
    monkeypatch.setattr(draw, "NO_WITH_AI_WORD", 2)
    monkeypatch.setattr(draw, "NO_WITHOUT_AI_WORD", 1)


# The draw


def test_the_seed_fixes_the_order_whatever_order_the_filings_come_in():
    names = [accession(number) for number in range(1, 30)]
    assert draw.mixed(names) == draw.mixed(list(reversed(names)))
    assert draw.mixed(names) != sorted(names)
    assert sorted(draw.mixed(names)) == sorted(names)


def test_the_first_no_of_each_group_are_drawn_and_no_filing_more_is_looked_at(
    small_groups,
):
    order = [accession(number) for number in range(1, 9)]
    # Filings 2, 5 and 6 hold an AI word. After filing 5 both groups are full.
    look_at, looked_at = looks(with_word={2, 5, 6})
    groups = draw.draw_no(order, look_at)
    assert groups == {
        accession(1): draw.NO_WITHOUT,
        accession(2): draw.NO_WITH,
        accession(5): draw.NO_WITH,
    }
    assert looked_at == order[:5]


def test_the_draw_stops_if_the_no_run_out(small_groups):
    order = [accession(number) for number in range(1, 4)]
    look_at, _ = looks(with_word={1})
    with pytest.raises(draw.DrawStopped, match="1 with an AI word, 1 without"):
        draw.draw_no(order, look_at)


def test_the_sample_holds_the_rows_and_the_drawn_no_in_mixed_order(small_groups):
    filings = {accession(number): filing(number) for number in range(1, 12)}
    answers = [
        {
            "accession": accession(number),
            "status": "answered",
            "label": "yes" if number in (10, 11) else "no",
            "quote": "a quote",
            "quote_check": "found",
            "document": "main.htm",
        }
        for number in range(1, 12)
    ]
    look_at, looked_at = looks(with_word={1, 2, 3, 4})
    sample = draw.draw(answers, filings, look_at)

    groups = [row["group"] for row in sample]
    assert sorted(groups) == [draw.NO_WITH, draw.NO_WITH, draw.NO_WITHOUT, "row", "row"]
    assert {row["accession"] for row in sample if row["group"] == "row"} == {
        accession(10),
        accession(11),
    }
    assert [row["position"] for row in sample] == [1, 2, 3, 4, 5]
    assert [row["accession"] for row in sample] == draw.mixed(
        [row["accession"] for row in sample]
    )
    # Every filing of the sample was looked at, the rows of the page too
    assert {row["accession"] for row in sample} <= set(looked_at)
    # The same answers give the same sample
    assert draw.draw(answers, filings, looks(with_word={1, 2, 3, 4})[0]) == sample


# Looking at a filing


def client_for(tmp_path, answers):
    clock = FakeClock()
    sec = TableSec(answers)
    client = SecClient(
        "draw",
        CONTACT_STRING,
        log_path=tmp_path / "data" / "requests.csv",
        cache_folder=tmp_path / "cache",
        send=sec,
        clock=clock,
        project_folder=tmp_path,
    )
    return client, sec


def test_a_filing_is_fetched_once_and_then_read_from_the_cut_file(tmp_path):
    one, two = filing(1), filing(2)
    filings = {one["accession"]: one, two["accession"]: two}
    sec_answers = {
        submission_address("1", one["accession"]): (
            200,
            submission(one["accession"], TEXT_WITH_AI_WORD),
        ),
        submission_address("2", two["accession"]): (
            200,
            submission(two["accession"], TEXT_WITHOUT),
        ),
    }
    client, sec = client_for(tmp_path, sec_answers)
    cut_path = tmp_path / "data" / "cut.csv"
    looker = draw.Looker(filings, cut_path, lambda: client)

    assert looker.look_at(one["accession"]) == {
        "accession": one["accession"],
        "ai_word": "yes",
        "documents": "8-K=main.htm EX-99.1=ex991.htm",
    }
    assert looker.look_at(two["accession"])["ai_word"] == "no"
    looker.look_at(one["accession"])
    assert len(sec.requests) == 2
    assert [row["accession"] for row in read_rows(cut_path)] == [
        one["accession"],
        two["accession"],
    ]

    # A later run finds both in the cut file and needs no client
    def no_client():
        raise AssertionError("a client was asked for")

    later = draw.Looker(filings, cut_path, no_client)
    assert later.look_at(two["accession"])["ai_word"] == "no"


def test_a_filing_that_cannot_be_fetched_stops_the_draw(tmp_path):
    one = filing(1)
    client, _ = client_for(tmp_path, {})
    cut_path = tmp_path / "data" / "cut.csv"
    looker = draw.Looker({one["accession"]: one}, cut_path, lambda: client)
    with pytest.raises(draw.DrawStopped, match="filing not fetched: status 404"):
        looker.look_at(one["accession"])
    assert read_rows(cut_path) == []


# The list for Q


def test_the_list_shows_links_to_the_sec_and_nothing_about_the_model():
    sample = [
        filing(7) | {"position": 1, "group": draw.ROW},
        filing(3) | {"position": 2, "group": draw.NO_WITH, "company": "A | B Corp"},
    ]
    cut = {
        accession(7): {"documents": "8-K=main.htm EX-99.1=ex991.htm"},
        accession(3): {"documents": "8-K/A=amended.htm"},
    }
    page = draw.list_page(sample, cut)
    rows = [line for line in page.splitlines() if line.startswith("| ")][1:]
    folder_7 = "https://www.sec.gov/Archives/edgar/data/7/000000000726000007"
    folder_3 = "https://www.sec.gov/Archives/edgar/data/3/000000000326000003"
    first = (
        f"| 1 | Company 7 | 2026-12-01 | 8-K | [main document]({folder_7}/main.htm)"
        f" · [exhibit 99.1]({folder_7}/ex991.htm) |"
    )
    second = (
        "| 2 | A \\| B Corp | 2026-12-01 | 8-K "
        f"| [main document]({folder_3}/amended.htm) |"
    )
    assert rows == [first, second]
    for group in (draw.NO_WITH, draw.NO_WITHOUT, "row of the page"):
        assert group not in page


# Q's labels


def test_a_block_is_read_in_the_ways_q_may_write_it():
    entries, problems = label.read_block("1 no, 2 Borderline;3: yes\n4. no, 5 - YES,")
    assert problems == []
    assert entries == [(1, "no"), (2, "borderline"), (3, "yes"), (4, "no"), (5, "yes")]


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("1 no, 2 maybe", "cannot read '2 maybe'"),
        ("1 no, two yes", "cannot read 'two yes'"),
        ("1 no, 1 yes", "1 stands twice in the block"),
        ("  ", "the block is empty"),
    ],
)
def test_a_block_that_cannot_be_read_names_what_is_wrong(text, problem):
    assert problem in label.read_block(text)[1]


@pytest.fixture
def sample_file(tmp_path):
    sample = [
        filing(number) | {"position": number, "group": draw.ROW}
        for number in range(1, 5)
    ]
    write_rows(sample, tmp_path / "sample.csv", SAMPLE_COLUMNS)
    return tmp_path


def test_a_block_is_stored_as_given_and_sorted_by_number(sample_file):
    sample_path, labels_path = sample_file / "sample.csv", sample_file / "labels.csv"
    assert label.store_block("3 yes, 1 no", sample_path, labels_path)[1] == []
    assert label.store_block("2 borderline", sample_path, labels_path)[1] == []
    assert read_rows(labels_path) == [
        {"position": "1", "accession": accession(1), "label": "no", "second_look": ""},
        {
            "position": "2",
            "accession": accession(2),
            "label": "borderline",
            "second_look": "",
        },
        {"position": "3", "accession": accession(3), "label": "yes", "second_look": ""},
    ]


@pytest.mark.parametrize(
    ("block", "problem"),
    [
        ("4 no, 5 no", "5 is not a number of the list"),
        ("1 yes, 4 no", "1 has a label already"),
        ("4 no, 2 perhaps", "cannot read '2 perhaps'"),
    ],
)
def test_a_block_with_a_problem_stores_nothing(sample_file, block, problem):
    sample_path, labels_path = sample_file / "sample.csv", sample_file / "labels.csv"
    label.store_block("1 no", sample_path, labels_path)
    before = labels_path.read_text()
    _, problems = label.store_block(block, sample_path, labels_path)
    assert problem in problems
    assert labels_path.read_text() == before


def test_the_columns_of_the_cut_file_are_those_a_look_writes():
    assert list(draw.cut_row(accession(1), [])) == CUT_COLUMNS


# The committed files


def test_the_committed_sample_has_the_parts_of_the_spec():
    sample = read_rows(SAMPLE_PATH)
    groups = [row["group"] for row in sample]
    assert (groups.count(draw.ROW), groups.count(draw.NO_WITH)) == (19, 15)
    assert groups.count(draw.NO_WITHOUT) == 6
    assert [int(row["position"]) for row in sample] == list(range(1, 41))
    # The order of the list is the mixed order, so it does not follow the groups
    names = [row["accession"] for row in sample]
    assert names == draw.mixed(names)


def test_the_committed_list_is_what_the_program_writes_from_the_sample():
    cut = {row["accession"]: row for row in read_rows(CUT_PATH)}
    page = draw.list_page(read_rows(SAMPLE_PATH), cut)
    assert LIST_PATH.read_text() == page
    links = [part for part in page.split("](")[1:] if part.startswith("http")]
    assert len(links) >= 40
    assert all(link.startswith("https://www.sec.gov/Archives/") for link in links)


# The second look


def second_look_world(tmp_path):
    sample = [
        filing(number) | {"position": number, "group": draw.ROW}
        for number in range(1, 4)
    ]
    labels = [
        {
            "position": number,
            "accession": accession(number),
            "label": first,
            "second_look": "",
        }
        for number, first in ((1, "no"), (2, "borderline"), (3, "no"))
    ]
    answers = {
        accession(1): {"label": "yes", "quote": "an AI lease", "document": "main.htm"},
        accession(2): {"label": "borderline", "quote": "a site", "document": "a.htm"},
        accession(3): {"label": "no", "quote": "", "document": ""},
    }
    write_rows(labels, tmp_path / "labels.csv", second_look.LABEL_COLUMNS)
    return sample, labels, answers


def test_only_filings_where_q_and_the_model_differ_get_a_second_look(tmp_path):
    sample, labels, answers = second_look_world(tmp_path)
    found = second_look.differences(sample, labels, answers)
    assert [(row["position"], row["q"], row["model"]) for row in found] == [
        (1, "no", "yes")
    ]
    text = second_look.listing(found, {accession(1): {"documents": "8-K=main.htm"}})
    assert 'Q "no", the model "yes"' in text
    assert 'The model\'s quote: "an AI lease"' in text
    assert "https://www.sec.gov/Archives/edgar/data/1/" in text


def test_nothing_is_compared_before_every_filing_has_its_first_label(tmp_path):
    sample, labels, answers = second_look_world(tmp_path)
    with pytest.raises(SystemExit, match="1 filings have no first label yet"):
        second_look.differences(sample, labels[:2], answers)


def test_the_second_look_is_stored_next_to_the_first_label(tmp_path):
    sample, labels, answers = second_look_world(tmp_path)
    found = second_look.differences(sample, labels, answers)
    path = tmp_path / "labels.csv"
    assert second_look.store_second_look("1 borderline", found, path)[1] == []
    first = read_rows(path)[0]
    assert (first["label"], first["second_look"]) == ("no", "borderline")

    before = path.read_text()
    for block, problem in (
        ("2 no", "2: Q and the model do not differ there"),
        ("1 yes", "1 has a label after the second look already"),
    ):
        assert problem in second_look.store_second_look(block, found, path)[1]
        assert path.read_text() == before


# The numbers file


def report_world(tmp_path, second_looks: dict[int, str]) -> dict:
    """Six filings: three rows of the page and three answers "no".

    Q's first label differs from the model's for the filings 1, 2 and 4.
    """
    groups = [draw.ROW, draw.ROW, draw.ROW, draw.NO_WITH, draw.NO_WITH, draw.NO_WITHOUT]
    model = ["yes", "borderline", "borderline", "no", "no", "no"]
    first = ["no", "no", "borderline", "yes", "no", "no"]
    sample = [
        filing(number) | {"position": number, "group": group}
        for number, group in enumerate(groups, start=1)
    ]
    labels = [
        {
            "position": number,
            "accession": accession(number),
            "label": label,
            "second_look": second_looks.get(number, ""),
        }
        for number, label in enumerate(first, start=1)
    ]
    cut = [
        {"accession": accession(number), "ai_word": "yes", "documents": "8-K=m.htm"}
        for number in range(1, 6)
    ]
    cut += [{"accession": accession(9), "ai_word": "no", "documents": "8-K=m.htm"}]
    cut += [{"accession": accession(6), "ai_word": "no", "documents": "8-K=m.htm"}]
    one_draw = {
        "seed": "7",
        "model": "haiku",
        "instructions": "abc",
        "answers_no": "50",
        "answers_no_sha256": "def",
    }
    write_rows(sample, tmp_path / "sample.csv", SAMPLE_COLUMNS)
    write_rows(labels, tmp_path / "labels.csv", second_look.LABEL_COLUMNS)
    write_rows(cut, tmp_path / "cut.csv", CUT_COLUMNS)
    write_rows([one_draw], tmp_path / "draw.csv", DRAW_COLUMNS)
    return {
        "sample_path": tmp_path / "sample.csv",
        "labels_path": tmp_path / "labels.csv",
        "draw_path": tmp_path / "draw.csv",
        "cut_path": tmp_path / "cut.csv",
        "answers": {
            accession(number): {"label": label, "quote": "", "document": ""}
            for number, label in enumerate(model, start=1)
        },
    }


def test_nothing_is_counted_before_the_second_look_is_complete(tmp_path):
    world = report_world(tmp_path, {1: "yes"})
    with pytest.raises(SystemExit, match="2 filings where Q and the model differ"):
        report.build_report(**world)


def test_the_numbers_count_the_first_label_and_the_label_after_the_second_look(
    tmp_path,
):
    world = report_world(tmp_path, {1: "yes", 2: "no", 4: "borderline"})
    text = report.build_report(**world)
    assert text == report.build_report(**world)
    for part in [
        "6 filings of 2026-12-01 to 2026-12-01, drawn with the seed 7",
        "The draw looked at 4 of them in random order: 2 hold an AI word, 2 do not.",
        "Before the second look: the same label for 3 of 6 filings (50.0 %).",
        "After the second look: the same label for 4 of 6 filings (66.7 %).",
        # The first row of the page: the model, Q at first, Q after the second look
        "| 1 | 2026-12-01 | Company 1 | yes | no | yes |",
        "| The same label as the model | 1 of 3 | 2 of 3 |",
        '| Q labels the row "no" | 2 | 1 |',
        # The answers "no": Q's "yes" and "borderline", first and after
        "| Both groups | 3 | 1 | 0 | 0 | 1 |",
        '- No. 4, Company 4 (2026-12-01): Q "yes" at first, "borderline" after',
        "| Q's label is now the model's | 1 |",
        "| Q kept his first label | 1 |",
        "| Q chose a third label | 1 |",
        '| Rows that Q labels "no" | 1 of 3 | 33.3 % |',
        '| T9 | 1 of the 3 rows labelled "no" by Q | 0 to 4 |',
        '| T10 | 0 of the 3 answers "no" labelled "yes" by Q | 0 |',
        "With Q's first labels the numbers are 2 of 3 for T9 and 1 of 3 for T10.",
    ]:
        assert part in text, part


def test_a_missed_deal_that_stays_after_the_second_look_moves_t10(tmp_path):
    world = report_world(tmp_path, {1: "yes", 2: "no", 4: "yes"})
    text = report.build_report(**world)
    assert '| T10 | 1 of the 3 answers "no" labelled "yes" by Q | 1 or more |' in text
    assert "The model misses deals." in text


def test_the_bands_of_t9_and_t10_are_those_of_the_spec():
    assert report.band_t9(4).startswith("The rows hold")
    assert report.band_t9(5).startswith("More than a quarter of the page")
    assert report.band_t10(0).startswith("Nothing missed in the sample")
    assert report.band_t10(1).startswith("The model misses deals")


def test_the_numbers_file_of_package_007_matches_the_data_files():
    # Fails if a label changed and the report was not run again (criterion 6).
    answers = second_look.model_answers(COPY)
    assert report.NUMBERS_PATH.read_text() == report.build_report(answers)


def test_the_thresholds_in_the_numbers_file_are_the_counts_of_the_label_file():
    # Counted here a second time, straight from the files and without report.py.
    groups = {row["accession"]: row["group"] for row in read_rows(SAMPLE_PATH)}
    final = {
        row["accession"]: row["second_look"] or row["label"]
        for row in read_rows(LABELS_Q_PATH)
    }
    rows_no = sum(
        final[name] == "no" for name, group in groups.items() if group == draw.ROW
    )
    missed = sum(
        final[name] == "yes" for name, group in groups.items() if group != draw.ROW
    )
    text = report.NUMBERS_PATH.read_text()
    assert f'| T9 | {rows_no} of the 19 rows labelled "no" by Q |' in text
    assert f'| T10 | {missed} of the 21 answers "no" labelled "yes" by Q |' in text


# The walkthrough

WALKTHROUGH_PATH = ROOT / "docs" / "walkthrough.md"
FOLLOWED_FILING = "0001104659-26-133026"
WHERE = re.compile(r'\*\*Where:\*\* `([^`]+)`, (function|section) [`"]([^`"]+)[`"]')
# A number the walkthrough gives, and the file and the words that hold it there
NUMBERS_IN_THE_WALKTHROUGH = [
    ("332 filings", "docs/extraction-numbers.md", "the rule: 332 filings"),
    (
        "22 of the 25",
        "docs/extraction-numbers.md",
        '| T6 | 22 of the 25 reference "yes"',
    ),
    (
        "0 of the 288",
        "docs/extraction-numbers.md",
        '| T7 | 0 of the 288 reference "no"',
    ),
    ("49 of 51 quotes", "docs/extraction-numbers.md", "| T8 | 49 of 51 quotes"),
    (
        "4 of 19 rows the model's label, after the second look 17 of 19",
        "docs/fresh-sample-numbers.md",
        "| The same label as the model | 4 of 19 | 17 of 19 |",
    ),
    ("216 filings listed, 216 fetched", "data/collector_runs.csv", ",216,216,0,"),
]


def stops_of_the_walkthrough() -> list[str]:
    """The text of each stop: from its heading "## 1. ..." to the next heading."""
    text = WALKTHROUGH_PATH.read_text()
    return re.split(r"\n## \d\. ", text.split("\n## Questions\n")[0])[1:]


def test_the_walkthrough_has_seven_stops_and_at_most_1500_words():
    assert len(stops_of_the_walkthrough()) == 7
    assert len(WALKTHROUGH_PATH.read_text().split()) <= 1500


def test_each_stop_names_a_file_and_a_function_or_section_that_exist():
    for stop in stops_of_the_walkthrough():
        [(file_name, kind, name)] = WHERE.findall(stop)
        text = (ROOT / file_name).read_text()
        if kind == "function":
            assert f"def {name}(" in text, f"{file_name} has no function {name}"
        else:
            assert f"\n## {name}\n" in text, f"{file_name} has no section {name}"
        assert stop.count("**Question:**") == 1
    # Every other file the walkthrough names is there too
    for name in re.findall(r"`([\w./-]+/[\w./-]+)`", WALKTHROUGH_PATH.read_text()):
        assert (ROOT / name).exists(), name


def test_every_line_the_walkthrough_shows_stands_in_the_data_file_it_names():
    blocks = re.findall(r"```\n(.+?)\n```", WALKTHROUGH_PATH.read_text(), re.DOTALL)
    assert len(blocks) == 7
    for block in blocks:
        file_name, *lines = block.splitlines()
        text = (ROOT / file_name).read_text()
        assert lines
        for line in lines:
            assert line in text, f"{file_name} does not hold: {line}"
            assert FOLLOWED_FILING in line or "Hut 8" in line or "2026-12-01" in line


def test_every_number_the_walkthrough_gives_stands_in_the_file_it_comes_from():
    walkthrough = WALKTHROUGH_PATH.read_text()
    for in_walkthrough, file_name, in_file in NUMBERS_IN_THE_WALKTHROUGH:
        assert in_walkthrough in walkthrough, in_walkthrough
        assert in_file in (ROOT / file_name).read_text(), in_file


# The check program

SPEC_TEXT = """# 007

Status: {status}

## Decisions needed

### The sample

{sample}

### How Q hands in his labels

In the chat.

### Thresholds

T9 and T10.

## Open questions
"""
LABELS_HEADER = "position,accession,label,second_look\n"


def history_world(tmp_path):
    """A repository where the spec is approved, then the list is written."""
    root = new_repository(tmp_path / "repository")
    spec = {"status": "draft", "sample": "40 filings."}
    commit(root, "the spec", files={check.SPEC: SPEC_TEXT.format(**spec)})
    spec["status"] = "approved"
    commit(root, "approved", files={check.SPEC: SPEC_TEXT.format(**spec)})
    commit(root, "the list", files={check.LIST: "the list\n"})
    return root, spec


def test_the_check_finds_a_fixed_part_of_the_spec_that_changed_after_approval(
    tmp_path,
):
    root, spec = history_world(tmp_path)
    ok, detail = check.spec_unchanged(root)
    assert ok and "3 parts compared" in detail

    spec["sample"] = "30 filings."
    commit(root, "smaller", files={check.SPEC: SPEC_TEXT.format(**spec)})
    ok, detail = check.spec_unchanged(root)
    assert not ok and '"The sample" changed after the approval' in detail


def test_the_check_finds_a_list_that_is_older_than_the_approval(tmp_path):
    root = new_repository(tmp_path / "repository")
    draft = SPEC_TEXT.format(status="draft", sample="40 filings.")
    commit(root, "the spec and the list", files={check.SPEC: draft, check.LIST: "x\n"})
    approved = draft.replace("Status: draft", "Status: approved")
    commit(root, "approved", files={check.SPEC: approved})
    ok, detail = check.spec_unchanged(root)
    assert not ok and "the list is not newer than the approval" in detail


def test_the_check_finds_a_comparison_before_the_last_first_label(tmp_path):
    root = new_repository(tmp_path / "repository")
    commit(root, "one label", files={check.LABELS: LABELS_HEADER + "1,a,no,\n"})
    both = LABELS_HEADER + "1,a,no,\n2,b,yes,\n"
    commit(root, "both labels", files={check.LABELS: both})
    commit(root, "the numbers", files={check.NUMBERS: "numbers\n"})
    ok, detail = check.labels_before_comparison(root, 2)
    assert ok and "2 first labels complete" in detail
    assert check.no_label_changed(root) == (
        True,
        "2 commits of the label file compared",
    )

    # The same, but the numbers file comes with the last label, not after it
    early = new_repository(tmp_path / "early")
    commit(early, "one label", files={check.LABELS: LABELS_HEADER + "1,a,no,\n"})
    commit(early, "both", files={check.LABELS: both, check.NUMBERS: "numbers\n"})
    ok, detail = check.labels_before_comparison(early, 2)
    assert not ok and "the numbers file is not newer" in detail
    assert f"{check.NUMBERS} was there before the last first label" in detail


def test_the_check_finds_a_label_that_changed_after_its_commit(tmp_path):
    root = new_repository(tmp_path / "repository")
    commit(root, "a label", files={check.LABELS: LABELS_HEADER + "1,a,no,\n"})
    commit(root, "second look", files={check.LABELS: LABELS_HEADER + "1,a,no,yes\n"})
    assert check.no_label_changed(root)[0]
    commit(root, "changed", files={check.LABELS: LABELS_HEADER + "1,a,yes,yes\n"})
    ok, detail = check.no_label_changed(root)
    assert not ok and "changed the first label of a" in detail


def test_without_the_history_the_lines_on_the_commits_are_not_checked(tmp_path):
    root, _ = history_world(tmp_path)
    copy = tmp_path / "copy"
    git(tmp_path, "clone", "-q", "--depth", "1", root.as_uri(), str(copy))
    for line in (
        check.spec_unchanged(copy),
        check.labels_before_comparison(copy, 2),
        check.no_label_changed(copy),
    ):
        assert line == (None, "the history of git is not here")


def test_fetched_files_that_are_still_there_fail_the_check(tmp_path):
    assert check.cache_is_empty(tmp_path / "cache") == (True, "no fetched file is kept")
    (tmp_path / "cache" / "cuts").mkdir(parents=True)
    (tmp_path / "cache" / "cuts" / "a.json").write_text("{}")
    ok, detail = check.cache_is_empty(tmp_path / "cache")
    assert not ok and "1 fetched files are still in cache/" in detail


def test_the_committed_files_pass_every_check(capsys, monkeypatch):
    # The lines on the order of the commits end in "not checked" where the
    # history is not there, as on the machine that runs the checks at GitHub.
    # The check reads the database. Here it reads the copy of its tables
    monkeypatch.setattr(check, "open_store", lambda: COPY)
    assert check.main() == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 11
    assert all(line.endswith(("... ok", "... not checked")) for line in lines)
