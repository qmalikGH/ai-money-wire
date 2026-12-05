"""Plain text from a filing, for reading, for the quote check and for measuring length.

The SEC keeps every filing as one text file, the complete submission. It holds
each document of the filing between <DOCUMENT> and </DOCUMENT>: the main
document (type 8-K or 8-K/A) and the exhibits (types EX-...). Most documents
are HTML. This module splits the file into its documents and turns each into
plain text.
"""

import re
from dataclasses import dataclass
from html.parser import HTMLParser

# Documents that hold no text to read: pictures, packed files, XBRL data
NOT_TEXT = ("GRAPHIC", "ZIP", "EXCEL", "PDF", "JSON", "XML", "EX-101")

# Tags after which a new line starts. Other tags, like <span> or <b>, can sit
# in the middle of a word, so they add nothing.
LINE_BREAKING_TAGS = {
    "p", "div", "br", "tr", "li", "table", "h1", "h2", "h3", "h4", "h5", "h6",
    "title", "center", "blockquote", "pre", "ul", "ol",
}  # fmt: skip
CELL_TAGS = {"td", "th"}
SKIPPED_TAGS = {"script", "style", "head"}


@dataclass
class Document:
    type: str
    file_name: str
    text: str


class _TextCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skipping = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIPPED_TAGS:
            self.skipping += 1
        elif tag in LINE_BREAKING_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIPPED_TAGS:
            self.skipping = max(0, self.skipping - 1)
        elif tag in LINE_BREAKING_TAGS:
            self.parts.append("\n")
        elif tag in CELL_TAGS:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.skipping:
            self.parts.append(data)


def html_to_text(html: str) -> str:
    collector = _TextCollector()
    collector.feed(html)
    collector.close()
    lines = (" ".join(line.split()) for line in "".join(collector.parts).split("\n"))
    return "\n".join(line for line in lines if line)


def split_submission(submission: str) -> list[Document]:
    """The documents of a complete submission, each as plain text."""
    documents = []
    for block in re.findall(r"<DOCUMENT>(.*?)</DOCUMENT>", submission, re.DOTALL):
        document_type = _field(block, "TYPE")
        if document_type.startswith(NOT_TEXT):
            continue
        body = re.search(r"<TEXT>(.*?)</TEXT>", block, re.DOTALL)
        content = body.group(1) if body else ""
        if re.search(r"<html|<body|<p[ >]|<div", content[:5000], re.IGNORECASE):
            content = html_to_text(content)
        else:
            content = "\n".join(" ".join(line.split()) for line in content.splitlines())
        documents.append(Document(document_type, _field(block, "FILENAME"), content))
    return documents


def _field(block: str, name: str) -> str:
    found = re.search(rf"<{name}>([^\n<]*)", block)
    return found.group(1).strip() if found else ""


def squeeze_spaces(text: str) -> str:
    """Every run of spaces and line breaks becomes one space."""
    return " ".join(text.split())
