"""Tests for turning filings into text and for the quote check."""

from source_check.quotes import quote_is_in
from source_check.text import Document, html_to_text, split_submission

SUBMISSION = """<SEC-DOCUMENT>0000000001-26-000001.txt
<SEC-HEADER>header</SEC-HEADER>
<DOCUMENT>
<TYPE>8-K
<SEQUENCE>1
<FILENAME>main.htm
<TEXT>
<html><body><p>Item 1.01 Entry into a <b>Material</b> Definitive Agreement</p>
<p>The Company signed a lease for an AI data&nbsp;center.</p></body></html>
</TEXT>
</DOCUMENT>
<DOCUMENT>
<TYPE>GRAPHIC
<SEQUENCE>2
<FILENAME>logo.jpg
<TEXT>
begin 644 logo.jpg
</TEXT>
</DOCUMENT>
<DOCUMENT>
<TYPE>EX-99.1
<SEQUENCE>3
<FILENAME>press.txt
<TEXT>
The   agreement covers
200 megawatts.
</TEXT>
</DOCUMENT>
</SEC-DOCUMENT>
"""


def test_html_becomes_lines_of_text_without_breaking_words():
    html = "<p>Entry into a Mat<span>erial</span> Agreement</p><p>Second</p>"
    assert html_to_text(html) == "Entry into a Material Agreement\nSecond"


def test_scripts_and_styles_are_left_out():
    html = "<style>p {color: red}</style><p>Text</p><script>x = 1</script>"
    assert html_to_text(html) == "Text"


def test_a_submission_splits_into_its_text_documents():
    documents = split_submission(SUBMISSION)
    assert [(d.type, d.file_name) for d in documents] == [
        ("8-K", "main.htm"),
        ("EX-99.1", "press.txt"),
    ]
    assert "Entry into a Material Definitive Agreement" in documents[0].text


def test_a_quote_is_found_when_only_spaces_and_line_breaks_differ():
    documents = split_submission(SUBMISSION)
    assert quote_is_in("a lease for an AI data center.", documents)
    assert quote_is_in("The agreement covers 200 megawatts.", documents)


def test_a_quote_with_one_word_changed_is_not_found():
    documents = split_submission(SUBMISSION)
    assert not quote_is_in("a lease for a GPU data center.", documents)


def test_a_quote_must_stand_in_one_document():
    documents = [
        Document("8-K", "a.htm", "first half"),
        Document("EX-99.1", "b.htm", "second"),
    ]
    assert not quote_is_in("half second", documents)
