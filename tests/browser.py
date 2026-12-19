"""Smoke-test the exported app with system Chromium. Pass the web root URL."""

import os
import sys
from urllib.parse import urljoin

from playwright.sync_api import expect, sync_playwright

url = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3000").rstrip("/") + "/"


def check_page(browser, width, height):
    page = browser.new_page(viewport={"width": width, "height": height})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)

    def check_width():
        assert page.evaluate(
            "document.documentElement.scrollWidth <= window.innerWidth"
        )

    def data(canvas):
        return page.locator(canvas).evaluate("(node) => node.toDataURL()")

    expect(page.locator("#session option").first).to_be_attached()
    expect(page.locator("#errors")).to_be_hidden()
    expect(page.locator("#pose")).to_be_visible()
    check_width()
    signal, pose = data("#heat"), data("#pose")
    expect(page.locator("#model")).to_have_value("template")
    page.locator("#replay").get_by_text("Reveal reference", exact=True).click()
    expect(page.locator("#errors")).to_be_visible()
    assert data("#pose") != pose
    assert data("#heat") == signal
    page.locator("#replay").get_by_text("Reveal reference", exact=True).click()
    assert data("#pose") == pose
    page.locator("#model").select_option("cnn")
    assert data("#pose") != pose and data("#heat") == signal
    pose = data("#pose")
    page.get_by_text("Mismatch", exact=True).click()
    assert data("#heat") != signal and data("#pose") != pose
    page.get_by_text("Mismatch", exact=True).click()
    assert data("#heat") == signal
    page.locator("#model").select_option("template")
    page.locator("#all").click()
    expect(page.locator("dialog .prob")).to_have_count(9)
    check_width()
    page.keyboard.press("Escape")
    page.locator("#seek").press("Home")
    page.locator("#next").click()
    expect(page.locator("#seek")).not_to_have_value("0")
    page.locator("#previous").click()
    expect(page.locator("#seek")).to_have_value("0")
    page.locator("#speed").select_option("2")
    page.locator("#play").click()
    expect(page.locator("#seek")).not_to_have_value("0")
    page.locator("#play").click()
    page.locator("#seek").press("Home")
    expect(page.locator("#seek")).to_have_value("0")
    page.locator("#session").select_option(index=1)
    expect(page.locator("#reference")).not_to_be_checked()
    page.get_by_role("link", name="Breathing").click()
    expect(page.locator("#segment option").first).to_be_attached()
    expect(page.locator("#breath-reference")).to_be_hidden()
    page.locator("#segment").select_option(index=1)
    page.locator("#breathing").get_by_text("Reveal reference", exact=True).click()
    expect(page.locator("#breath-reference")).to_be_visible()
    check_width()
    page.get_by_role("link", name="Evaluation").click()
    expect(page.locator("#evaluation table").first).to_be_visible()
    check_width()
    page.go_back()
    expect(page.locator("#breathing")).to_be_visible()
    assert not errors, errors
    page.close()


def check_gaps(browser):
    page = browser.new_page()
    payload = page.request.get(urljoin(url, "replay.json")).json()
    clip = payload["clips"][0]
    clip["frames"][1]["actual"] = None
    payload["clips"] = [clip]
    payload.pop("templates", None)

    def inject_gap(route):
        route.fulfill(json=payload)

    page.route("**/replay.json", inject_gap)
    page.goto(url)
    expect(page.locator("#model")).to_have_value("cnn")
    page.locator("#seek").press("Home")
    page.locator("#next").click()
    expect(page.locator("#missing")).to_be_visible()
    expect(page.locator("#heat")).to_be_hidden()
    expect(page.locator("#pose")).to_be_hidden()
    expect(page.locator(".prob:visible")).to_have_count(0)
    page.locator("#previous").click()
    expect(page.locator("#missing")).to_be_hidden()
    page.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(
            executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium")
        )
        check_page(chromium, 1440, 900)
        check_page(chromium, 375, 812)
        check_gaps(chromium)
        chromium.close()
        print(
            "Replay, breathing, evaluation, mobile layout and missing windows passed."
        )
