"""Stage 2: independent rerun of the three live login cases; writes verify.json."""
import http.server, json, re, ssl, subprocess, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
W = P / "tmp/workflows/voice-live-login"
EV = P / "wip/voice-live-login"
C = "stellars-tech-ai-workbench-voice-tts-1"
TOP = "check.behemoth.galaxalabs.com"
SAME, CROSS = "https://voice-tts.behemoth.galaxalabs.com/", "https://voice-tts.lab.stellars-tech.eu/"
SB = "allow-same-origin allow-scripts allow-popups allow-forms allow-downloads allow-modals"


def password() -> str:
    env = subprocess.run(["docker", "inspect", C, "--format", "{{range .Config.Env}}{{println .}}{{end}}"],
                         capture_output=True, check=True, text=True).stdout
    m = re.search(r"^S2PRO_PASSWORD_FILE=(.+)$", env, re.M)
    assert m, "no S2PRO_PASSWORD_FILE"
    raw = subprocess.run(["docker", "exec", C, "cat", m.group(1)], capture_output=True, check=True).stdout.decode()
    return raw.splitlines()[0].rstrip("\r")


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        t = self.server.target
        body = (f'<iframe src="{t}" sandbox="{SB}" width="1000" height="700"></iframe>' if self.path == "/wrapper"
                else '<iframe src="/wrapper" width="1050" height="750"></iframe>')
        d = body.encode()
        self.send_response(200); self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)

    def log_message(self, *a): pass


def case(br, name, url, prefix, pw):
    ctx = br.new_context(ignore_https_errors=True, viewport={"width": 1100, "height": 800})
    page = ctx.new_page()
    login = []
    page.on("response", lambda r: login.append(r) if r.url.endswith("/login") and r.request.method == "POST" else None)
    page.goto(url, wait_until="load", timeout=60000)
    fr = None
    for _ in range(60):
        fr = next((f for f in page.frames if f.url.startswith(prefix)), None)
        if fr and fr.locator("#login-form").is_visible():
            break
        page.wait_for_timeout(1000)
    fr.fill("#login-password", pw)
    fr.click("#login-button")
    page.wait_for_timeout(3000)
    page.screenshot(path=str(EV / f"verify-{name}.png"))
    r = fr.evaluate("async()=>{const o={};for(const p of ['/settings','/session'])o[p]=(await fetch(p)).status;return o}")
    sc = [h["value"] for h in (login[0].headers_array() if login else []) if h["name"].lower() == "set-cookie"]
    attrs = re.sub(r"sid=[^;]*", "sid=<v>", sc[0]) if sc else ""
    r.update(login=login[0].status if login else None, set_cookie=attrs,
             sid_in_ctx=any(c["name"] == "sid" for c in ctx.cookies(prefix)),
             ui_logged_in=fr.locator("#login-form").is_visible() is False)
    try:
        fr.evaluate("fetch('/logout',{method:'POST'})"); page.wait_for_timeout(500)
    except Exception:
        pass
    ctx.close()
    return r


pw = password()
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
sc = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); sc.load_cert_chain(EV / "cert.pem", EV / "key.pem")
srv.socket = sc.wrap_socket(srv.socket, server_side=True)
threading.Thread(target=srv.serve_forever, daemon=True).start()
top = f"https://{TOP}:{srv.server_address[1]}/"
res, err = {}, ""
with sync_playwright() as p:
    br = p.chromium.launch(args=[f"--host-resolver-rules=MAP {TOP} 127.0.0.1", "--ignore-certificate-errors"])
    for name, url, tgt, pre in [("1-same-site", top, SAME, SAME), ("2-cross-site", top, CROSS, CROSS), ("3-top-level", SAME, "", SAME)]:
        srv.target = tgt
        try:
            res[name] = case(br, name, url, pre, pw)
        except Exception as e:
            err += f"{name}: {type(e).__name__}: {str(e).replace(pw, '<hidden>')[:200]}; "
    br.close()
(W / "verify_raw.json").write_text(json.dumps({"res": res, "err": err}, indent=1))
print(json.dumps({"res": res, "err": err}, indent=1))
