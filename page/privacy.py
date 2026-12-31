"""The privacy notice of AI Money Wire (spec 005), drafted by Claude for Q to check.

page.build writes it into page/site/privacy.html. It names no person: for who
is responsible, it points to the legal notice. What it says about GitHub comes
from GitHub's documentation of Pages and from its privacy statement, as read
on 2026-12-06. This is not legal advice.
"""

from page.frame import LEGAL_PAGE, NAME, back_part, document, footer_part, link

GITHUB_PRIVACY_STATEMENT = (
    "https://docs.github.com/en/site-policy/privacy-policies/"
    "github-general-privacy-statement"
)


def privacy_page() -> str:
    body = [
        *back_part(),
        '<main class="text">',
        "<h1>Privacy notice</h1>",
        "<p>As of 2026-12-31.</p>",
        "<h2>Who is responsible</h2>",
        (
            f"<p>The person named in the {link(LEGAL_PAGE, 'legal notice')} "
            "publishes this site and is responsible for it under the EU's General "
            "Data Protection Regulation (GDPR). You can write to them at the "
            "address given there.</p>"
        ),
        "<h2>What this site does not do</h2>",
        ("<p>The site sets no cookie and has no form.</p>"),
        (
            "<p>The start page runs scripts that are part of the page itself. They "
            "draw its charts and its map in your browser from the data in the page. "
            "The font, Inter, is part of the page too. The scripts store nothing in "
            "your browser and send no data about you: the page tells your browser "
            "not to let them connect to any address.</p>"
        ),
        (
            "<p>The page “All deals” runs its own script and the two scripts of the "
            "map library MapLibre, all part of the site and from the same "
            "address. They draw the charts and the map in your browser from the "
            "data in the page. When the map opens, and while you move or zoom it, "
            "your browser loads the parts of the map it needs and the letters of "
            "the place names from the same address, and GitHub sees these "
            "requests like any other request for a page of the site. The scripts "
            "store nothing in your browser and "
            "send no data about you: the pages tell your browser not to let them "
            "connect to any other address.</p>"
        ),
        (
            "<p>The site makes your browser load "
            "nothing from another address: no font, no picture, no counter. The "
            "publisher collects no data about visitors and keeps no statistics "
            "of visits.</p>"
        ),
        "<h2>What GitHub processes</h2>",
        (
            "<p>The site is hosted on GitHub Pages, a service of GitHub, Inc. in "
            "the United States. When you open a page, your browser sends GitHub "
            "what every request to a web server carries: your IP address, the "
            "address of the page, the time, and usually the name of your browser "
            "and the address of the page you came from. GitHub needs these data to "
            "deliver the page. GitHub states in its documentation that it logs and "
            "stores the IP address of every visitor for security purposes.</p>"
        ),
        (
            "<p>The publisher uses GitHub Pages out of a legitimate interest: to "
            "publish this site securely and at no cost (Art. 6(1)(f) GDPR). The "
            "publisher has no access to GitHub's logs.</p>"
        ),
        (
            "<p>GitHub may process these data in the United States. According to "
            "its privacy statement, GitHub complies with the EU-U.S. Data Privacy "
            "Framework and relies on the standard contractual clauses of the "
            "European Commission. How long GitHub keeps the data depends, as the "
            "statement says, on the purpose and on legal obligations. More in the "
            f"{link(GITHUB_PRIVACY_STATEMENT, 'GitHub General Privacy Statement')}."
            "</p>"
        ),
        "<h2>Links to other websites</h2>",
        (
            "<p>The site links to the website of the SEC (sec.gov) and to GitHub "
            "(github.com). When you follow a link, that website processes your "
            "data under its own privacy notice.</p>"
        ),
        "<h2>People in the filings</h2>",
        (
            "<p>The site shows facts about companies from their public filings "
            "with the SEC. Before a quote is published, a program asks a language "
            "model whether it names a person. A quote that does is left out. The "
            "same is asked about the name of the other side of a deal: a name that "
            "is the name of a person is left out. No person reads a quote or a "
            "name before it is published.</p>"
        ),
        "<h2>Your rights</h2>",
        (
            "<p>Under the GDPR, as far as its conditions are met, you have the "
            "right of access (Art. 15), to rectification (Art. 16), to erasure "
            "(Art. 17) and to restriction of processing (Art. 18), and you may "
            "object to processing that rests on a legitimate interest (Art. 21). "
            "You may also lodge a complaint with a data protection authority "
            "(Art. 77), in particular in the EU country where you live or work.</p>"
        ),
        (
            "<p>The publisher holds no data about visitors, so a request about "
            "GitHub's logs is best sent to GitHub. You can also write to the "
            "publisher at the address in the legal notice.</p>"
        ),
        "</main>",
        *footer_part(),
    ]
    return document(f"Privacy notice · {NAME}", body)
