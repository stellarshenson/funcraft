"""Independent verification pass against a local stub service. Usage: browser_v.py BASE"""
import json, sys, struct, math, wave
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright, expect

BASE = sys.argv[1]
V = Path("/home/lab/workspace/private/funcraft/leftenant_voice/wip/voice-platform/verify")
(V / "screens").mkdir(exist_ok=True)
res = {}
def rec(k, ok, d=""):
    res[k] = {"ok": bool(ok), "detail": str(d)}; print("PASS" if ok else "FAIL", k, d, flush=True)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1100, "height": 900})
    ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=BASE.rstrip("/"))
    p = ctx.new_page()
    errs = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto(BASE)
    expect(p.locator("#login-password")).to_be_visible()
    rec("loggedout-only-login", not p.locator("#app-section").is_visible())
    # deep link logged out
    p.goto(BASE + "#/settings")
    rec("loggedout-deeplink-login", p.locator("#login-password").is_visible() and not p.locator("#page-settings").is_visible())
    # wrong password
    p.fill("#login-password", "nope"); p.click("#login-button"); p.wait_for_timeout(500)
    rec("wrong-password-message", p.locator("#login-section").is_visible() and bool(p.locator("#login-outcome").inner_text().strip() or p.locator("#login-banner").inner_text().strip()),
        p.locator("#login-outcome").inner_text() + "|" + p.locator("#login-banner").inner_text())
    p.fill("#login-password", "test-password"); p.click("#login-button")
    expect(p.locator("#app-section")).to_be_visible()
    rec("header", p.locator("#engine-badge").is_visible() and p.locator("#asr-badge").is_visible() and p.locator("#logout-button").is_visible(),
        p.locator("#engine-badge").inner_text() + "|" + p.locator("#asr-badge").inner_text())
    for n in ("speak", "transcribe", "settings"):
        p.click(f"#nav-{n}"); p.wait_for_timeout(300)
        vis = [m for m in ("speak","transcribe","settings") if p.locator(f"#page-{m}").is_visible()]
        url = p.url
        p.reload(); p.wait_for_timeout(800)
        vis2 = [m for m in ("speak","transcribe","settings") if p.locator(f"#page-{m}").is_visible()]
        rec(f"nav-{n}-and-reload", vis == [n] and vis2 == [n] and url.endswith(f"#/{n}"), f"{vis} {vis2} {url}")
    # Settings content
    p.click("#nav-settings"); p.wait_for_timeout(300)
    # HF invalid
    p.fill("#token-input", "bad_token"); p.click("#token-save"); p.wait_for_timeout(800)
    inv = p.locator("#token-outcome").inner_text(); st1 = p.locator("#token-state").inner_text()
    rec("hf-invalid", "refused" in inv.lower() and "konrad" not in st1, f"{inv}|{st1}")
    p.fill("#token-input", "hf_valid123"); p.click("#token-save"); p.wait_for_timeout(800)
    val = p.locator("#token-outcome").inner_text(); st2 = p.locator("#token-state").inner_text()
    rec("hf-valid", "konrad" in val and "konrad" in st2, f"{val}|{st2}")
    p.fill("#token-input", "bad_token2"); p.click("#token-save"); p.wait_for_timeout(800)
    rec("hf-invalid-keeps-saved", "konrad" in p.locator("#token-state").inner_text(), p.locator("#token-state").inner_text())
    p.reload(); p.wait_for_timeout(800)
    rec("hf-state-after-reload", "konrad" in p.locator("#token-state").inner_text(), p.locator("#token-state").inner_text())
    # API token
    p.fill("#api-token-name", "vtest"); p.click("#api-token-create"); p.wait_for_timeout(800)
    val = p.locator("#api-token-value").input_value()
    rec("token-create-shown", p.locator("#api-token-new").is_visible() and len(val) > 10, f"len={len(val)} {p.locator('#api-token-outcome').inner_text()}")
    p.click("#api-token-copy"); p.wait_for_timeout(400)
    clip = p.evaluate("navigator.clipboard.readText()")
    rec("token-copy", clip == val, p.locator("#api-token-copy-outcome").inner_text())
    rec("token-list-name", "vtest" in p.locator("#api-token-list").inner_text(), p.locator("#api-token-list").inner_text()[:80])
    # bearer works
    r = httpx.get(BASE + "voices", headers={"Authorization": "Bearer " + val})
    rec("bearer-api", r.status_code == 200, r.status_code)
    p.screenshot(path=str(V / "screens/settings-token-created.png"), full_page=True)
    row = p.locator("#api-token-list li", has_text="vtest")
    row.locator("button").first.click(); p.wait_for_timeout(300)
    btns = row.locator("button").all_inner_texts()
    row.locator("button").first.click(); p.wait_for_timeout(300)
    # maybe two-step
    p.wait_for_timeout(600)
    left = p.locator("#api-token-list").inner_text()
    rec("token-delete", "vtest" not in left, f"btns={btns} list={left[:60]}")
    r = httpx.get(BASE + "voices", headers={"Authorization": "Bearer " + val})
    rec("bearer-revoked", r.status_code == 401, r.status_code)
    # speak
    p.click("#nav-speak"); p.wait_for_timeout(500)
    p.fill("#speak-text", "Hello there"); 
    p.click("#speak-button"); p.wait_for_timeout(300)
    run = p.locator("#speak-outcome").inner_text(); dis = p.locator("#speak-button").is_disabled()
    p.wait_for_timeout(3500)
    rec("speak-running-then-done", dis and run.strip() != "" and p.locator("#speech-output").is_visible(), f"{run}|{p.locator('#speak-outcome').inner_text()}")
    # 401
    ctx.clear_cookies()
    p.wait_for_timeout(1500)
    if p.locator("#app-section").is_visible():
        p.fill("#speak-text", "again"); p.click("#speak-button"); p.wait_for_timeout(1500)
    rec("401-back-to-login", p.locator("#login-section").is_visible() and not p.locator("#app-section").is_visible() and "log" in p.locator("#login-banner").inner_text().lower(), p.locator("#login-banner").inner_text())
    # login again + logout
    p.fill("#login-password", "test-password"); p.click("#login-button"); expect(p.locator("#app-section")).to_be_visible()
    p.click("#logout-button"); p.wait_for_timeout(600)
    rec("logout", p.locator("#login-section").is_visible())
    rec("no-js-errors", not errs, errs)
    ctx.close()
    # screenshots
    for scheme in ("light", "dark"):
        for w in (1100, 390):
            c = b.new_context(viewport={"width": w, "height": 860}, color_scheme=scheme)
            q = c.new_page(); q.goto(BASE); q.screenshot(path=str(V / f"screens/login-{scheme}-{w}.png"))
            q.fill("#login-password", "test-password"); q.click("#login-button"); q.wait_for_timeout(900)
            sw = {}
            for n in ("speak", "transcribe", "settings"):
                q.click(f"#nav-{n}"); q.wait_for_timeout(500)
                q.screenshot(path=str(V / f"screens/{n}-{scheme}-{w}.png"), full_page=True)
                sw[n] = q.evaluate("document.documentElement.scrollWidth")
            if w == 390: rec(f"no-hscroll-390-{scheme}", all(x <= 390 for x in sw.values()), sw)
            c.close()
    b.close()
json.dump(res, open(V / "browser-v.json", "w"), indent=1)
sys.exit(0 if all(v["ok"] for v in res.values()) else 1)
