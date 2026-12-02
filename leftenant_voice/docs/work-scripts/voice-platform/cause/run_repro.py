"""Framed login reproduction: for each variant, log in through the page and call /settings; record whether sid is sent."""
import json, subprocess, sys, time, ssl, threading, http.server, urllib.parse
from playwright.sync_api import sync_playwright

SB = "allow-same-origin allow-scripts allow-popups allow-forms allow-downloads allow-modals"
PAGE_PORT, SVC = 9443, {"strict": 9501, "lax": 9502, "none": 9503}
SVC_HOST = "voice-tts.voice.test"
SERVICE_OTHER_SITE = "voice-tts.other.test"

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        q = urllib.parse.urlparse(self.path)
        p = urllib.parse.parse_qs(q.query)
        if q.path == "/top":     # the top document, framing the wrapper
            wsb = f'sandbox="{SB}"' if p.get("sb", ["1"])[0] == "2" else ""
            inner = f'<iframe id=w {wsb} src="/wrapper?{q.query}" width=900 height=600></iframe>'
        elif q.path == "/wrapper":  # the wrapper, framing the service
            mode = p.get("sb", ["1"])[0]
            sb = {"1": f'sandbox="{SB}"', "3": f'sandbox="{SB.replace("allow-same-origin ", "")}"'}.get(mode, "")
            host = p.get("host", [SVC_HOST])[0]
            inner = f'<iframe id=s {sb} src="https://{host}:{SVC[p["ss"][0]]}/" width=800 height=500></iframe>'
        else:
            self.send_response(404); self.end_headers(); return
        body = f"<html><body>{inner}</body></html>".encode()
        self.send_response(200); self.send_header("content-type", "text/html"); self.send_header("content-length", str(len(body))); self.end_headers(); self.wfile.write(body)

def pages():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", PAGE_PORT), H)
    s.socket = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); s.socket.load_cert_chain("cert.pem", "key.pem") if False else None
    return s

ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain("cert.pem", "key.pem")
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PAGE_PORT), H)
srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
threading.Thread(target=srv.serve_forever, daemon=True).start()

procs = [subprocess.Popen((["/home/lab/workspace/private/funcraft/leftenant_voice/.venv-fish/bin/python", "serve_stub.py", str(p), ss]), env={**__import__('os').environ, 'PYTHONPATH': '/home/lab/workspace/private/funcraft/leftenant_voice/src/fish:/home/lab/workspace/private/funcraft/leftenant_voice/src'}) for ss, p in SVC.items()]
import socket
for p in SVC.values():
    for _ in range(120):
        try: socket.create_connection(("127.0.0.1", p), 1).close(); break
        except OSError: time.sleep(1)
rules = "MAP lab.voice.test 127.0.0.1, MAP voice-tts.voice.test 127.0.0.1, MAP voice-tts.other.test 127.0.0.1"

def probe(pw, url, ss, label):
    b = pw.chromium.launch(args=[f"--host-resolver-rules={rules}", "--ignore-certificate-errors"])
    ctx = b.new_context(ignore_https_errors=True)
    page = ctx.new_page()
    page.goto(url)
    fr = next(f for f in page.frames if f.url.startswith(f"https://") and (":%d" % SVC[ss]) in f.url) if url.endswith("/") is False and "/top" in url else page
    fr.wait_for_selector("#login-password", timeout=15000)
    fr.fill("#login-password", "test-password")
    fr.click("#login-button")
    time.sleep(2)
    r = fr.evaluate("""async () => { try { const a = await fetch('/settings'); const s = await fetch('/session').then(r=>r.json()); return [a.status, s.authenticated]; } catch (e) { return [-1, 'fetch failed: ' + e.message]; } }""")
    cookies = [c for c in ctx.cookies() if c["name"] == "sid"]
    b.close()
    out = {"variant": label, "settings_status": r[0], "session_authenticated": r[1], "sid_cookies_in_jar": len(cookies)}
    print(json.dumps(out), flush=True); return out

results = []
with sync_playwright() as pw:
    for ss in ("strict", "lax", "none"):
        pu = f"https://lab.voice.test:{PAGE_PORT}"
        results.append(probe(pw, f"https://{SVC_HOST}:{SVC[ss]}/", ss, f"top=service samesite={ss}"))
        results.append(probe(pw, f"{pu}/top?ss={ss}&sb=1", ss, f"3-level sandboxed samesite={ss} same-site"))
        results.append(probe(pw, f"{pu}/top?ss={ss}&sb=0", ss, f"3-level unsandboxed samesite={ss} same-site"))
    for ss in ("strict", "lax", "none"):
        results.append(probe(pw, f"{pu}/top?ss={ss}&sb=2", ss, f"3-level sandbox on the wrapper frame samesite={ss} same-site"))
        results.append(probe(pw, f"{pu}/top?ss={ss}&sb=3", ss, f"3-level sandbox WITHOUT allow-same-origin samesite={ss} same-site"))
        results.append(probe(pw, f"{pu}/top?ss={ss}&sb=1&host={SERVICE_OTHER_SITE}", ss, f"3-level sandboxed CROSS-SITE service samesite={ss}"))
for p in procs: p.terminate()
json.dump(results, open("repro-results.json", "w"), indent=1)
