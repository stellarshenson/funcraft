"""The framed login against the rebuilt page: a top page and a wrapper on lab.voice.test, the wrapper's iframe with the
Lumino sandbox flags, and the stub service (serve_harness.py, unchanged SameSite=Strict cookie, TLS) on
voice-tts.voice.test, the same site; the service as the top document; and the service on voice-tts.other.test,
another site. Logs in through the page and records whether the portal opens and /settings answers.

The certificate is the one the first redesign's framed run made (wip/voice-platform/framed, read only).
Writes framed-results.json beside this file; exit 1 when a same-site variant loses the session or the cross-site
variant does not explain the dropped cookie. Run with the system python3: python3 framed_run.py
"""
import http.server
import json
import os
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
CERTS = P / "wip/voice-platform/framed"
SANDBOX = "allow-same-origin allow-scripts allow-popups allow-forms allow-downloads allow-modals"
FRAME_PORT, SERVICE_PORT = 9640, 9641
RULES = "MAP lab.voice.test 127.0.0.1, MAP voice-tts.voice.test 127.0.0.1, MAP voice-tts.other.test 127.0.0.1"
OUT = HERE / "framed"


class Frames(http.server.BaseHTTPRequestHandler):
    """/top frames /wrapper; /wrapper frames the service on the host in its query, with the sandbox flags."""

    def log_message(self, *args):
        pass

    def do_GET(self):
        path, _, host = self.path.partition("?host=")
        if path == "/top":
            inner = f'<iframe src="/wrapper?host={host}" width="1200" height="860"></iframe>'
        elif path == "/wrapper":
            inner = f'<iframe id="service" sandbox="{SANDBOX}" src="https://{host}:{SERVICE_PORT}/" width="1180" height="840"></iframe>'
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


def probe(pw, url: str, label: str) -> dict:
    browser = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=[f"--host-resolver-rules={RULES}"])
    page = browser.new_context(ignore_https_errors=True, viewport={"width": 1240, "height": 900}).new_page()
    page.goto(url)
    frame = page if "/top" not in url else next(f for f in page.frames if f.url.startswith("https://voice-tts."))
    frame.wait_for_selector("#login-password", timeout=15000)
    frame.fill("#login-password", "test-password")
    frame.click("#login-button")
    frame.wait_for_function("!document.getElementById('login-button').hasAttribute('aria-busy')", timeout=15000)
    time.sleep(1)
    result = {
        "variant": label,
        "portal_shown": frame.evaluate("!document.getElementById('app-section').hidden"),
        "settings_status": frame.evaluate("fetch('/settings').then(r => r.status)"),
        "login_banner": frame.evaluate("document.getElementById('login-banner').hidden ? ''"
                                       " : document.getElementById('login-banner').textContent"),
        "own_tab_link": frame.evaluate("(document.querySelector('#login-banner a') || {}).href || ''"),
    }
    page.screenshot(path=OUT / f"{label.replace(' ', '-')}.png")
    browser.close()
    print(json.dumps(result), flush=True)
    return result


def main() -> int:
    OUT.mkdir(exist_ok=True)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(CERTS / "cert.pem", CERTS / "key.pem")
    frames = http.server.ThreadingHTTPServer(("127.0.0.1", FRAME_PORT), Frames)
    frames.socket = context.wrap_socket(frames.socket, server_side=True)
    threading.Thread(target=frames.serve_forever, daemon=True).start()
    data = tempfile.mkdtemp(prefix="voice-portal-framed-", dir=os.environ.get("SCRATCH_DIR"))
    env = dict(os.environ, PATH=f"{P / 'wip/s2pro-service/verify/bin'}:{os.environ['PATH']}")
    service = subprocess.Popen([str(P / ".venv-fish/bin/python"), str(HERE / "serve_harness.py"), str(SERVICE_PORT), data,
                                str(CERTS / "cert.pem"), str(CERTS / "key.pem")], env=env,
                               stdout=(OUT / "service.log").open("w"), stderr=subprocess.STDOUT)
    insecure = ssl.create_default_context()
    insecure.check_hostname, insecure.verify_mode = False, ssl.CERT_NONE
    for _ in range(60):
        try:
            urllib.request.urlopen(f"https://127.0.0.1:{SERVICE_PORT}/health", context=insecure, timeout=2)
            break
        except OSError:
            time.sleep(1)
    try:
        with sync_playwright() as pw:
            results = [
                probe(pw, f"https://voice-tts.voice.test:{SERVICE_PORT}/", "service as top"),
                probe(pw, f"https://lab.voice.test:{FRAME_PORT}/top?host=voice-tts.voice.test", "framed same site"),
                probe(pw, f"https://lab.voice.test:{FRAME_PORT}/top?host=voice-tts.other.test", "framed cross site"),
            ]
    finally:
        service.terminate()
        service.wait(timeout=30)
        frames.shutdown()
    (OUT / "framed-results.json").write_text(json.dumps(results, indent=1))
    kept = all(r["portal_shown"] and r["settings_status"] == 200 for r in results[:2])
    cross = results[2]
    explained = (not cross["portal_shown"] and cross["settings_status"] == 401
                 and "did not keep the session cookie" in cross["login_banner"]
                 and "same site as the page that frames it" in cross["login_banner"]
                 and cross["own_tab_link"].startswith("https://voice-tts.other.test"))
    print(f"same-site variants keep the session: {kept}; cross-site variant explains the dropped cookie: {explained}")
    return 0 if kept and explained else 1


if __name__ == "__main__":
    sys.exit(main())
