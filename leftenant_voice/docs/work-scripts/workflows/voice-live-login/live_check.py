"""Stage 1: live check of the lost login against the deployed voice-tts service."""
import http.server, json, ssl, subprocess, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
EV = P / "wip/voice-live-login"
OUT = P / "tmp/workflows/voice-live-login/live.json"
CONTAINER = "stellars-tech-ai-workbench-voice-tts-1"
TOP_HOST = "check.behemoth.galaxalabs.com"
SAME = "https://voice-tts.behemoth.galaxalabs.com/"
CROSS = "https://voice-tts.lab.stellars-tech.eu/"
SANDBOX = "allow-same-origin allow-scripts allow-popups allow-forms allow-downloads allow-modals"


def read_password() -> str:
    raw = subprocess.run(["docker", "exec", CONTAINER, "cat", "/run/secrets/voice_tts_password"],
                         capture_output=True, check=True).stdout.decode()
    return raw.splitlines()[0]


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/wrapper"):
            target = self.path.split("target=", 1)[1]
            body = f'<iframe id="svc" src="{target}" sandbox="{SANDBOX}" width="1000" height="700"></iframe>'
        else:
            body = f'<iframe id="wrap" src="/wrapper?target={self.server.target}" width="1050" height="750"></iframe>'
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def probe(frame) -> dict:
    js = "async()=>{const r={};for(const p of ['/settings','/session']){r[p]=(await fetch(p)).status}" \
         "r.jar=document.cookie.split(';').map(c=>c.trim().split('=')[0]).filter(Boolean);return r}"
    return frame.evaluate(js)


def run_case(browser, name, url, svc_prefix, password, label):
    ctx = browser.new_context(ignore_https_errors=True, viewport={"width": 1100, "height": 800})
    page = ctx.new_page()
    page.goto(url, wait_until="load", timeout=60000)
    frame = None
    for _ in range(60):
        frame = next((f for f in page.frames if f.url.startswith(svc_prefix)), None)
        if frame and frame.locator("#login-form").is_visible():
            break
        page.wait_for_timeout(1000)
    frame.fill("#login-password", password)
    frame.click("#login-button")
    page.wait_for_timeout(3000)
    shot = EV / f"live-{name}.png"
    page.screenshot(path=str(shot))
    res = probe(frame)
    res["sid_in_context"] = any(c["name"] == "sid" for c in ctx.cookies(svc_prefix))
    res["sid_in_jar_js"] = "sid" in res.pop("jar")  # HttpOnly: expected False in js; context view is the real one
    try:
        frame.evaluate("fetch('/logout',{method:'POST'})")
    except Exception:
        pass
    ctx.close()
    return res, str(shot)


def main():
    password = read_password()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    sc = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    sc.load_cert_chain(EV / "cert.pem", EV / "key.pem")
    srv.socket = sc.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    top = f"https://{TOP_HOST}:{port}/"
    cases = [("1-same-site", top, SAME, SAME), ("2-cross-site", top, CROSS, CROSS), ("3-top-level", SAME, None, SAME)]
    runs, evidence, results = [], [], {}
    err = ""
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=[f"--host-resolver-rules=MAP {TOP_HOST} 127.0.0.1",
                                           "--ignore-certificate-errors"])
        for name, url, target, prefix in cases:
            srv.target = target or ""
            try:
                res, shot = run_case(browser, name, url, prefix, password, name)
                results[name] = res
                evidence.append(shot)
                runs.append(f"{name}: /settings {res['/settings']}, /session {res['/session']}, "
                            f"sid in context cookies {res['sid_in_context']}, sid in document.cookie {res['sid_in_jar_js']}")
            except Exception as e:
                msg = str(e).replace(password, "<hidden>")[:300]
                err += f"{name}: {type(e).__name__}: {msg}; "
                runs.append(f"{name}: failed")
        browser.close()
    ok = (not err and results["1-same-site"]["/settings"] == 200 and results["3-top-level"]["/settings"] == 200
          and results["2-cross-site"]["/settings"] == 401)
    out = {"status": "failed" if err else "ok", "checkpoint": str(OUT), "runs": runs, "confirmed": ok,
           "evidence": evidence, "error": err}
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


main()
