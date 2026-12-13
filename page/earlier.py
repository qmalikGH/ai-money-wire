"""The page "Earlier deals" of AI Money Wire (spec 010).

page.build writes it into page/site/earlier.html. It shows the deals that two
public lists record from before the main page starts, each with the list it
comes from, and the sample that Claude checked against the filings at the
SEC. Unlike the rows of the main page, these rows have no quote from a filing:
spec 010 decided this exception, and CLAUDE.md records it.

Every value comes from the files in earlier/data/, read through earlier.report.
"""

from collections.abc import Callable
from html import escape
from pathlib import Path

from collector.files import read_rows
from deals.companies import earlier_names, shown_of_names, value_text
from deals.files import COMPANIES_NAME, EARLIER_NAMES_NAME
from deals.files import DATA_FOLDER as DEALS_DATA_FOLDER
from earlier import report
from earlier.files import (
    CHECKS_PATH,
    DEALS_PATH,
    LICENCE_ADDRESS,
    LISTS,
    PAGE_STARTS,
    SOURCES_PATH,
)
from page.frame import (
    NAME,
    REPOSITORY,
    back_part,
    card,
    document,
    footer_part,
    link,
)

EARLIER_NUMBERS = f"{REPOSITORY}/blob/main/docs/earlier-numbers.md"
EARLIER_METHOD = f"{REPOSITORY}/blob/main/docs/earlier.md"
NOT_CHECKED = "not checked"


def read_names(folder: Path = DEALS_DATA_FOLDER) -> Callable[[dict], str]:
    """Who is on which side of an earlier deal, the companies by their one name.

    The names come from deals/data (spec 012). A value that names no company
    stays in the words of its list.
    """
    earlier = earlier_names(read_rows(Path(folder) / EARLIER_NAMES_NAME))
    shown = shown_of_names(read_rows(Path(folder) / COMPANIES_NAME))

    def companies_text(deal: dict) -> str:
        parts = []
        for column in ("provider", "buyer", "financiers"):
            if deal[column]:
                parts.append(f"{column}: {value_text(deal[column], earlier, shown)}")
        return "; ".join(parts) or "not stated"

    return companies_text


def lists_part(sources: list[dict]) -> list[str]:
    lines = ["<ul>"]
    for source in sources:
        about = LISTS[source["list"]]
        lines.append(
            f"<li>{link(about['page'], about['name'])}, kept by "
            f"{escape(about['keeper'])}, under the licence "
            f"{link(LICENCE_ADDRESS, source['licence'])}. Copied on "
            f"{escape(source['read_at'][:10])}.</li>"
        )
    return [*lines, "</ul>"]


def result_sentence(result: dict) -> str:
    return (
        f"Of the {result['with_filing']} deals of the sample for which a filing was "
        f"found, {result['agrees']} agreed with it ({result['percent']} %): the "
        "filing names the same companies, the same amount and a date within 30 "
        f"days. {result['differs']} differed. For {result['no_filing']} no filing "
        "was found; they count apart."
    )


def intro_part(sources: list[dict], result: dict) -> list[str]:
    return [
        (
            f"<p>AI deals announced before {escape(PAGE_STARTS)}, the day the main "
            "page starts. They come from two public lists, not from the filings, "
            "and each is shown as its list records it, with the companies by the "
            "names this site uses for them:</p>"
        ),
        *lists_part(sources),
        (
            "<p>Unlike a row of the main page, a row here has no quote from a "
            "filing. Only a sample of 20 deals, drawn at random, was checked "
            "against the companies' own filings at the SEC.</p>"
        ),
        (
            f"<p>{escape(result_sentence(result))} Every difference is listed "
            f"below and in {link(EARLIER_NUMBERS, 'the numbers of the earlier deals')}. "
            f"How the check works: {link(EARLIER_METHOD, 'the method')}.</p>"
        ),
        (
            "<p>The page shows what the lists say. It does not judge the deals. "
            "Nothing on this page is investment advice.</p>"
        ),
    ]


