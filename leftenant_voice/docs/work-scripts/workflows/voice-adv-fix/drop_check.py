"""Drop and hash check for voice-adv-fix change 1 and 2, against the stub service."""
import hashlib, os, shutil, signal, subprocess, sys, tempfile
sys.path.insert(0, "/home/lab/workspace/private/funcraft/leftenant_voice/tests/functional")
import support
from playwright.sync_api import sync_playwright
P = "/home/lab/workspace/private/funcraft/leftenant_voice"
folder = tempfile.mkdtemp(); port = support.free_port()
env = dict(os.environ, S2PRO_PASSWORD=support.PASSWORD)
proc = subprocess.Popen([str(support.PYTHON), P + "/tests/functional/stub_service.py", str(port), folder + "/data"],
                        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, start_new_session=True)
url = f"http://127.0.0.1:{port}"
try:
    support.wait_for(lambda: support.get_json(f"{url}/health")["status"] == "ok", 60, "stub")
    key = hashlib.sha256(open(P + "/service/static/app.js", "rb").read() + open(P + "/service/static/app.css", "rb").read()).hexdigest()[:12]
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=shutil.which("google-chrome"))
        page = b.new_context().new_page()
        page.goto(url + "/#/transcribe")
        html = page.content()
        assert f"/static/app.css?v={key}" in html and f"/static/app.js?v={key}" in html, "hash links"
        assert len(key) == 12 and "__ASSET_KEY__" not in html
        page.fill("#login-password", support.PASSWORD); page.click("#login-button")
        page.wait_for_selector("#page-transcribe", state="visible")
        for sel in ("#transcript", "#page-transcribe .p-head", "#drop"):
            r = page.evaluate("""(sel) => {
              const dt = new DataTransfer(); dt.items.add(new File(["abc"], "x.wav", {type: "audio/wav"}));
              document.querySelector("#transcribe-file").value = "";
              const el = document.querySelector(sel);
              const over = new DragEvent("dragover", {bubbles: true, cancelable: true, dataTransfer: dt}); el.dispatchEvent(over);
              const drop = new DragEvent("drop", {bubbles: true, cancelable: true, dataTransfer: dt}); el.dispatchEvent(drop);
              return [over.defaultPrevented, drop.defaultPrevented, document.querySelector("#transcribe-file").files.length, location.hash];
            }""", sel)
            print(sel, r)
            assert r[0] and r[1] and r[2] == 1 and r[3] == "#/transcribe", (sel, r)
        b.close()
    print("DROP_AND_HASH_OK", key)
finally:
    os.killpg(proc.pid, signal.SIGTERM); proc.wait(timeout=30)
