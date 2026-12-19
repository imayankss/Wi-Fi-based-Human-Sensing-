"""Exercise the standalone HTML with the browser network disabled."""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium")
    )
    page = browser.new_page(offline=True)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_content(Path("Waveform.html").read_text())
    page.wait_for_selector("#pose")
    assert page.locator("#session option").count() == 7
    page.locator("#model").select_option("cnn")
    page.get_by_text("Mismatch", exact=True).click()
    page.get_by_role("link", name="Breathing").click()
    page.wait_for_selector("#segment")
    assert page.locator("#segment option").count() == 57
    page.get_by_role("link", name="Evaluation").click()
    page.locator("#evaluation table").first.wait_for()
    assert "Template PCK" in page.locator("#by-action").text_content()
    assert not errors, errors
    browser.close()
    print("Standalone HTML verified offline.")
