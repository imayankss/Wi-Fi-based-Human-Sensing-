"""Real loopback requests with a deterministic test receiver. No hardware required."""

import os
import runpy
import threading
from contextlib import ExitStack
from http.server import HTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from mac.receiver import make_handler


def run(busy):
    scope = runpy.run_path(str(Path("web/WaveformMac.py")))
    count = 0

    def sample():
        nonlocal count
        count += 1
        if count > 6:
            raise ValueError("Receiver disconnected")
        return {"rssi": -59 + count % 3, "noise": -92}

    with ExitStack() as stack:
        if busy:
            stack.enter_context(
                HTTPServer(
                    ("127.0.0.1", 8765), make_handler(sample, "unused", "Other app")
                )
            )
        code = "0123456789ab"
        server = stack.enter_context(
            scope["open_server"](make_handler(sample, code, scope["PAGE"]))
        )
        assert (server.server_port != 8765) == busy
        pairing = scope["pairing_code"](server.server_port, code)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium")
            )
            for width in (1440, 375):
                page = browser.new_page(viewport={"width": width, "height": 850})
                page.goto("http://127.0.0.1:3000/live.html")
                expect(page.locator("#download")).to_be_visible()
                expect(page.locator("#state")).to_have_text("Disconnected")
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                )
                if width == 1440:
                    page.locator("#code").fill(pairing[:-1] + "c")
                    page.locator("#connect button").click()
                    expect(page.locator("#setup-msg")).to_contain_text(
                        "Incorrect pairing code"
                    )
                    page.locator("#code").fill(pairing)
                    page.locator("#connect button").click()
                    expect(page.locator("#state")).to_have_text("Connected")
                    page.locator("#stop").click()
                    expect(page.locator("#state")).to_have_text("Disconnected")
                    count = 0
                page.close()
            page = browser.new_page()
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            expect(page.locator("#state")).to_have_text("Connected")
            expect(page.locator("#noise")).to_have_text("−92")
            expect(page.locator("#zone-start")).to_be_enabled()
            expect(page.locator("#zone-estimate")).to_have_text("Unknown")
            page.locator("#begin").click()
            expect(page.locator("#prompt")).to_contain_text("Still")
            expect(page.locator("#state")).to_have_text("Disconnected", timeout=15000)
            expect(page.locator("#rssi")).to_have_text("—")
            expect(page.locator("#begin")).to_be_disabled()
            with page.expect_download() as save:
                page.locator("#csv").click()
            assert "time_ms,rssi_dbm,noise_dbm" in save.value.path().read_text()
            browser.close()
        server.shutdown()
    print("Live setup, loopback feed, trial, disconnect and CSV passed.")


if __name__ == "__main__":
    run(False)
    run(True)
