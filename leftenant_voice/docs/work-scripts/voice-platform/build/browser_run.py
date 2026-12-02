"""Browser run of the platform page against serve_local.py on BASE: login, the three pages by navigation and by
reload, the Hugging Face token valid and refused, API token create, copy and delete, speak, transcribe, voice
clone and delete, model delete in the throwaway cache, a forced 401, and screenshots in light, dark and 390 px.

Writes P/wip/voice-platform/browser-run.json and P/wip/voice-platform/screens/*.png; exit 1 when a check fails.
"""
import json
import math
import struct
import sys
import wave
from pathlib import Path

import httpx
from playwright.sync_api import expect, sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:18931/"
OUT = Path("/home/lab/workspace/private/funcraft/leftenant_voice/wip/voice-platform")
SCREENS = OUT / "screens"
SCREENS.mkdir(parents=True, exist_ok=True)
PAGES = ("speak", "transcribe", "settings")
checks: list[dict] = []


def check(name: str, passed: bool, detail: str = "") -> None:
    checks.append({"check": name, "passed": bool(passed), "detail": detail})
    print(("PASS " if passed else "FAIL ") + name + (f" - {detail}" if detail else ""), flush=True)


def reference_wav(path: Path, seconds: float = 4.0, rate: int = 16000) -> Path:
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(2 * math.pi * 220 * i / rate)))
                                  for i in range(int(seconds * rate))))
    return path


def login(page) -> None:
    page.fill("#login-password", "test-password")
    page.click("#login-button")
    expect(page.locator("#app-section")).to_be_visible()


def visible_page(page) -> list[str]:
    return [name for name in PAGES if page.locator(f"#page-{name}").is_visible()]


