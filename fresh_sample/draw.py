"""Draw the fresh sample of spec 007, and write the list Q labels from.

Usage:
    python -m fresh_sample.draw

The sample (spec 007, "The sample", option A): 40 filings of 2026-12-01 to
12-04, from the answers of the chosen model.

- the 19 rows of the page: every answer "yes" and "borderline" whose quote
  was found
- 15 answers "no" whose text holds an AI word of package 002
- 6 answers "no" whose text holds none

How the "no" are drawn: the program sorts the answers "no" by accession
number, mixes them with the seed 20261207, and looks at them one by one,
until it has the first 15 with an AI word and the first 6 without. To look at
a filing it fetches its cut from the SEC, as the answer program does: the
main document and the press releases (exhibits 99). So it fetches about 60
of the 782 "no", and not all of them.

Every filing it looked at gets a row in data/cut.csv, at once. A run that
stopped goes on where it stopped, and a later run finds every filing there
and sends no request. A filing that cannot be fetched ends the run, and
nothing is drawn: leaving it out would change the sample.

The 40 filings are then sorted by accession number and mixed with the same
seed. That is the order of Q's list, so the list does not show which filings
are rows of the page.

Writes data/draw.csv, data/sample.csv and docs/fresh-sample-list.md. Running
it again changes no file.
"""

import hashlib
import random
import sys
from pathlib import Path

from database.store import StoreError, open_store
from extraction.answer import cut_of
from extraction.files import MODELS, read_prices
from extraction.report import (
    chosen_model,
    model_results,
    read_measurement,
)
from fresh_sample.files import (
    CUT_COLUMNS,
    CUT_PATH,
    DRAW_COLUMNS,
    DRAW_PATH,
    LIST_PATH,
    NO_WITH,
    NO_WITHOUT,
    ROW,
    SAMPLE_COLUMNS,
    SAMPLE_DAYS,
    SAMPLE_PATH,
    append_row,
    read_rows,
    sec_client,
    write_rows,
)
from labelled_set.fetch import holds_ai_word
from page.build import read_answers, read_filings, table_rows
from source_check.coverage import primary_document_address
from source_check.length import MAIN_TYPES
from source_check.sec_client import (
    ContactStringMissing,
    RunEnded,
    read_contact_string,
)
from source_check.text import Document

SEED = 20261207
NO_WITH_AI_WORD = 15
NO_WITHOUT_AI_WORD = 6


class DrawStopped(Exception):
    """The draw could not be finished. Nothing was drawn."""


# What the sample is drawn from


SAMPLE_FORMS = ("8-K", "8-K/A")


def december_answers(store) -> tuple[str, str, list[dict], dict[str, dict]]:
    """The chosen model, the checksum of its instructions, its answers for the
    four days of December, and the filings of the Collector, from the tables
    answers and filings."""
    measurement = read_measurement()
    model = chosen_model(model_results(measurement, read_prices()))
    if model is None:
        raise DrawStopped("No model is chosen (spec 004), so there are no answers.")
    filings = read_filings(store)
    answers = [
        answer
        for answer in read_answers(store, model, measurement["instructions"])
        if filings[answer["accession"]]["day"] in SAMPLE_DAYS
        # Spec 007 drew from the 8-Ks. The 6-Ks and 10-Qs of these days came
        # with spec 011, after the draw.
        and filings[answer["accession"]]["form"] in SAMPLE_FORMS
    ]
    return model, measurement["instructions"], answers, filings


def rows_of_the_page(answers: list[dict], filings: dict[str, dict]) -> list[str]:
    """The answers the page shows, by accession number."""
    return sorted(row["accession"] for row in table_rows(answers, filings))


def answers_no(answers: list[dict]) -> list[str]:
    """The answers "no", by accession number."""
    return sorted(
        answer["accession"]
        for answer in answers
        if answer["status"] == "answered" and answer["label"] == "no"
    )


def mixed(accessions: list[str]) -> list[str]:
    """The accession numbers in the random order that the seed fixes."""
    order = sorted(accessions)
    random.Random(SEED).shuffle(order)
    return order


def fingerprint(accessions: list[str]) -> str:
    """A checksum of a list of accession numbers, to see later if it changed."""
    return hashlib.sha256("\n".join(sorted(accessions)).encode()).hexdigest()[:16]


# Looking at one filing


def cut_row(accession: str, docs: list[Document]) -> dict:
    text = " ".join(doc.text for doc in docs)
    return {
        "accession": accession,
        "ai_word": "yes" if holds_ai_word(text) else "no",
        "documents": " ".join(f"{doc.type}={doc.file_name}" for doc in docs),
    }


class Looker:
    """Looks at filings: from data/cut.csv, or else from the SEC.

    The client for the SEC is made when the first filing has to be fetched,
    so a run that finds every filing in cut.csv needs no contact string.
    """

    def __init__(self, filings: dict[str, dict], cut_path: Path, make_client):
        self.filings = filings
        self.cut_path = Path(cut_path)
        self.make_client = make_client
        self.client = None
        self.cut = {row["accession"]: row for row in read_rows(cut_path)}

    def look_at(self, accession: str) -> dict:
        if accession in self.cut:
            return self.cut[accession]
        if self.client is None:
            self.client = self.make_client()
        filing = self.filings[accession]
        docs, reason = cut_of(self.client, filing)
        if reason:
            raise DrawStopped(f"{accession}: {reason}")
        row = cut_row(accession, docs)
        append_row(row, self.cut_path, CUT_COLUMNS)
        self.cut[accession] = row
        return row


