"""Self-check the static page against a mock service in headless Chromium.

Run: python3 /home/lab/workspace/private/funcraft/leftenant_voice/wip/webapp/selfcheck.py
Writes screenshots to this folder and prints PASS/FAIL for each check.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
PAGE = (P / "service/static/index.html").read_bytes()
MP3 = (P / "out/status-grimaldus-ming-speedslow.mp3").read_bytes()
OUT = P / "wip/webapp"

state = {"token": False, "uploaded": []}
seen = []


def field(data: bytes, name: str):
    marker = ('name="%s"' % name).encode()
    start = data.find(marker)
    if start < 0:
        return None
    start = data.find(b"\r\n\r\n", start) + 4
    end = data.find(b"\r\n--", start)
    return data[start:end]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_body(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.send_body(200, PAGE, "text/html")
        elif self.path == "/health":
            body = {"status": "ok", "loaded": True, "state": "ready", "error": None,
                    "engine": "s2pro", "busy": False, "seconds_until_unload": 3594}
            self.send_body(200, json.dumps(body).encode(), "application/json")
        elif self.path == "/settings":
            body = {"hf_token_set": state["token"], "default_engine": "s2pro", "max_text_chars": 3000}
            self.send_body(200, json.dumps(body).encode(), "application/json")
        elif self.path == "/voices":
            body = {"voices": {"s2pro": ["grimaldus"] + state["uploaded"],
                               "auk-flash": ["grimaldus"]},
                    "uploaded": state["uploaded"]}
            self.send_body(200, json.dumps(body).encode(), "application/json")
        else:
            self.send_body(404, b'{"detail": "not found"}', "application/json")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = self.rfile.read(length)
        if self.path == "/settings/hf-token":
            body = json.loads(data)
            state["token"] = bool(body["token"].strip())
            seen.append(body["token"])
            self.send_body(200, json.dumps({"hf_token_set": state["token"]}).encode(),
                           "application/json")
        elif self.path == "/voices":
            name = (field(data, "name") or b"").decode()
            state["uploaded"].append(name)
            seen.append("upload:" + name)
            self.send_body(201, json.dumps({"name": name}).encode(), "application/json")
        elif self.path == "/speak":
            seen.append(json.loads(data))
            self.send_body(200, MP3, "audio/mpeg")
        else:
            self.send_body(404, b'{"detail": "not found"}', "application/json")

    def do_DELETE(self):
        name = self.path.rsplit("/", 1)[-1]
        if name in state["uploaded"]:
            state["uploaded"].remove(name)
            self.send_body(200, json.dumps({"deleted": name}).encode(), "application/json")
        else:
            self.send_body(404, b'{"detail": "unknown voice"}', "application/json")


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
port = server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{port}"
results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + ("" if not detail else " - " + str(detail)))


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path="/galaxalab/ms-playwright/chromium_headless_shell-1248/"
                        "chrome-headless-shell-linux64/chrome-headless-shell",
        headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    requests = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: requests.append(r.url))
    page.goto(base + "/")
    page.wait_for_function("document.querySelector('#service-status .state').textContent.includes('ready')")
    check("status ready", "state: ready" in page.text_content("#service-status"))
    check("engine shown", "engine: s2pro" in page.text_content("#service-status .facts"))
    check("unload shown", "unload in 3594 s" in page.text_content("#service-status .facts"))
    check("four sections", page.locator("main section").count() == 4)
    check("engine options", page.locator("#engine-select option").count() == 2)
    check("default engine selected", page.input_value("#engine-select") == "s2pro")
    check("voice options", page.locator("#voice-select option").count() == 1)
    check("speak maxlength", page.get_attribute("#speak-text", "maxlength") == "3000")
    check("speak disabled empty", page.is_disabled("#speak-button"))
    check("token state no token", page.text_content("#token-state").strip() == "no token")

    token = "hf_secret_SELFCHECK_123"
    page.fill("#token-input", token)
    page.click("#token-form button[type=submit]")
    page.wait_for_function("document.querySelector('#token-state').textContent.trim() === 'token is set'")
    check("token set", page.text_content("#token-state").strip() == "token is set")
    page.click("#token-form .clear-token")
    page.wait_for_function("document.querySelector('#token-state').textContent.trim() === 'no token'")
    check("token cleared", True)
    storage = page.evaluate("JSON.stringify(localStorage) + '|' + JSON.stringify(sessionStorage) + '|' + document.cookie")
    check("token not stored", token not in storage, storage)
    check("token not in page", token not in page.content())

    wav = OUT / "ref.wav"
    import wave
    with wave.open(str(wav), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(16000)
        f.writeframes(b"\x00\x00" * 16000 * 4)
    page.fill("#upload-name", "Bad Name")
    page.fill("#upload-text", "This is the transcript of the reference recording.")
    page.set_input_files("#upload-file", str(wav))
    page.click("#upload-form button[type=submit]")
    page.wait_for_timeout(300)
    check("invalid name blocked", state["uploaded"] == [], state["uploaded"])
    check("invalid name marked", page.evaluate("document.getElementById('upload-name').matches(':invalid')"))

    page.fill("#upload-name", "cloned-one")
    page.click("#upload-form button[type=submit]")
    page.wait_for_function("document.querySelector('#uploaded-list').textContent.includes('cloned-one')")
    check("upload appears", "cloned-one" in page.text_content("#uploaded-list"))
    page.wait_for_function("Array.from(document.querySelectorAll('#engine-select option')).length === 2")
    check("voice select refreshed after upload",
          "cloned-one" in page.text_content("#voice-select"))

    page.click("#uploaded-list li:has-text('cloned-one') button")
    page.wait_for_function("document.querySelector('#uploaded-list').textContent.includes('No cloned voices yet')")
    check("delete removes", state["uploaded"] == [])

    page.fill("#speak-text", "Brothers, we stand upon the wall.")
    check("speak enabled with text", page.is_enabled("#speak-button"))
    page.click("#speak-button")
    page.wait_for_function("document.querySelector('#player').src.startsWith('blob:')")
    page.wait_for_function("document.querySelector('#player').duration > 0")
    check("player visible", page.is_visible("#player"))
    check("blob source", page.get_attribute("#player", "src").startswith("blob:"))
    check("download link shown", page.is_visible("a.download"))
    check("download named", page.get_attribute("a.download", "download") == "speech.mp3")
    duration = page.evaluate("document.querySelector('#player').duration")
    check("audio duration", duration > 0, round(duration, 2))
    check("message clear", page.text_content("#message").strip() == "")
    check("speak body", seen and seen[-1] == {"text": "Brothers, we stand upon the wall.",
                                             "voice": "grimaldus", "engine": "s2pro"}, seen[-1])

    page.screenshot(path=str(OUT / "page-1280.png"), full_page=True)

    page.set_viewport_size({"width": 375, "height": 800})
    page.wait_for_function("window.innerWidth === 375")
    overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
    check("no overflow at 375", not overflow,
          page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]"))
    check("sections visible at 375", page.locator("main section").count() == 4)
    page.screenshot(path=str(OUT / "page-375.png"), full_page=True)

    page.emulate_media(color_scheme="dark")
    dark_bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
    check("dark scheme applies", dark_bg != "rgb(242, 239, 233)", dark_bg)
    page.screenshot(path=str(OUT / "page-375-dark.png"), full_page=True)

    check("no console errors", not errors, errors)
    external = [u for u in requests if not u.startswith(base) and not u.startswith("blob:")]
    check("no external requests", not external, external)
    check("no token in requests", not any(token in u for u in requests))

    nojs = browser.new_context(java_script_enabled=False, viewport={"width": 1280, "height": 900})
    page2 = nojs.new_page()
    page2.goto(base + "/")
    check("nojs headings", page2.locator("h2").count() == 4)
    check("nojs notice", "JavaScript is required" in page2.text_content("body"))
    nojs.close()
    browser.close()

server.shutdown()
failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)} of {len(results)} checks passed")
raise SystemExit(1 if failed else 0)