def check_cell(check: dict | None) -> str:
    if check is None:
        return escape(NOT_CHECKED)
    if not check["address"]:
        return escape(check["outcome"])
    return f"{escape(check['outcome'])}, {link(check['address'], 'filing')}"


def deals_part(
    deals: list[dict],
    checks: dict[str, dict],
    result: dict,
    companies_text: Callable[[dict], str],
) -> list[str]:
    lines = [f"<h2>Deals announced before {escape(PAGE_STARTS)}</h2>"]
    if not result["shown"]:
        return [
            *lines,
            (
                "<p>The deals are not shown: too few deals of the sample agreed "
                "with their filing.</p>"
            ),
        ]
    lines += [
        '<div class="scroll">',
        "<table>",
        (
            "<thead><tr><th>Announced</th><th>Companies</th>"
            '<th class="number">Amount</th><th>Kind</th><th>Status in the list</th>'
            "<th>List</th><th>Check</th></tr></thead>"
        ),
        "<tbody>",
    ]
    for deal in deals:
        about = LISTS[deal["list"]]
        lines.append(
            f'<tr id="deal-{escape(deal["deal"])}">'
            f'<td class="day">{escape(deal["announced"])}</td>'
            f"<td>{escape(companies_text(deal))}</td>"
            f'<td class="number">{escape(report.amount_text(deal["amount_usd"]))}</td>'
            f"<td>{escape(report.plain(deal['kind']))}</td>"
            f"<td>{escape(report.plain(deal['status']))}</td>"
            f"<td>{link(about['page'], about['name'])}</td>"
            f"<td>{check_cell(checks.get(deal['deal']))}</td></tr>"
        )
    return [*lines, "</tbody>", "</table>", "</div>"]


def sample_part(
    checks: list[dict], deals: dict[str, dict], companies_text: Callable[[dict], str]
) -> list[str]:
    lines = [
        "<h2>The sample</h2>",
        (
            "<p>The 20 deals of the sample, in the order they were drawn. The "
            "quote shows what the filing says. A program found it word for word "
            "in the filing.</p>"
        ),
        '<div class="scroll">',
        "<table>",
        (
            "<thead><tr><th>Announced</th><th>Companies</th>"
            '<th class="number">Amount in the list</th><th>Result</th>'
            "<th>Differs in</th><th>Quote</th><th>Filing</th></tr></thead>"
        ),
        "<tbody>",
    ]
    for check in checks:
        deal = deals[check["deal"]]
        filing = ""
        if check["address"]:
            filing = link(check["address"], f"{check['form']} of {check['filed']}")
        lines.append(
            f'<tr><td class="day">{escape(deal["announced"])}</td>'
            f"<td>{escape(companies_text(deal))}</td>"
            f'<td class="number">{escape(report.amount_text(deal["amount_usd"]))}</td>'
            f"<td>{escape(check['outcome'])}</td>"
            f"<td>{escape(', '.join(report.what_differs(check)))}</td>"
            f"<td>{escape(check['quote'])}</td>"
            f"<td>{filing}</td></tr>"
        )
    return [*lines, "</tbody>", "</table>", "</div>"]


def earlier_page(
    sources_path: Path = SOURCES_PATH,
    deals_path: Path = DEALS_PATH,
    checks_path: Path = CHECKS_PATH,
    deals_folder: Path = DEALS_DATA_FOLDER,
) -> str:
    sources = report.read_csv(sources_path)
    deals = report.read_csv(deals_path)
    checks = report.read_csv(checks_path)
    result = report.t17(checks)
    companies_text = read_names(deals_folder)
    body = [
        *back_part(),
        "<main>",
        '<section class="hero">',
        "<h1>Earlier deals</h1>",
        "</section>",
        *card(intro_part(sources, result)),
        *card(
            deals_part(
                deals,
                {check["deal"]: check for check in checks},
                result,
                companies_text,
            )
        ),
        *card(
            sample_part(checks, {deal["deal"]: deal for deal in deals}, companies_text)
        ),
        "</main>",
        *footer_part(),
    ]
    return document(f"Earlier deals · {NAME}", body)
