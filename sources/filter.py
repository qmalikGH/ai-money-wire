"""The filter of the 10-Q (spec 011, "The filter of the 10-Q").

A 10-Q is long, and a deal stands in a few of its paragraphs. Before the
model reads a 10-Q, this filter keeps the paragraphs of the main document
that a deal can stand in and drops the rest. It costs nothing to run.

A paragraph is a line of the plain text, as source_check.text makes it: a
paragraph, a heading or a table row of the filing. A paragraph is kept if it
holds

- a word of an agreement: "agreement", "entered into", "commitment",
  "committed", "contract", "invest", "lease" or "purchase", in any case, also
  with an ending ("agreements", "investment", "purchased"), and
- either an amount of money (a dollar sign with a number, or a number with
  "million" or "billion"), or an AI word of package 002 (labelled_set.fetch).

An AI word alone is not asked for: the quote of the AMD deal in package 001,
"investment commitments of up to $5.0 billion", holds none.

At most MAX_CHARACTERS are kept. If more paragraphs pass, those with an AI
word are taken first, then the others, each group in the order of the
filing, and a paragraph that no longer fits is left out. The paragraphs that
are kept stay in the order of the filing.
"""

import re

from labelled_set.fetch import holds_ai_word

MAX_CHARACTERS = 60_000

AGREEMENT_WORD = re.compile(
    r"\b(agreement|entered into|commitment|committed|contract|invest|lease|purchase)",
    re.IGNORECASE,
)
AMOUNT = re.compile(
    r"\$\s?\d|\d\s?(million|billion)\b",
    re.IGNORECASE,
)


def passes(paragraph: str) -> bool:
    """Whether a paragraph holds a word of an agreement and an amount or an AI word."""
    paragraph = " ".join(paragraph.split())
    if not AGREEMENT_WORD.search(paragraph):
        return False
    return bool(AMOUNT.search(paragraph)) or holds_ai_word(paragraph)


def kept_paragraphs(text: str, max_characters: int = MAX_CHARACTERS) -> str:
    """The paragraphs of a text that pass, at most max_characters, one per line."""
    lines = [line for line in text.split("\n") if line.strip()]
    passing = [number for number, line in enumerate(lines) if passes(line)]
    with_ai_word = [number for number in passing if holds_ai_word(lines[number])]
    without = [number for number in passing if number not in set(with_ai_word)]

    chosen = set()
    used = 0
    for number in with_ai_word + without:
        # Each kept line adds a line break after it.
        size = len(lines[number]) + 1
        if used + size > max_characters:
            continue
        chosen.add(number)
        used += size
    return "\n".join(lines[number] for number in sorted(chosen))
