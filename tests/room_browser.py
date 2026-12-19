"""Time-compressed browser checks with known synthetic radio input."""

import os

from playwright.sync_api import expect, sync_playwright


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium")
        )
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("http://127.0.0.1:3000/live.html")
        expect(page.locator("#zone-estimate")).to_have_text("Unknown")
        expect(page.locator("#zone-start")).to_be_disabled()
        page.locator("#zone-edit").click()
        page.locator("#zone-name-0").fill("Desk")
        page.locator("#zone-save").click()
        expect(page.locator("#room-map")).to_contain_text("Desk")
        page.evaluate("""() => {
          window.testTime=0;
          window.feed=(level,n=20,delta=1)=>{
            for(let i=0;i<n;i++){
              testTime+=500;
              show({time:testTime,rssi:level+(i%2?delta:-delta),noise:-91})
            }
          };
          feed(-60);
        }""")
        page.locator("#zone-start").click()
        expect(page.locator("#begin")).to_be_disabled()
        page.evaluate("() => {for(const v of [-52,-64,-52,-64]) feed(v,30)}")
        expect(page.locator("#zone-estimate")).to_have_text("Unknown")
        page.evaluate("feed(-52,24)")
        expect(page.locator("#zone-estimate")).to_have_text("Desk")
        expect(page.locator("#room-marker")).to_be_visible()
        page.evaluate("feed(-58,24)")
        expect(page.locator("#zone-estimate")).to_have_text("Unknown")
        expect(page.locator("#room-marker")).to_be_hidden()
        page.locator("#begin").click()
        page.evaluate("() => {for(const v of [1,5,1,5]) feed(-60,26,v)}")
        page.evaluate("feed(-60,24,5)")
        expect(page.locator("#room-activity")).to_contain_text("Walking")
        page.evaluate("feed(-52,24)")
        expect(page.locator("#zone-estimate")).to_have_text("Desk")
        expect(page.locator("#room-activity")).to_contain_text("Still")
        page.locator("#stop").click()
        expect(page.locator("#room-marker")).to_be_hidden()
        expect(page.locator("#zone-estimate")).to_have_text("Unknown")
        page.set_viewport_size({"width": 375, "height": 820})
        page.locator("#zone-edit").click()
        page.locator("#zone-count").select_option("3")
        page.locator("#zone-pos-2").select_option("3")
        page.locator("#zone-save").click()
        expect(page.locator("#zone-error")).to_contain_text("distinct")
        page.locator("#zone-pos-2").select_option("1")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#zone-save").click()
        expect(page.locator(".zone-ring")).to_have_count(3)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        browser.close()
    print("Room calibration, activity, ambiguity, disconnect and mobile width passed")


if __name__ == "__main__":
    run()
