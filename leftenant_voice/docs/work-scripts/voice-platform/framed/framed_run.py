"""Stage 1's framed reproduction against the new page: a top page and a wrapper on lab.voice.test, the wrapper's
iframe with the Lumino sandbox flags, and the service (serve_local.py, unchanged SameSite=Strict cookie, TLS) on
voice-tts.voice.test, the same site; the service as the top document; and the service on voice-tts.other.test,
another site. Log in through the page and record whether the app opens and /settings answers.

Writes framed-results.json beside this file; exit 1 when the same-site variants lose the session or the
cross-site variant does not explain the dropped cookie.
"""
import http.server
import json
import os
import ssl
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
SANDBOX = "allow-same-origin allow-scripts allow-popups allow-forms allow-downloads allow-modals"
FRAME_PORT, SERVICE_PORT = 9620, 9621
RULES = "MAP lab.voice.test 127.0.0.1, MAP voice-tts.voice.test 127.0.0.1, MAP voice-tts.other.test 127.0.0.1"


class Frames(http.server.BaseHTTPRequestHandler):
    """/top frames /wrapper; /wrapper frames the service on the host in its query, with the sandbox flags."""

    def log_message(self, *args):
        pass

    def do_GET(self):
        path, _, host = self.path.partition("?host=")
        if path == "/top":
            inner = f'<iframe src="/wrapper?host={host}" width="1000" height="760"></iframe>'
        elif path == "/wrapper":
            inner = f'<iframe id="service" sandbox="{SANDBOX}" src="https://{host}:{SERVICE_PORT}/" width="980" height="740"></iframe>'
        else:
            self.send_response(404)
            self.end_headers()
            return
        body = f"<!DOCTYPE html><html><body style='margin:0'>{inner}</body></html>".encode()
        self.send_response(200)
        self.send_header("content-type", "text/html")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.load_cert_chain(HERE / "cert.pem", HERE / "key.pem")
frames = http.server.ThreadingHTTPServer(("127.0.0.1", FRAME_PORT), Frames)
frames.socket = context.wrap_socket(frames.socket, server_side=True)
threading.Thread(target=frames.serve_forever, daemon=True).start()

service = subprocess.Popen([str(P / ".venv-fish/bin/python"), str(P / "wip/voice-platform/build/serve_local.py"),
                            str(SERVICE_PORT), str(HERE / "cert.pem"), str(HERE / "key.pem")],
                           stdout=(HERE / "service.log").open("w"), stderr=subprocess.STDOUT)
insecure = ssl.create_default_context()
insecure.check_hostname, insecure.verify_mode = False, ssl.CERT_NONE
for _ in range(60):
    try:
        urllib.request.urlopen(f"https://127.0.0.1:{SERVICE_PORT}/health", context=insecure, timeout=2)
        break
    except OSError:
        time.sleep(1)


def probe(pw, url: str, label: str) -> dict:
    browser = pw.chromium.launch(args=[f"--host-resolver-rules={RULES}"])
    page = browser.new_context(ignore_https_errors=True, viewport={"width": 1040, "height": 800}).new_page()
    page.goto(url)
    frame = page if "/top" not in url else next(
        f for f in page.frames if f.url.startswith("https://voice-tts."))
    frame.wait_for_selector("#login-password", timeout=15000)
    frame.fill("#login-password", "test-password")
    frame.click("#login-button")
    frame.wait_for_function("document.getElementById('login-outcome').dataset.state !== 'busy'"
                            " && document.getElementById('login-outcome').dataset.state !== undefined", timeout=15000)
    time.sleep(1)
    status = frame.evaluate("fetch('/settings').then(r => r.status)")
    result = {
        "variant": label,
        "app_shown": frame.evaluate("!document.getElementById('app-section').hidden"),
        "settings_status": status,
        "login_outcome": frame.evaluate("document.getElementById('login-outcome').textContent"),
        "login_banner": frame.evaluate("document.getElementById('login-banner').hidden ? ''"
                                       " : document.getElementById('login-banner').textContent"),
    }
    page.screenshot(path=HERE / f"{label.replace(' ', '-')}.png")
    browser.close()
    print(json.dumps(result), flush=True)
    return result


try:
    with sync_playwright() as pw:
        results = [
            probe(pw, f"https://voice-tts.voice.test:{SERVICE_PORT}/", "service as top"),
            probe(pw, f"https://lab.voice.test:{FRAME_PORT}/top?host=voice-tts.voice.test", "framed same site"),
            probe(pw, f"https://lab.voice.test:{FRAME_PORT}/top?host=voice-tts.other.test", "framed cross site"),
        ]
finally:
    service.terminate()
    frames.shutdown()

(HERE / "framed-results.json").write_text(json.dumps(results, indent=1))
kept = all(r["app_shown"] and r["settings_status"] == 200 for r in results[:2])
explained = (not results[2]["app_shown"] and results[2]["settings_status"] == 401
             and "did not keep the session cookie" in results[2]["login_banner"])
print(f"same-site variants keep the session: {kept}; cross-site variant explains the dropped cookie: {explained}")
sys.exit(0 if kept and explained else 1)