with sync_playwright() as pw:
    browser = pw.chromium.launch()

    # Screenshots: every page in light and dark at 1100 px, and both themes at 390 px
    for scheme in ("light", "dark"):
        for width in (1100, 390):
            context = browser.new_context(viewport={"width": width, "height": 860}, color_scheme=scheme)
            page = context.new_page()
            page.goto(BASE)
            expect(page.locator("#login-password")).to_be_visible()
            page.screenshot(path=SCREENS / f"login-{scheme}-{width}.png")
            login(page)
            page.wait_for_timeout(700)
            widths = {}
            for name in PAGES:
                page.click(f"#nav-{name}")
                page.wait_for_timeout(500)
                page.screenshot(path=SCREENS / f"{name}-{scheme}-{width}.png", full_page=True)
                widths[name] = page.evaluate("document.documentElement.scrollWidth")
            if width == 390:
                check(f"no horizontal scroll at 390 px ({scheme})", all(v <= 390 for v in widths.values()), str(widths))
            context.close()

    # The functional pass, light theme, 1100 px
    context = browser.new_context(viewport={"width": 1100, "height": 900})
    context.grant_permissions(["clipboard-read", "clipboard-write"], origin=BASE.rstrip("/"))
    page = context.new_page()
    errors: list[str] = []
    page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
    page.on("pageerror", lambda error: errors.append(str(error)))

    page.goto(BASE)
    expect(page.locator("#login-password")).to_be_visible()
    check("logged out shows only the login box",
          page.locator("#login-section").is_visible() and not page.locator("#app-section").is_visible()
          and not page.locator("#token-form").is_visible() and not page.locator("#api-token-form").is_visible())

    page.fill("#login-password", "wrong")
    page.click("#login-button")
    expect(page.locator("#login-outcome")).to_have_attribute("data-state", "error")
    check("a wrong password shows the server's reason beside Log in",
          page.locator("#login-outcome").inner_text() == "wrong password", page.locator("#login-outcome").inner_text())

    login(page)
    check("login opens the app on Speak", visible_page(page) == ["speak"] and page.url.endswith("/"),
          f"{visible_page(page)} {page.url}")

    for name in PAGES:
        page.click(f"#nav-{name}")
        expect(page.locator(f"#page-{name}")).to_be_visible()
        by_nav = visible_page(page) == [name] and page.url.endswith(f"#/{name}") \
            and page.get_attribute(f"#nav-{name}", "aria-current") == "page"
        page.reload()
        expect(page.locator("#app-section")).to_be_visible()
        expect(page.locator(f"#page-{name}")).to_be_visible()
        by_reload = visible_page(page) == [name] and page.url.endswith(f"#/{name}")
        check(f"{name} by navigation and by reload", by_nav and by_reload, f"{page.url} {page.title()}")

    # Hugging Face token: refused, then valid
    page.click("#nav-settings")
    page.click("#token-clear")
    expect(page.locator("#token-outcome")).to_have_attribute("data-state", "ok")
    check("Clear removes the Hugging Face token", page.locator("#token-outcome").inner_text() == "Cleared"
          and page.locator("#token-state").inner_text() == "none")
    page.fill("#token-input", "hf_wrong_value")
    page.click("#token-save")
    expect(page.locator("#token-outcome")).to_have_attribute("data-state", "error")
    refused = page.locator("#token-outcome").inner_text()
    check("a refused Hugging Face token shows the hub's reason and stays unsaved",
          refused == "Hugging Face refused the token: Invalid user token. (Invalid credentials in Authorization header)"
          and page.locator("#token-state").inner_text() == "none", refused)
    page.locator("#token-form").screenshot(path=SCREENS / "hf-token-refused.png")
    page.fill("#token-input", "hf_valid_example")
    page.click("#token-save")
    expect(page.locator("#token-outcome")).to_have_attribute("data-state", "ok")
    saved = page.locator("#token-outcome").inner_text()
    check("a valid Hugging Face token is saved with its account named",
          saved == "Saved: the token belongs to konrad" and page.locator("#token-state").inner_text() == "valid · konrad"
          and page.input_value("#token-input") == "", f"{saved} / {page.locator('#token-state').inner_text()}")
    page.screenshot(path=SCREENS / "hf-token-saved.png")
    page.reload()
    expect(page.locator("#token-state")).to_have_text("valid · konrad")
    check("the saved state and account show after a reload", True)

    # API token: create, copy, use as Bearer, delete
    page.fill("#api-token-name", "browser-run")
    page.click("#api-token-create")
    expect(page.locator("#api-token-outcome")).to_have_attribute("data-state", "ok")
    token = page.input_value("#api-token-value")
    listed = page.locator("#api-token-list li .name").all_inner_texts()
    check("Create shows the new token once with the list updated",
          token.startswith("vtts_") and page.locator("#api-token-new").is_visible() and listed == ["browser-run"]
          and page.locator("#api-token-outcome").inner_text() == "Created browser-run", f"{listed}")
    page.click("#api-token-copy")
    expect(page.locator("#api-token-copy-outcome")).to_have_attribute("data-state", "ok")
    clipboard = page.evaluate("navigator.clipboard.readText()")
    check("Copy puts the token on the clipboard", clipboard == token
          and page.locator("#api-token-copy-outcome").inner_text() == "Copied")
    page.locator("#page-settings .card").nth(1).screenshot(path=SCREENS / "api-token-created.png")
    bearer = {"Authorization": f"Bearer {token}"}
    check("the new token works as a Bearer on /voices", httpx.get(BASE + "voices", headers=bearer).status_code == 200)
    delete = page.locator("#api-token-list li", has_text="browser-run").locator("button")
    delete.click()
    expect(delete).to_have_text("Confirm")
    page.wait_for_timeout(700)
    delete.click()
    expect(page.locator("#api-token-list-outcome")).to_have_attribute("data-state", "ok")
    check("Delete arms, confirms and removes the token",
          page.locator("#api-token-list li.empty").count() == 1
          and page.locator("#api-token-list-outcome").inner_text().startswith("Deleted browser-run"),
          page.locator("#api-token-list-outcome").inner_text())
    check("the deleted token is refused as a Bearer", httpx.get(BASE + "voices", headers=bearer).status_code == 401)
    page.reload()
    expect(page.locator("#page-settings")).to_be_visible()
    check("a reload does not show the token again", not page.locator("#api-token-new").is_visible()
          and page.input_value("#api-token-value") == "")

    # Voice clone and delete
    short = reference_wav(OUT / "build/reference-1s.wav", seconds=1.0)
    wav = reference_wav(OUT / "build/reference-4s.wav")
    page.fill("#upload-name", "browser-voice")
    page.fill("#upload-text", "A short reference transcript.")
    page.set_input_files("#upload-file", str(short))
    page.click("#upload-button")
    expect(page.locator("#upload-outcome")).to_have_attribute("data-state", "error")
    check("a refused clone shows the server's reason",
          page.locator("#upload-outcome").inner_text() == "the reference is 1.0 s; it must be 3 to 30 s",
          page.locator("#upload-outcome").inner_text())
    page.set_input_files("#upload-file", str(wav))
    page.click("#upload-button")
    expect(page.locator("#upload-outcome")).to_have_attribute("data-state", "ok")
    check("Clone voice shows its outcome and lists the voice",
          page.locator("#upload-outcome").inner_text() == "Cloned browser-voice; choose it on Speak"
          and page.locator("#uploaded-list li .name").all_inner_texts() == ["browser-voice"])
    delete = page.locator("#uploaded-list li", has_text="browser-voice").locator("button")
    delete.click()
    page.wait_for_timeout(700)
    delete.click()
    expect(page.locator("#uploaded-list-outcome")).to_have_attribute("data-state", "ok")
    check("Delete removes the cloned voice", page.locator("#uploaded-list li.empty").count() == 1,
          page.locator("#uploaded-list-outcome").inner_text())

    # Models: delete the fake nemotron cache in the throwaway HF_HOME
    session = {cookie["name"]: cookie["value"] for cookie in context.cookies()}
    paths = [model["path"] for model in httpx.get(BASE + "models", cookies=session).json()["models"]]
    if all("/voice-platform-" in path for path in paths):
        delete = page.locator("#model-list li", has_text="nemotron").locator("button")
        delete.click()
        page.wait_for_timeout(700)
        delete.click()
        expect(page.locator("#model-list-outcome")).to_have_attribute("data-state", "ok")
        check("model Delete shows the freed size and the re-download note",
              "freed. The next use downloads the model again." in page.locator("#model-list-outcome").inner_text(),
              page.locator("#model-list-outcome").inner_text())
    else:
        check("model caches are the throwaway ones", False, str(paths))

    # Speak: running state, then the player
    page.click("#nav-speak")
    check("Speak is disabled with no text", page.locator("#speak-button").is_disabled())
    page.fill("#speak-text", "Brothers, we stand upon the wall.")
    page.click("#speak-button")
    expect(page.locator("#speak-outcome")).to_have_attribute("data-state", "busy")
    running = page.locator("#speak-button").is_disabled()
    page.wait_for_timeout(1200)
    page.screenshot(path=SCREENS / "speak-running.png")
    badge = page.locator("#engine-badge").inner_text()
    expect(page.locator("#speak-outcome")).to_have_attribute("data-state", "ok", timeout=15000)
    source = page.get_attribute("#player", "src") or ""
    check("Speak shows it runs, disables itself, then plays the MP3",
          running and source.startswith("blob:") and page.locator("#speech-output").is_visible()
          and page.locator("#speak-outcome").inner_text().startswith("Done"),
          f"badge while running: {badge}; {page.locator('#speak-outcome').inner_text()}")
    page.screenshot(path=SCREENS / "speak-done.png")

    # Transcribe: no file, then the server's 503 for the missing environment
    page.click("#nav-transcribe")
    page.click("#transcribe-button")
    expect(page.locator("#transcribe-outcome")).to_have_attribute("data-state", "error")
    check("Transcribe without a file says so", page.locator("#transcribe-outcome").inner_text() == "choose a recording first")
    page.set_input_files("#transcribe-file", str(wav))
    page.click("#transcribe-button")
    expect(page.locator("#transcribe-outcome")).to_contain_text("transcription environment is missing")
    check("a refused transcription shows the server's reason", True, page.locator("#transcribe-outcome").inner_text())
    page.screenshot(path=SCREENS / "transcribe-refused.png")

    # A forced 401: the session cookie is gone, the next request returns to the login box with the message
    page.click("#nav-settings")
    expect(page.locator("#model-list li").first).to_be_visible()
    page.wait_for_timeout(500)
    context.clear_cookies()
    page.fill("#api-token-name", "after-logout")
    page.click("#api-token-create")
    expect(page.locator("#login-section")).to_be_visible()
    banner = page.locator("#login-banner").inner_text()
    check("a 401 returns to the login box with a message", not page.locator("#app-section").is_visible()
          and banner == "Logged out: the service answered “log in first”. Log in again.", banner)
    page.screenshot(path=SCREENS / "login-after-401.png")
    login(page)
    check("logging in again returns to the page of the URL", visible_page(page) == ["settings"])
    page.click("#logout-button")
    expect(page.locator("#login-section")).to_be_visible()
    check("Log out returns to the login box", page.locator("#login-banner").inner_text() == "Logged out.")
    check("no console errors", not [e for e in errors if "401" not in e and "503" not in e and "422" not in e
                                    and "409" not in e], json.dumps(errors))
    context.close()
    browser.close()

(OUT / "browser-run.json").write_text(json.dumps(checks, indent=1))
failed = [c for c in checks if not c["passed"]]
print(f"{len(checks) - len(failed)} of {len(checks)} checks passed")
sys.exit(1 if failed else 0)
