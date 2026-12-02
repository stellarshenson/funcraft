"""Screenshots of the design system sections the page copies, for reference while building."""
import sys
from playwright.sync_api import sync_playwright
DS = "file:///home/lab/.claude/skills/jupyterlab-extension/design-system/extension-design-system.dc.html"
with sync_playwright() as pw:
    try:
        b = pw.chromium.launch()
    except Exception as e:
        print("bundled chromium failed:", str(e)[:200]); b = pw.chromium.launch(channel="chrome")
    p = b.new_page(viewport={"width": 1400, "height": 1000})
    p.goto(DS); p.wait_for_timeout(2500)
    for sec in ["colors", "buttons", "inputs", "badges", "banners", "sections", "surfaces", "tabs", "dialog-form"]:
        el = p.locator(f"#{sec}")
        el.scroll_into_view_if_needed(); p.wait_for_timeout(200)
        el.screenshot(path=f"ds-{sec}.png")
    b.close()
