"""Tries the start page in a browser, by hand (spec 024).

Usage:
    python -m portfolio.smoke

Needs Playwright for Python and Chromium, which this project does not install.
It builds the page, opens it at four widths and clicks through it. The numbers
it expects are counted from the data in the page, so new filings do not break
it. It fails on an error of the script, on a violation of the page's policy
and on a request to any address.
"""

import json
import shutil

from playwright.sync_api import sync_playwright

from portfolio.build import build

LABS = ("Anthropic", "OpenAI")


def dollars(billions):
    """An amount as portfolio/app.js writes it, from one billion on."""
    value, unit, digits = billions, "B", 2
    if billions >= 1000:
        value, unit, digits = billions / 1000, "T", 3
    text = f"{value:,.{digits}f}".rstrip("0").rstrip(".")
    return f"${text}{unit}"


def largest(deals, side):
    totals = {}
    for deal in deals:
        totals[deal[side]] = totals.get(deal[side], 0) + deal["usd"]
    return max(totals, key=totals.get)


def try_explorer(page, deals, filed_orders):
    frame = page.frame_locator("#cityframe")
    # The explorer draws once it is on the screen, as for a visitor who scrolls
    # to it. Before that its canvas has the size a browser gives every canvas
    page.locator("#cityframe").evaluate("frame => frame.scrollIntoView()")
    canvas = frame.locator("canvas").element_handle()
    canvas.owner_frame().wait_for_function("node => node.width !== 300", arg=canvas)

    def pressed(button):
        return frame.locator(button).get_attribute("aria-pressed") == "true"

    def wheel(delta):
        return frame.locator("canvas").evaluate(
            """(node, deltaY) => node.dispatchEvent(
            new WheelEvent('wheel', {deltaY,cancelable:true,clientX:200,clientY:200}))""",
            delta,
        )

    def open_first():
        """Opens the first company of the ranking: the panel is about it."""
        first = frame.locator(".firm").first
        name = first.inner_text().split("\n")[1]
        first.click()
        assert name in frame.locator("#say").inner_text()

    assert pressed('[data-view="world"]')
    assert frame.locator('[data-view="usa"]').count() == 0
    # At the end of the zoom the wheel scrolls the page
    assert wheel(100)
    assert not wheel(-100)
    assert not wheel(110)
    assert wheel(100)
    frame.get_by_role("button", name="Next companies").click()
    assert "06" in frame.locator(".firm").first.inner_text()
    frame.get_by_role("button", name="Previous companies").click()
    open_first()
    frame.locator(".browse").click()
    page.wait_for_selector("#dialog[open]")
    assert page.locator(".result").count() == len(deals)
    page.select_option("#type", "ord")
    page.select_option("#origin", "filing")
    assert page.locator(".result").count() == len(filed_orders)
    page.click("#close")
    frame.locator("#back").click()
    for view in ("city", "world", "city"):
        frame.locator(f'[data-view="{view}"]').click()
        assert pressed(f'[data-view="{view}"]')
    frame.locator('[data-measure="pay"]').click()
    assert wheel(-100)
    open_first()
    frame.locator("#back").click()
    assert frame.locator("body").evaluate("b=>b.scrollWidth <= b.clientWidth")


def try_page(page):
    problems = []
    page.on("pageerror", lambda error: problems.append(str(error)))
    page.on(
        "console",
        lambda line: problems.append(line.text) if line.type == "error" else None,
    )
    page.on(
        "request",
        lambda request: (
            None if request.url.startswith("data:") else problems.append(request.url)
        ),
    )
    page.set_default_timeout(5000)
    page.set_content(build())
    page.wait_for_selector("#flow g")
    data = json.loads(page.locator("#data").text_content())
    deals = data["deals"]
    orders = [deal for deal in deals if deal["g"] == "ord"]
    filed = [deal for deal in deals if deal["from"] == "filing"]
    filed_orders = [deal for deal in filed if deal["g"] == "ord"]
    sure = [deal for deal in filed if deal["label"] != "borderline"]
    without_labs = dollars(sum(d["usd"] for d in orders if d["by"] not in LABS))

    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.locator("#flow g").first.click()
    assert page.locator(".result").count() > 0
    page.keyboard.press("Escape")

    # The rankings
    page.click("#all")
    assert page.locator(".result").count() == len(orders)
    page.fill("#search", largest(orders, "to"))
    assert 0 < page.locator(".result").count() < len(orders)
    page.click("#close")
    page.select_option("#source", "filing")
    assert f"{len(filed_orders)} records" in page.inner_text("#context")
    page.check("#strict")
    for tab, group in (("Suppliers", "ord"), ("Financing", "inv")):
        page.get_by_role("button", name=tab).click()
        count = sum(deal["g"] == group for deal in sure)
        assert f"{count} records" in page.inner_text("#context")

    # Without the two largest buyers
    page.locator("#stages button").last.click()
    assert without_labs in page.inner_text("#left")
    page.locator("#stages button").first.click()
    assert f"{len(orders)} of {len(orders)}" in page.inner_text("#left")
    for checkbox in page.locator("#remove input").all():
        checkbox.check()
    assert without_labs in page.inner_text("#left")

    # The newest deals and the filings
    assert page.locator("#news .record").count() == 4
    assert "No amount stated" not in page.inner_text("#news")
    page.click("#more")
    assert page.locator("#results .record").count() == len(data["news"])
    page.check("#stated")
    stated = [deal for deal in data["news"] if deal["stated"]]
    assert page.locator("#results .record").count() == len(stated)
    assert "No amount stated" not in page.inner_text("#results")
    page.uncheck("#stated")
    page.fill("#search", data["news"][-1]["title"])
    assert 0 < page.locator("#results .record").count() < len(data["news"])
    page.click("#close")
    page.click("#filings")
    assert page.locator(".result").count() == data["matched"]
    page.select_option("#classification", "borderline")
    unsure = sum(filing["label"] == "borderline" for filing in data["filings"])
    assert page.locator(".result").count() == unsure
    page.click("#close")

    try_explorer(page, deals, filed_orders)
    assert not problems, problems


if __name__ == "__main__":
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=shutil.which("chromium"))
        for width in (360, 390, 1024, 1440):
            page = browser.new_page(
                viewport={"width": width, "height": 890}, reduced_motion="reduce"
            )
            try_page(page)
            page.close()
            print(f"{width}px passed")
        browser.close()
