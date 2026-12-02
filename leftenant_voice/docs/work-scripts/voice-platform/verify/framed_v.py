"""Framed check: top and wrapper on one host, service on another host; variants same-site and cross-site."""
import http.server, threading, json
from playwright.sync_api import sync_playwright
SVC = "http://voice-tts.voice.test:18941/"
SB = "allow-same-origin allow-scripts allow-popups allow-forms allow-downloads allow-modals"
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/wrap"):
            body = f'<iframe id=f sandbox="{SB}" src="{SVC}" style="width:900px;height:700px"></iframe>'
        else:
            body = '<iframe id=w src="/wrap" style="width:950px;height:750px"></iframe>'
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(body.encode())
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 18951), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
out = {}
with sync_playwright() as pw:
    for name, host in (("same-site-framed", "lab.voice.test"), ("cross-site-framed", "other.test")):
        b = pw.chromium.launch(args=["--host-resolver-rules=MAP lab.voice.test 127.0.0.1, MAP voice-tts.voice.test 127.0.0.1, MAP other.test 127.0.0.1"])
        p = b.new_context(viewport={"width": 1000, "height": 800}).new_page()
        p.goto(f"http://{host}:18951/"); p.wait_for_timeout(1000)
        fr = p.frame_locator("#w").frame_locator("#f")
        fr.locator("#login-password").fill("test-password"); fr.locator("#login-button").click(); p.wait_for_timeout(2000)
        app = fr.locator("#app-section").is_visible(); login_msg = fr.locator("#login-section").inner_text() if fr.locator("#login-section").is_visible() else ""
        out[name] = {"app_visible": app, "login_text": login_msg[:200]}
        p.screenshot(path=f"{'/home/lab/workspace/private/funcraft/leftenant_voice/wip/voice-platform/verify'}/{name}.png"); b.close()
    b = pw.chromium.launch(args=["--host-resolver-rules=MAP voice-tts.voice.test 127.0.0.1"])
    p = b.new_context().new_page(); p.goto(SVC); p.fill("#login-password", "test-password"); p.click("#login-button"); p.wait_for_timeout(1500)
    out["service-as-top"] = {"app_visible": p.locator("#app-section").is_visible()}; b.close()
print(json.dumps(out, indent=1)); json.dump(out, open("/home/lab/workspace/private/funcraft/leftenant_voice/wip/voice-platform/verify/framed-v.json", "w"), indent=1)
