"""Writes the page of the legal notice of AI Money Wire (spec 005).

Usage:
    LEGAL_NOTICE="..." python -m page.legal

The legal notice names the person who publishes the site, with the postal
address the law asks for. So its text is a secret of the repository: it is
never committed and never printed (CLAUDE.md, "Personal data"). The workflow
that publishes the site runs this program with the secret in the variable
LEGAL_NOTICE. The program writes page/site/legal.html, which git ignores.

Without a text it writes nothing and fails, so the site is never published
without its legal notice (criterion 13).

In the text, an empty line starts a new paragraph, and a line break stays a
line break. The text goes through html.escape, so it shows as written.
"""

import os
import re
import sys
from html import escape
from pathlib import Path

from page.frame import NAME, back_part, document, footer_part

LEGAL_PATH = Path(__file__).parent / "site" / "legal.html"


def notice_part(text: str) -> list[str]:
    """The text as paragraphs, each line of it on a line of its own."""
    paragraphs = re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip())
    return [
        "<p>"
        + "<br>\n".join(escape(line.strip()) for line in paragraph.splitlines())
        + "</p>"
        for paragraph in paragraphs
    ]


def legal_page(text: str) -> str:
    body = [
        *back_part(),
        '<main class="text">',
        "<h1>Legal notice</h1>",
        *notice_part(text),
        "</main>",
        *footer_part(),
    ]
    return document(f"Legal notice · {NAME}", body)


def main() -> int:
    text = os.environ.get("LEGAL_NOTICE", "")
    if not text.strip():
        print(
            "The legal notice is empty, so its page is not written and the site "
            "is not published. Save it as the secret LEGAL_NOTICE of the "
            "repository."
        )
        return 1
    LEGAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    LEGAL_PATH.write_text(legal_page(text))
    print("written: page/site/legal.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
