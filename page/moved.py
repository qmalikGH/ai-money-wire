"""The small page at the old address of the report (spec 024, decision 6).

The report of 2026-12-14 stood at page/site/report.html until it was removed.
Someone may have saved or shared its address, so this page says where to look.
"""

from page.frame import (
    FILINGS_PAGE,
    HOME_PAGE,
    NAME,
    back_part,
    document,
    footer_part,
    link,
)


def moved_page() -> str:
    body = [
        *back_part(),
        '<main class="text">',
        "<h1>This page is gone</h1>",
        (
            "<p>The report with the detailed map stood here until the end of "
            "December 2026. Its deals are on two other pages:</p>"
        ),
        "<ul>",
        (
            f"<li>{link(HOME_PAGE, 'The start page')}: who pays whom in the AI boom, "
            "with the latest deals and a map</li>"
        ),
        (
            f"<li>{link(FILINGS_PAGE, 'All filings')}: every deal with the quote it "
            "rests on and a link to its filing</li>"
        ),
        "</ul>",
        "</main>",
        *footer_part(),
    ]
    return document(f"This page is gone · {NAME}", body)
