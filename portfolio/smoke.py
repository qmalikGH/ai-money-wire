"""Browser checks for the December portfolio snapshot."""

import shutil

from build import build
from playwright.sync_api import sync_playwright


def check(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    page.set_content(build())
    page.wait_for_selector("#flow g")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.locator("#flow g").first.click()
    assert page.locator(".result").count() == 1
    page.keyboard.press("Escape")
    page.click("#all")
    assert page.locator(".result").count() == 49
    page.fill("#search", "Oracle")
    assert 0 < page.locator(".result").count() < 49
    page.click("#close")
    page.select_option("#source", "filing")
    assert "13 records" in page.inner_text("#context")
    page.check("#strict")
    assert "4 records" in page.inner_text("#context")
    page.get_by_role("button", name="Financing").click()
    assert "2 records" in page.inner_text("#context")
    page.locator("#stages button").last.click()
    assert "$232.58B" in page.inner_text("#left")
    page.locator("#stages button").first.click()
    assert "49 of 49" in page.inner_text("#left")
    for checkbox in page.locator("#remove input").all():
        checkbox.check()
    assert "$232.58B" in page.inner_text("#left")
    page.click("#more")
    assert page.locator(".record").count() == 8
    page.click("#filings")
    assert page.locator(".result").count() == 94
    page.select_option("#classification", "borderline")
    assert page.locator(".result").count() == 74
    page.click("#close")
    frame = page.frame_locator("#cityframe")
    assert frame.locator('[data-view="world"]').get_attribute("aria-pressed") == "true"
    assert frame.locator('[data-view="usa"]').count() == 0
    canvas = frame.locator("canvas")

    def wheel(delta):
        return canvas.evaluate(
            """(node, deltaY) => node.dispatchEvent(
            new WheelEvent('wheel', {deltaY,cancelable:true,clientX:200,clientY:200}))""",
            delta,
        )

    assert wheel(100)
    assert not wheel(-100)
    assert not wheel(110)
    assert wheel(100)
    assert "Oracle" in frame.locator(".firm").first.inner_text()
    frame.get_by_role("button", name="Next companies").click()
    assert "06" in frame.locator(".firm").first.inner_text()
    frame.get_by_role("button", name="Previous companies").click()
    frame.locator(".firm").first.click()
    assert "Oracle" in frame.locator("#say").inner_text()
    frame.locator(".browse").click()
    page.wait_for_selector("#dialog[open]")
    assert page.locator(".result").count() == 71
    page.select_option("#type", "ord")
    page.select_option("#origin", "filing")
    assert page.locator(".result").count() == 13
    page.click("#close")
    frame.locator("#back").click()
    for mode in ("city", "world", "city"):
        button = frame.locator(f'[data-view="{mode}"]')
        button.click()
        assert button.get_attribute("aria-pressed") == "true"
    frame.locator('[data-measure="pay"]').click()
    assert wheel(-100)
    assert "Anthropic" in frame.locator(".firm").first.inner_text()
    frame.locator(".firm").first.click()
    assert "Anthropic" in frame.locator("#say").inner_text()
    frame.locator("#back").click()
    assert frame.locator("body").evaluate("b=>b.scrollWidth <= b.clientWidth")
    assert not errors, errors


with sync_playwright() as runtime:
    browser = runtime.chromium.launch(executable_path=shutil.which("chromium"))
    for width in (360, 390, 1024, 1440):
        page = browser.new_page(
            viewport={"width": width, "height": 890}, reduced_motion="reduce"
        )
        check(page)
        page.close()
        print(f"{width}px passed")
    browser.close()
