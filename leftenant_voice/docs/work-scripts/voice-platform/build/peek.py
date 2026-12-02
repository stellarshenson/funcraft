"""Quick look at the pages while building: login, then each page, light and dark."""
import sys
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:18931/"
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for scheme in ("light", "dark"):
        for width in (1100, 390):
            ctx = b.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme)
            p = ctx.new_page()
            errors = []
            p.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            p.goto(BASE); p.wait_for_selector("#login-password")
            p.screenshot(path=f"peek-login-{scheme}-{width}.png")
            p.fill("#login-password", "test-password"); p.click("#login-button")
            p.wait_for_selector("#app-section:not([hidden])"); p.wait_for_timeout(600)
            for page in ("speak", "transcribe", "settings"):
                p.click(f"#nav-{page}"); p.wait_for_timeout(500)
                p.screenshot(path=f"peek-{page}-{scheme}-{width}.png", full_page=True)
            print(scheme, width, "scrollWidth", p.evaluate("document.documentElement.scrollWidth"), "errors", errors)
            ctx.close()
    b.close()