# The draw


def draw_no(order: list[str], look_at) -> dict[str, str]:
    """The group of each drawn "no": the first 15 with an AI word, the first 6 without."""
    groups = {}
    for accession in order:
        with_word = sum(group == NO_WITH for group in groups.values())
        without = sum(group == NO_WITHOUT for group in groups.values())
        if with_word == NO_WITH_AI_WORD and without == NO_WITHOUT_AI_WORD:
            return groups
        has_word = look_at(accession)["ai_word"] == "yes"
        if has_word and with_word < NO_WITH_AI_WORD:
            groups[accession] = NO_WITH
        elif not has_word and without < NO_WITHOUT_AI_WORD:
            groups[accession] = NO_WITHOUT
    counts = [list(groups.values()).count(group) for group in (NO_WITH, NO_WITHOUT)]
    if counts != [NO_WITH_AI_WORD, NO_WITHOUT_AI_WORD]:
        raise DrawStopped(
            f'The answers "no" ran out: {counts[0]} with an AI word, '
            f"{counts[1]} without."
        )
    return groups


def sample_rows(groups: dict[str, str], filings: dict[str, dict]) -> list[dict]:
    """The sample in the mixed order of Q's list, numbered from 1."""
    rows = []
    for position, accession in enumerate(mixed(list(groups)), start=1):
        filing = filings[accession]
        rows.append(
            {
                "position": position,
                "accession": accession,
                "cik": filing["cik"],
                "day": filing["day"],
                "company": filing["company"],
                "form": filing["form"],
                "group": groups[accession],
            }
        )
    return rows


def draw(answers: list[dict], filings: dict[str, dict], look_at) -> list[dict]:
    """The 40 filings of the sample. Looks at every filing it draws."""
    groups = {}
    for accession in rows_of_the_page(answers, filings):
        look_at(accession)
        groups[accession] = ROW
    groups.update(draw_no(mixed(answers_no(answers)), look_at))
    return sample_rows(groups, filings)


# The list for Q


def document_links(row: dict, documents: str) -> str:
    """One link per document of the cut, named so Q knows what he opens."""
    links = []
    for document in documents.split():
        kind, _, file_name = document.partition("=")
        name = (
            "main document"
            if kind in MAIN_TYPES
            else kind.lower().replace("ex-", "exhibit ")
        )
        address = primary_document_address(row["cik"], row["accession"], file_name)
        links.append(f"[{name}]({address})")
    return " · ".join(links)


LIST_INTRO = """# Fresh sample: the list for Q

{count} filings of 2026-12-01 to 2026-12-04, in a mixed order (spec 007). A program writes this file: `python -m fresh_sample.draw`.

How to label:

1. Read the rule first: [`ai-deal-rule.md`](ai-deal-rule.md).
2. For each filing, open the documents linked here and nothing else. They are what the model read: the main document and the exhibits 99, which are mostly press releases.
3. Decide: "yes", "borderline" or "no".
4. Write the labels to Claude in the chat, in blocks of ten, for example "1 no, 2 borderline, 3 no".

Until the last label is stored, do not open the page, the answers file or the sample file. They show what the model answered.

| No. | Company | Filed | Form | Documents |
|---|---|---|---|---|
"""


def list_page(sample: list[dict], cut: dict[str, dict]) -> str:
    """Q's list: the filings in mixed order, with links, without any answer."""
    lines = []
    for row in sample:
        company = row["company"].replace("|", "\\|")
        links = document_links(row, cut[row["accession"]]["documents"])
        lines.append(
            f"| {row['position']} | {company} | {row['day']} | {row['form']} "
            f"| {links} |"
        )
    return LIST_INTRO.format(count=len(sample)) + "\n".join(lines) + "\n"


def main() -> int:
    def make_client():
        return sec_client("draw", read_contact_string())

    try:
        model, instructions, answers, filings = december_answers(open_store())
        looker = Looker(filings, CUT_PATH, make_client)
        sample = draw(answers, filings, looker.look_at)
    except (DrawStopped, ContactStringMissing, RunEnded, StoreError) as problem:
        print(f"{problem} Nothing was drawn.", file=sys.stderr)
        return 1

    no = answers_no(answers)
    drawn_from = {
        "seed": SEED,
        "model": model,
        "instructions": instructions,
        "answers_no": len(no),
        "answers_no_sha256": fingerprint(no),
    }
    write_rows([drawn_from], DRAW_PATH, DRAW_COLUMNS)
    write_rows(sample, SAMPLE_PATH, SAMPLE_COLUMNS)
    LIST_PATH.write_text(list_page(sample, looker.cut))

    requests = looker.client.requests_sent if looker.client else 0
    groups = [row["group"] for row in sample]
    print(
        f"{len(sample)} filings drawn with {MODELS[model][1]}: "
        f"{groups.count(ROW)} rows of the page, {groups.count(NO_WITH)} "
        f'"no" with an AI word, {groups.count(NO_WITHOUT)} "no" without. '
        f"{len(looker.cut)} filings looked at, {requests} requests to the SEC "
        "in this run."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
