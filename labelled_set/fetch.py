"""Fetch every filing of the labelled set, and measure its cut.

Usage:
    python -m labelled_set.fetch

Fetches the complete submission of every filing in data/labelled_set.csv,
one request per filing, into labelled_set/cache. The cut is what Claude
labels from and what Phase 1 reads (spec 002, "The cut"): the main document
and the press releases (exhibits 99).

Writes:
- labelled_set/cache/text/<accession>.txt: the plain text of the cut, for
  reading while labelling. It stays in the cache, which git ignores.
- data/cut.csv: for every filing, the characters of plain text in the cut,
  and whether the cut holds one of the AI words. The AI words only decide
  which filings Q gets (sample.py). They filter nothing else.

The AI words of spec 002, and how they are matched:

- "AI" as a word of its own, in capitals
- "artificial intelligence", "GPU", "data center", "data centre",
  "machine learning", "compute", in any case, each as a word or words of its
  own, also with a plural "s" ("GPUs", "data centers"). So "computer" and
  "computing" are not "compute".
"""

import re
import sys

from labelled_set.files import (
    CUT_PATH,
    SET_PATH,
    TEXT_FOLDER,
    read_rows,
    sec_client,
    write_rows,
)
from source_check.filings import documents, readable_text
from source_check.length import MAIN_TYPES
from source_check.sec_client import ContactStringMissing, read_contact_string
from source_check.text import Document

CUT_COLUMNS = ["accession", "characters", "ai_word"]

AI_IN_CAPITALS = re.compile(r"\bAI\b")
OTHER_AI_WORDS = re.compile(
    r"\b(artificial intelligence|GPU|data center|data centre|machine learning|compute)s?\b",
    re.IGNORECASE,
)


def cut(docs: list[Document]) -> list[Document]:
    """The main document and the press releases (exhibits 99) of a filing."""
    return [d for d in docs if d.type in MAIN_TYPES or d.type.startswith("EX-99")]


def holds_ai_word(text: str) -> bool:
    # Words split across two lines count too.
    text = " ".join(text.split())
    return bool(AI_IN_CAPITALS.search(text) or OTHER_AI_WORDS.search(text))


def main() -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2

    client = sec_client("fetch", contact_string)
    TEXT_FOLDER.mkdir(parents=True, exist_ok=True)
    rows = []
    for filing in read_rows(SET_PATH):
        accession = filing["accession"]
        docs = cut(documents(client, filing["cik"], accession))
        if not any(d.type in MAIN_TYPES for d in docs):
            raise RuntimeError(f"{accession}: no main document of type 8-K")
        (TEXT_FOLDER / f"{accession}.txt").write_text(readable_text(accession, docs))
        text = "\n".join(d.text for d in docs)
        rows.append(
            {
                "accession": accession,
                "characters": sum(len(d.text) for d in docs),
                "ai_word": "yes" if holds_ai_word(text) else "no",
            }
        )

    write_rows(rows, CUT_PATH, CUT_COLUMNS)
    print(
        f"Run {client.run}: {len(rows)} filings, {client.requests_sent} requests, "
        f"{sum(r['ai_word'] == 'yes' for r in rows)} with an AI word in the cut"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
